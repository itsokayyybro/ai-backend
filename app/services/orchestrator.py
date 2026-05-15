# app/services/orchestrator.py
import time
import asyncio
from typing import AsyncGenerator
from app.schemas.report import ReportRequest, ReportResponse, AgentOutput
from app.services.agents.research_agent import run_research_agent
from app.services.agents.document_agent import run_document_agent
from app.services.agents.writer_agent import run_writer_agent
import json


async def run_pipeline(data: ReportRequest) -> ReportResponse:
    start_time = time.time()

    # Step 1 — Run research and document agents in parallel
    research_output, document_output = await asyncio.gather(
        run_research_agent(data.topic),
        run_document_agent(data.topic),
        return_exceptions=True
    )

    # Handle exceptions from gather
    if isinstance(research_output, Exception):
        research_output = AgentOutput(
            agent_name="ResearchAgent",
            task_given=data.topic,
            output="Research unavailable due to error.",
            success=False,
            duration_seconds=0,
        )

    if isinstance(document_output, Exception):
        document_output = AgentOutput(
            agent_name="DocumentAgent",
            task_given=data.topic,
            output="Document search unavailable due to error.",
            success=False,
            duration_seconds=0,
        )

    # Step 2 — Writer synthesizes both outputs
    writer_output = await run_writer_agent(
        topic=data.topic,
        research_output=research_output.output,
        document_output=document_output.output,
    )

    # Calculate total tokens (approximate)
    all_content = (
        research_output.output +
        document_output.output +
        writer_output.output
    )
    total_tokens = len(all_content.split()) * 2

    return ReportResponse(
        topic=data.topic,
        research_output=research_output,
        document_output=document_output,
        final_report=writer_output.output,
        total_duration_seconds=time.time() - start_time,
        tokens_used=total_tokens,
    )


async def run_pipeline_stream(
    data: ReportRequest
) -> AsyncGenerator[str, None]:
    start_time = time.time()

    # Step 1 — Research agent starting
    yield f"data: {json.dumps({'type': 'status', 'agent': 'ResearchAgent', 'status': 'starting'})}\n\n"
    research_output = await run_research_agent(data.topic)
    yield f"data: {json.dumps({'type': 'agent_complete', 'agent': 'ResearchAgent', 'success': research_output.success, 'output': research_output.output[:300]})}\n\n"

    # Step 2 — Document agent starting
    yield f"data: {json.dumps({'type': 'status', 'agent': 'DocumentAgent', 'status': 'starting'})}\n\n"
    document_output = await run_document_agent(data.topic)
    yield f"data: {json.dumps({'type': 'agent_complete', 'agent': 'DocumentAgent', 'success': document_output.success, 'output': document_output.output[:300]})}\n\n"

    # Step 3 — Writer starting
    yield f"data: {json.dumps({'type': 'status', 'agent': 'WriterAgent', 'status': 'starting'})}\n\n"
    writer_output = await run_writer_agent(
        topic=data.topic,
        research_output=research_output.output,
        document_output=document_output.output,
    )
    yield f"data: {json.dumps({'type': 'agent_complete', 'agent': 'WriterAgent', 'success': writer_output.success})}\n\n"

    # Step 4 — Stream the final report token by token
    yield f"data: {json.dumps({'type': 'report_start'})}\n\n"

    from langchain_groq import ChatGroq
    from langchain_core.messages import SystemMessage, HumanMessage
    from app.config import get_settings
    from app.services.agents.writer_agent import WRITER_SYSTEM_PROMPT

    settings = get_settings()
    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.3,
        groq_api_key=settings.GROQ_API_KEY,
    )

    user_message = f"""Write a comprehensive report on: {data.topic}

## External Research Findings:
{research_output.output}

## Internal Document Findings:
{document_output.output}

Synthesize both sources into a professional report."""

    messages = [
        SystemMessage(content=WRITER_SYSTEM_PROMPT),
        HumanMessage(content=user_message),
    ]

    try:
        async for chunk in llm.astream(messages):
            if chunk.content:
                yield f"data: {json.dumps({'type': 'report_token', 'content': chunk.content})}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    finally:
        duration = time.time() - start_time
        yield f"data: {json.dumps({'type': 'done', 'duration_seconds': round(duration, 2)})}\n\n"