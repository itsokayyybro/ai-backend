import time
from typing import AsyncGenerator
from unittest import result
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from app.core.llm_client import get_llm
from app.core.tools import get_tools
from app.schemas.agent import AgentRequest, AgentResponse, AgentStep
import json
from app.config import get_settings
from langchain_groq import ChatGroq
from app.core.database import AsyncSessionLocal
from app.models.agent_log import AgentLog

settings = get_settings()


REACT_PROMPT = """You are a helpful AI assistant with access to tools.

You have access to the following tools:
{tools}

Use the following format EXACTLY:

Question: the input question you must answer
Thought: think about what to do
Action: the action to take, must be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (repeat Thought/Action/Action Input/Observation as needed)
Thought: I now know the final answer
Final Answer: the final answer to the original question

CRITICAL RULES:
- Once you have enough information to answer, STOP using tools
- Write "Final Answer:" immediately when you know the answer
- Never call the same tool twice with the same input
- After getting an observation, either use another tool OR give Final Answer

Begin!

Question: {input}
Thought: {agent_scratchpad}"""


async def run_agent(data: AgentRequest) -> AgentResponse:
    start_time = time.time()

    tools = get_tools(data.tools)
    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.1,
        groq_api_key=settings.GROQ_API_KEY,
    )

    prompt = PromptTemplate(
        template=REACT_PROMPT,
        input_variables=["tools", "tool_names", "input", "agent_scratchpad"]
    )

    agent = create_react_agent(
        llm=llm,
        tools=tools,
        prompt=prompt,
    )

    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        max_iterations=data.max_iterations,
        verbose=False,
        return_intermediate_steps=True,
        handle_parsing_errors=True,
    )

    try:
        result = await executor.ainvoke({"input": data.task})
    except Exception as e:
        return AgentResponse(
            task=data.task,
            steps=[],
            final_answer=f"Agent encountered an error: {str(e)}",
            tokens_used=0,
            duration_seconds=time.time() - start_time,
        )

    # Parse intermediate steps
    steps = []
    for action, observation in result.get("intermediate_steps", []):
        steps.append(AgentStep(
            thought=action.log.split("Action:")[0].replace("Thought:", "").strip(),
            action=action.tool,
            action_input=str(action.tool_input),
            observation=str(observation),
        ))

    agent_response = AgentResponse(
        task=data.task,
        steps=steps,
        final_answer=result.get("output", "No answer generated"),
        tokens_used=0,
        duration_seconds=time.time() - start_time,
    )

    # Log to database
    await log_agent_run(
        task=data.task,
        tools=data.tools,
        steps_count=len(steps),
        final_answer=agent_response.final_answer,
        duration=agent_response.duration_seconds,
    )

    return agent_response


async def run_agent_stream(data: AgentRequest) -> AsyncGenerator[str, None]:
    start_time = time.time()

    tools = get_tools(data.tools)
    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.1,
        groq_api_key=settings.GROQ_API_KEY,
    )

    prompt = PromptTemplate(
        template=REACT_PROMPT,
        input_variables=["tools", "tool_names", "input", "agent_scratchpad"]
    )

    agent = create_react_agent(
        llm=llm,
        tools=tools,
        prompt=prompt,
    )

    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        max_iterations=data.max_iterations,
        verbose=False,
        return_intermediate_steps=True,
        handle_parsing_errors=True,
    )

    try:
        async for event in executor.astream_events(
            {"input": data.task},
            version="v1"
        ):
            event_type = event.get("event")

            # Tool start — agent decided to use a tool
            if event_type == "on_tool_start":
                tool_data = {
                    "type": "action",
                    "tool": event["name"],
                    "input": str(event.get("data", {}).get("input", "")),
                }
                yield f"data: {json.dumps(tool_data)}\n\n"

            # Tool end — tool returned a result
            elif event_type == "on_tool_end":
                tool_data = {
                    "type": "observation",
                    "tool": event["name"],
                    "output": str(event.get("data", {}).get("output", ""))[:500],
                }
                yield f"data: {json.dumps(tool_data)}\n\n"

            # LLM thinking
            elif event_type == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    thought_data = {
                        "type": "thought",
                        "content": chunk.content,
                    }
                    yield f"data: {json.dumps(thought_data)}\n\n"

    except Exception as e:
        error_data = {"type": "error", "message": str(e)}
        yield f"data: {json.dumps(error_data)}\n\n"
    finally:
        duration = time.time() - start_time
        done_data = {
            "type": "done",
            "duration_seconds": round(duration, 2)
        }
        yield f"data: {json.dumps(done_data)}\n\n"

async def log_agent_run(
    task: str,
    tools: list[str],
    steps_count: int,
    final_answer: str,
    duration: float,
    tokens_used: int = 0,
):
    async with AsyncSessionLocal() as session:
        log = AgentLog(
            task=task,
            tools_used=",".join(tools),
            steps_count=steps_count,
            final_answer=final_answer,
            duration_seconds=duration,
            tokens_used=tokens_used,
        )
        session.add(log)
        await session.commit()