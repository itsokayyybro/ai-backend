from langchain.tools import Tool
from langchain_community.tools.tavily_search import TavilySearchResults
from app.config import get_settings
import numexpr

settings = get_settings()


def get_web_search_tool() -> Tool:
    tavily = TavilySearchResults(
        max_results=3,
        tavily_api_key=settings.TAVILY_API_KEY,
    )
    return Tool(
        name="web_search",
        description="""Search the web for current information.
        Use this when you need recent news, facts, or information
        not available in your training data or documents.
        Input should be a clear search query.""",
        func=tavily.run,
    )


def get_calculator_tool() -> Tool:
    def calculate(expression: str) -> str:
        try:
            # Strip surrounding quotes if present
            expression = expression.strip().strip("'\"")
            result = numexpr.evaluate(expression)
            return str(result)
        except Exception as e:
            return f"Calculation error: {str(e)}"

    return Tool(
        name="calculator",
        description="""Evaluate mathematical expressions.
        Use this for any numerical calculations.
        Input should be a valid mathematical expression like '25 * 4 + 10'.""",
        func=calculate,
    )


def get_rag_search_tool() -> Tool:
    import asyncio
    from app.services.document import query_documents

    def search_documents(query: str) -> str:
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                results = loop.run_until_complete(
                    query_documents(query=query, k=3)
                )
            finally:
                loop.close()

            if not results:
                return "No relevant documents found."

            output = []
            for r in results:
                output.append(
                    f"[{r['filename']}] (score: {r['similarity_score']:.2f})\n{r['content']}"
                )
            return "\n\n".join(output)
        except Exception as e:
            return f"Document search error: {str(e)}"

    return Tool(
        name="rag_search",
        description="""Search through uploaded documents for relevant information.
        Use this when the task involves specific documents, contracts,
        company information, or any content that may have been uploaded.
        Input should be a clear search query.""",
        func=search_documents,
    )


AVAILABLE_TOOLS = {
    "web_search": get_web_search_tool,
    "calculator": get_calculator_tool,
    "rag_search": get_rag_search_tool,
}


def get_tools(tool_names: list[str]) -> list[Tool]:
    tools = []
    for name in tool_names:
        if name in AVAILABLE_TOOLS:
            tools.append(AVAILABLE_TOOLS[name]())
    return tools