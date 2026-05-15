# app/services/agents/document_agent.py
import time
from langchain_groq import ChatGroq
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from app.core.tools import get_tools
from app.config import get_settings
from app.schemas.report import AgentOutput

settings = get_settings()

DOCUMENT_PROMPT = """You are an expert document analyst.
Your job is to find relevant information from internal documents.

You have access to the following tools:
{tools}

Use the following format:
Question: what to find in documents
Thought: what to search for
Action: must be one of [{tool_names}]
Action Input: search query
Observation: document results
Thought: what I found
Final Answer: relevant information found in documents with source references

CRITICAL RULES:
- Search documents before answering
- Always mention which document contained the information
- If nothing found, clearly state no relevant documents exist
- Quote specific facts and figures from documents

Begin!

Question: {input}
Thought: {agent_scratchpad}"""


async def run_document_agent(topic: str) -> AgentOutput:
    start_time = time.time()

    tools = get_tools(["rag_search"])
    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.1,
        groq_api_key=settings.GROQ_API_KEY,
    )

    prompt = PromptTemplate(
        template=DOCUMENT_PROMPT,
        input_variables=["tools", "tool_names", "input", "agent_scratchpad"]
    )

    agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        max_iterations=4,
        handle_parsing_errors=True,
        return_intermediate_steps=False,
    )

    try:
        result = await executor.ainvoke({
            "input": f"Find all relevant information about this topic in our documents: {topic}"
        })
        return AgentOutput(
            agent_name="DocumentAgent",
            task_given=topic,
            output=result.get("output", "No relevant documents found"),
            success=True,
            duration_seconds=time.time() - start_time,
        )
    except Exception as e:
        return AgentOutput(
            agent_name="DocumentAgent",
            task_given=topic,
            output=f"Document search failed: {str(e)}",
            success=False,
            duration_seconds=time.time() - start_time,
        )