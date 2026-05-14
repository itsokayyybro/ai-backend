import time
from typing import AsyncGenerator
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
from langchain.memory import ConversationBufferWindowMemory

settings = get_settings()

_memory_store: dict[str, ConversationBufferWindowMemory] = {}

REACT_PROMPT = """You are a helpful AI assistant with access to tools.

You have access to the following tools:
{tools}

Previous conversation history:
{chat_history}

Use the following format:

For questions you can answer from conversation history or your own knowledge:
Thought: I already know the answer from the conversation history
Final Answer: [your answer]

For questions requiring tools:
Thought: I need to use a tool
Action: [tool name, must be one of {tool_names}]
Action Input: [tool input]
Observation: [tool result]
Thought: I now know the final answer
Final Answer: [your answer]

CRITICAL RULES:
- If conversation history contains the answer — use Final Answer IMMEDIATELY, no Action needed
- Only use tools when you genuinely need external information
- Never use Action: None — either use a real tool or go to Final Answer
- Never call the same tool twice with the same input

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
        input_variables=["tools", "tool_names", "input", "agent_scratchpad","chat_history"]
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
        memory=get_memory(data.session_id),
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

    # Estimate token count from all content processed
    all_content = data.task + result.get("output", "")
    for action, observation in result.get("intermediate_steps", []):
        all_content += str(action.log) + str(observation)
    total_tokens = len(all_content.split()) * 2

    agent_response = AgentResponse(
        task=data.task,
        steps=steps,
        final_answer=result.get("output", "No answer generated"),
        tokens_used=total_tokens,
        duration_seconds=time.time() - start_time,
    )

    # Log to database
    await log_agent_run(
        task=data.task,
        tools=data.tools,
        steps_count=len(steps),
        final_answer=agent_response.final_answer,
        duration=agent_response.duration_seconds,
        tokens_used=total_tokens,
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
        input_variables=["tools", "tool_names", "input", "agent_scratchpad","chat_history"]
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
        memory=get_memory(data.session_id),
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
        
def get_memory(session_id: str) -> ConversationBufferWindowMemory:
    if session_id not in _memory_store:
        _memory_store[session_id] = ConversationBufferWindowMemory(
            k=5,
            memory_key="chat_history",
            return_messages=False,
        )
    return _memory_store[session_id]