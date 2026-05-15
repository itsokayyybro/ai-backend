import time
import json
from typing import AsyncGenerator, TypedDict
from langgraph.graph import StateGraph, END
from app.schemas.report import ReportRequest, ReportResponse, ReportSection, SourceReference
from app.services.agents.research_agent import run_researcher_agent
from app.services.agents.writer_agent import run_writer_agent


# LangGraph state — shared between all nodes
class ReportState(TypedDict):
    topic: str
    depth: str
    format: str
    findings: str
    sources: list
    title: str
    summary: str
    sections: list
    research_duration: float
    writer_duration: float
    error: str


async def research_node(state: ReportState) -> ReportState:
    result = await run_researcher_agent(state["topic"], state["depth"])
    return {
        **state,
        "findings": result["findings"],
        "sources": result["sources"],
        "research_duration": result["duration_seconds"],
    }


async def writer_node(state: ReportState) -> ReportState:
    result = await run_writer_agent(
        topic=state["topic"],
        findings=state["findings"],
        sources=state["sources"],
        depth=state["depth"],
        format=state["format"],
    )
    return {
        **state,
        "title": result["title"],
        "summary": result["summary"],
        "sections": result["sections"],
        "sources": result["sources"],
        "writer_duration": result["duration_seconds"],
    }


def build_pipeline():
    graph = StateGraph(ReportState)
    graph.add_node("researcher", research_node)
    graph.add_node("writer", writer_node)
    graph.set_entry_point("researcher")
    graph.add_edge("researcher", "writer")
    graph.add_edge("writer", END)
    return graph.compile()


pipeline = build_pipeline()


async def run_pipeline(data: ReportRequest) -> ReportResponse:
    start_time = time.time()

    initial_state = ReportState(
        topic=data.topic,
        depth=data.depth.value,
        format=data.format.value,
        findings="",
        sources=[],
        title="",
        summary="",
        sections=[],
        research_duration=0,
        writer_duration=0,
        error="",
    )

    final_state = await pipeline.ainvoke(initial_state)

    all_text = final_state["summary"]
    for section in final_state["sections"]:
        if hasattr(section, "content"):
            all_text += section.content

    word_count = len(all_text.split())

    return ReportResponse(
        title=final_state["title"],
        topic=data.topic,
        summary=final_state["summary"],
        sections=final_state["sections"],
        sources=final_state["sources"],
        word_count=word_count,
        depth=data.depth.value,
        format=data.format.value,
        total_duration_seconds=time.time() - start_time,
    )


async def run_pipeline_stream(data: ReportRequest) -> AsyncGenerator[str, None]:
    start_time = time.time()

    yield f"data: {json.dumps({'type': 'status', 'agent': 'Researcher', 'message': 'Searching web and documents...'})}\n\n"

    research_result = await run_researcher_agent(data.topic, data.depth.value)

    yield f"data: {json.dumps({'type': 'agent_complete', 'agent': 'Researcher', 'sources_found': len(research_result['sources']), 'success': research_result['success']})}\n\n"

    yield f"data: {json.dumps({'type': 'status', 'agent': 'Writer', 'message': 'Writing structured report...'})}\n\n"

    from langchain_groq import ChatGroq
    from langchain_core.messages import SystemMessage, HumanMessage
    from app.config import get_settings
    settings = get_settings()

    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.3,
        groq_api_key=settings.GROQ_API_KEY,
    )

    word_count = "600-800 words" if data.depth.value == "brief" else "1000-1200 words"

    messages = [
        SystemMessage(content="You write professional structured research reports in clear markdown."),
        HumanMessage(content=f"""Write a {word_count} structured report on: {data.topic}

Research Findings:
{research_result['findings']}

Include:
- # Title
- ## Executive Summary
- ## [3-5 content sections with headers]
- ## Key Takeaways
- ## Sources

Format: {data.format.value}"""),
    ]

    try:
        async for chunk in llm.astream(messages):
            if chunk.content:
                yield f"data: {json.dumps({'type': 'report_token', 'content': chunk.content})}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    finally:
        sources_data = [
            {"title": s.get("title", ""), "url": s.get("url", "")}
            for s in research_result["sources"]
            if isinstance(s, dict) and s.get("url", "").startswith("http")
        ]
        yield f"data: {json.dumps({'type': 'sources', 'sources': sources_data})}\n\n"
        yield f"data: {json.dumps({'type': 'done', 'duration_seconds': round(time.time() - start_time, 2)})}\n\n"