# app/services/agents/writer_agent.py
import time
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.config import get_settings
from app.schemas.report import AgentOutput

settings = get_settings()

WRITER_SYSTEM_PROMPT = """You are an expert report writer.
Your job is to synthesize research and document findings into
a clear, professional, well-structured report.

Rules:
- Use markdown formatting with headers
- Cite sources when referencing specific facts
- Clearly separate external research from internal document findings
- Be concise but comprehensive
- End with a brief conclusion and key takeaways
- If some information was unavailable, note it honestly"""


async def run_writer_agent(
    topic: str,
    research_output: str,
    document_output: str,
) -> AgentOutput:
    start_time = time.time()

    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.3,
        groq_api_key=settings.GROQ_API_KEY,
    )

    user_message = f"""Write a comprehensive report on: {topic}

## External Research Findings:
{research_output}

## Internal Document Findings:
{document_output}

Synthesize both sources into a professional report with clear sections,
key insights, and actionable conclusions."""

    messages = [
        SystemMessage(content=WRITER_SYSTEM_PROMPT),
        HumanMessage(content=user_message),
    ]

    try:
        response = await llm.ainvoke(messages)
        return AgentOutput(
            agent_name="WriterAgent",
            task_given=topic,
            output=response.content,
            success=True,
            duration_seconds=time.time() - start_time,
        )
    except Exception as e:
        return AgentOutput(
            agent_name="WriterAgent",
            task_given=topic,
            output=f"Report writing failed: {str(e)}",
            success=False,
            duration_seconds=time.time() - start_time,
        )