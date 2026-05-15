import time
import json
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.core.tools import get_tools
from app.config import get_settings

settings = get_settings()


async def run_researcher_agent(topic: str, depth: str) -> dict:
    start_time = time.time()

    word_target = "5-7 sources, detailed findings" if depth == "detailed" else "3-5 sources, brief findings"

    # Web search
    web_tool = get_tools(["web_search"])[0]
    rag_tool = get_tools(["rag_search"])[0]

    # Run searches
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    loop = asyncio.get_event_loop()

    with ThreadPoolExecutor() as pool:
        web_results = await loop.run_in_executor(
            pool, web_tool.func, f"{topic} latest developments 2026"
        )
        rag_results = await loop.run_in_executor(
            pool, rag_tool.func, topic
        )

    # Use LLM to extract structured findings and sources
    llm = ChatGroq(
        model=settings.AGENT_MODEL,
        temperature=0.1,
        groq_api_key=settings.GROQ_API_KEY,
    )

    extraction_prompt = f"""You are a research analyst. Extract and structure findings from these search results.

Topic: {topic}
Depth: {word_target}

Web Search Results:
{str(web_results)[:3000]}

Internal Document Results:
{str(rag_results)[:1000]}

Return a JSON object with this exact structure:
{{
    "key_findings": "comprehensive summary of all findings",
    "sources": [
        {{"title": "source title", "url": "https://...", "relevance": "why relevant"}},
        CRITICAL: You MUST include minimum 5 sources. 
        Extract every URL found in the search results.
        Do not skip any URL. Include all of them up to 10.
    ]
}}

IMPORTANT:
- Only include URLs that actually appeared in the search results
- Extract at least 5 sources if available
- Make key_findings comprehensive and detailed"""

    messages = [
        SystemMessage(content="You extract and structure research findings. Always respond with valid JSON only."),
        HumanMessage(content=extraction_prompt),
    ]

    try:
        response = await llm.ainvoke(messages)
        content = response.content.strip()

        # Clean JSON from markdown fences
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        parsed = json.loads(content)
        return {
            "findings": parsed.get("key_findings", "Research completed"),
            "sources": parsed.get("sources", []),
            "success": True,
            "duration_seconds": time.time() - start_time,
        }
    except Exception as e:
        return {
            "findings": f"Web results: {str(web_results)[:1000]}\nDoc results: {str(rag_results)[:500]}",
            "sources": [],
            "success": False,
            "duration_seconds": time.time() - start_time,
        }