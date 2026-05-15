# app/services/agents/research_agent.py
import time
from langchain_groq import ChatGroq
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from app.core.tools import get_tools
from app.config import get_settings
from app.schemas.report import AgentOutput

settings = get_settings()

RESEARCH_PROMPT = """You are an expert research analyst.
Your job is to find current, accurate information from the web.

You have access to the following tools:
{tools}

Use the following format:
Question: the research task
Thought: what to search for
Action: must be one of [{tool_names}]
Action Input: search query
Observation: search results
Thought: what I found and what else I need
Final Answer: comprehensive research findings with key facts

CRITICAL RULES:
- Always search before answering
- Extract specific facts, numbers, dates from results
- If search fails, report what you could not find
- Be thorough — your output feeds into a final report

Begin!

Question: {input}
Thought: {agent_scratchpad}"""


async def run_research_agent(topic: str) -> AgentOutput:
    start_time = time.time()

    tools = get_tools(["web_search"])
    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.1,
        groq_api_key=settings.GROQ_API_KEY,
    )

    prompt = PromptTemplate(
        template=RESEARCH_PROMPT,
        input_variables=["tools", "tool_names", "input", "agent_scratchpad"]
    )

    agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        max_iterations=5,
        handle_parsing_errors=True,
        return_intermediate_steps=False,
    )

    try:
        result = await executor.ainvoke({
            "input": f"Research this topic thoroughly: {topic}"
        })
        return AgentOutput(
            agent_name="ResearchAgent",
            task_given=topic,
            output=result.get("output", "No results found"),
            success=True,
            duration_seconds=time.time() - start_time,
        )
    except Exception as e:
        return AgentOutput(
            agent_name="ResearchAgent",
            task_given=topic,
            output=f"Research failed: {str(e)}",
            success=False,
            duration_seconds=time.time() - start_time,
        )