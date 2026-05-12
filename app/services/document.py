from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document
from app.core.vectorstore import get_vectorstore
import tempfile
import os
import uuid
from app.services.llm import generate_text
from app.schemas.llm import GenerateRequest
from typing import AsyncGenerator
from app.config import get_settings


settings = get_settings()

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.CHUNK_SIZE,
    chunk_overlap=settings.CHUNK_OVERLAP,
    length_function=len,
    separators=["\n\n", "\n", ". ", " ", ""],
)


async def ingest_document(
    content: bytes,
    filename: str,
    file_type: str
) -> dict:
    # Save to temp file for loading
    suffix = ".pdf" if file_type == "application/pdf" else ".txt"

    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=suffix
    ) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # Load document based on type
        if file_type == "application/pdf":
            loader = PyPDFLoader(tmp_path)
        elif file_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            from langchain_community.document_loaders import Docx2txtLoader
            loader = Docx2txtLoader(tmp_path)
        else:
            loader = TextLoader(tmp_path, encoding="utf-8")

        pages = loader.load()

        # Split into chunks
        chunks = text_splitter.split_documents(pages)

        # Add metadata to each chunk
        doc_id = str(uuid.uuid4())
        for chunk in chunks:
            chunk.metadata.update({
                "doc_id": doc_id,
                "filename": filename,
                "file_type": file_type,
            })

        # Store in vector database
        vectorstore = get_vectorstore()
        vectorstore.add_documents(chunks)

        return {
            "doc_id": doc_id,
            "filename": filename,
            "chunks_created": len(chunks),
            "total_pages": len(pages),
        }

    finally:
        os.unlink(tmp_path)


async def query_documents(
    query: str,
    k: int = None
) -> list[dict]:
    if k is None:
        k = settings.RETRIEVAL_K
    
    vectorstore = get_vectorstore()
    results = vectorstore.similarity_search_with_score(
        query=query,
        k=k,
    )

    return [
        {
            "content": doc.page_content,
            "filename": doc.metadata.get("filename"),
            "doc_id": doc.metadata.get("doc_id"),
            "similarity_score": float(score),
        }
        for doc, score in results
    ]


async def list_documents() -> list[dict]:
    vectorstore = get_vectorstore()
    collection = vectorstore._collection

    results = collection.get(include=["metadatas"])

    seen = {}
    for metadata in results["metadatas"]:
        doc_id = metadata.get("doc_id")
        if doc_id and doc_id not in seen:
            seen[doc_id] = {
                "doc_id": doc_id,
                "filename": metadata.get("filename"),
                "file_type": metadata.get("file_type"),
            }

    return list(seen.values())


async def delete_document(doc_id: str) -> bool:
    vectorstore = get_vectorstore()
    collection = vectorstore._collection

    results = collection.get(
        where={"doc_id": doc_id},
        include=["metadatas"]
    )

    if not results["ids"]:
        return False

    collection.delete(where={"doc_id": doc_id})
    return True

async def answer_question(
    question: str,
    k: int = None
) -> dict:
    if k is None:
        k = settings.RETRIEVAL_K
    # rest unchanged
    # Step 1 — Retrieve relevant chunks
    results = await query_documents(query=question, k=k)

    if not results:
        return {
            "answer": "No relevant documents found to answer this question.",
            "sources": [],
            "question": question,
        }

    # Step 2 — Build context from chunks
    context_parts = []
    for i, result in enumerate(results, 1):
        context_parts.append(
            f"[Source {i} - {result['filename']}]\n{result['content']}"
        )
    context = "\n\n".join(context_parts)

    # Step 3 — Build the RAG prompt
    system_prompt = """You are a precise document assistant.
Your job is to answer questions based strictly on the provided context.

Rules you must follow:
- Only use information from the provided context
- If the answer is not in the context, say "I cannot find this information in the provided documents"
- Always mention which source contains the information
- Be concise and precise
- Never make up or infer information not explicitly stated"""

    user_message = f"""Context:
{context}

Question: {question}

Answer based only on the context above:"""

    # Step 4 — Generate answer using LLM
    request = GenerateRequest(
        system_prompt=system_prompt,
        user_message=user_message,
        temperature=0.1,
        stream=False,
    )

    response = await generate_text(request)

    # Step 5 — Return answer with sources
    return {
        "answer": response.content,
        "question": question,
        "sources": [
            {
                "filename": r["filename"],
                "doc_id": r["doc_id"],
                "similarity_score": r["similarity_score"],
                "excerpt": r["content"][:200] + "..."
            }
            for r in results
        ],
        "tokens_used": response.total_tokens,
    }
    
async def answer_question_stream(
    question: str,
    k: int = 3
) -> AsyncGenerator[str, None]:
    # Step 1, 2, 3 — identical to non-streaming
    results = await query_documents(query=question, k=k)

    if not results:
        yield "data: No relevant documents found.\n\n"
        yield "data: [DONE]\n\n"
        return

    context_parts = []
    for i, result in enumerate(results, 1):
        context_parts.append(
            f"[Source {i} - {result['filename']}]\n{result['content']}"
        )
    context = "\n\n".join(context_parts)

    system_prompt = """You are a precise document assistant.
Your job is to answer questions based strictly on the provided context.

Rules you must follow:
- Only use information from the provided context
- If the answer is not in the context, say "I cannot find this information in the provided documents"
- Always mention which source contains the information
- Be concise and precise
- Never make up or infer information not explicitly stated"""

    user_message = f"""Context:
{context}

Question: {question}

Answer based only on the context above:"""

    # Step 4 — streaming LLM call
    from langchain_core.messages import SystemMessage, HumanMessage
    from app.core.llm_client import get_llm

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message),
    ]

    llm = get_llm(temperature=0.1, streaming=True)

    try:
        async for chunk in llm.astream(messages):
            if chunk.content:
                yield f"data: {chunk.content}\n\n"
    except Exception as e:
        yield "data: [ERROR] AI service unavailable\n\n"
    finally:
        # Append sources at end of stream
        import json
        sources = [
            {
                "filename": r["filename"],
                "doc_id": r["doc_id"],
                "similarity_score": r["similarity_score"],
            }
            for r in results
        ]
        yield f"data: [SOURCES]{json.dumps(sources)}\n\n"
        yield "data: [DONE]\n\n"