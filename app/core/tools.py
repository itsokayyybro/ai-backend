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

def get_tools(tool_names: list[str]) -> list[Tool]:
    tools = []
    for name in tool_names:
        if name in AVAILABLE_TOOLS:
            tools.append(AVAILABLE_TOOLS[name]())
    return tools

def get_python_repl_tool() -> Tool:
    from io import StringIO
    import sys

    def run_python(code: str) -> str:
        old_stdout = sys.stdout
        sys.stdout = StringIO()
        try:
            # Strip quotes and markdown code fences
            code = code.strip().strip("'\"")
            # Remove markdown code blocks
            if code.startswith("```"):
                lines = code.split("\n")
                # Remove first line (```python or ```) and last line (```)
                lines = [l for l in lines if not l.strip().startswith("```")]
                code = "\n".join(lines)
            exec(code, {"__builtins__": __builtins__})
            output = sys.stdout.getvalue()
            return output if output else "Code executed successfully with no output."
        except Exception as e:
            return f"Python error: {str(e)}"
        finally:
            sys.stdout = old_stdout

    return Tool(
        name="python_repl",
        description="""Execute Python code and return the output.
        Use this for data analysis, string manipulation, list operations,
        or any task requiring custom Python logic.
        Input should be valid Python code.
        Always use print() to show results.""",
        func=run_python,
    )
    
def get_file_reader_tool() -> Tool:
    import os

    def read_file(filename: str) -> str:
        try:
            filename = filename.strip().strip("'\"")
            safe_path = os.path.join("/app", filename)

            if not os.path.exists(safe_path):
                return f"File not found: {filename}"

            with open(safe_path, "r", encoding="utf-8") as f:
                content = f.read(5000)

            return f"File contents of {filename}:\n{content}"
        except Exception as e:
            return f"File read error: {str(e)}"

    return Tool(
        name="file_reader",
        description="""Read contents of a file by filename.
        Use this to read text files, configuration files, or documents.
        Input should be the filename or relative path.
        Returns up to 5000 characters of file content.""",
        func=read_file,
    )
    
AVAILABLE_TOOLS = {
    "web_search": get_web_search_tool,
    "calculator": get_calculator_tool,
    "rag_search": get_rag_search_tool,
    "python_repl": get_python_repl_tool,
    "file_reader": get_file_reader_tool,
}
