import time
import json
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.config import get_settings
from app.schemas.report import ReportSection, SourceReference

settings = get_settings()


async def run_writer_agent(
    topic: str,
    findings: str,
    sources: list,
    depth: str,
    format: str,
) -> dict:
    start_time = time.time()

    word_count = "600-800 words" if depth == "brief" else "1000-1200 words"
    section_count = "3-4 sections" if depth == "brief" else "5-6 sections"

    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.3,
        groq_api_key=settings.GROQ_API_KEY,
    )

    writer_prompt = f"""You are an expert report writer. Write a structured report.

Topic: {topic}
Target length: {word_count}
Sections: {section_count}
Format: {format}

Research Findings:
{findings}

Return a JSON object with this EXACT structure:
{{
    "title": "compelling report title",
    "summary": "2-3 sentence executive summary",
    "sections": [
        {{"heading": "Section Title", "content": "section content minimum 150 words"}},
        ...
    ]
}}

REQUIREMENTS:
- Title should be specific and compelling
- Summary should capture the key insight
- Each section must have substantial content
- Write in professional, clear language
- Total word count must be {word_count}
- Format content as {format}"""

    messages = [
        SystemMessage(content="You write professional structured reports. Always respond with valid JSON only."),
        HumanMessage(content=writer_prompt),
    ]

    try:
        response = await llm.ainvoke(messages)
        content = response.content.strip()

        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        parsed = json.loads(content)

        sections = [
            ReportSection(
                heading=s.get("heading", "Section"),
                content=s.get("content", "")
            )
            for s in parsed.get("sections", [])
        ]

        source_objects = [
            SourceReference(
                title=s.get("title", "Source"),
                url=s.get("url", ""),
                relevance=s.get("relevance", "")
            )
            for s in sources
            if s.get("url", "").startswith("http")
        ]

        return {
            "title": parsed.get("title", f"Report: {topic}"),
            "summary": parsed.get("summary", ""),
            "sections": sections,
            "sources": source_objects,
            "success": True,
            "duration_seconds": time.time() - start_time,
        }
    except Exception as e:
        return {
            "title": f"Report: {topic}",
            "summary": "Report generation encountered an error.",
            "sections": [ReportSection(heading="Findings", content=findings[:800])],
            "sources": [],
            "success": False,
            "duration_seconds": time.time() - start_time,
        }