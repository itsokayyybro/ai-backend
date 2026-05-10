from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document
from app.core.vectorstore import get_vectorstore
import tempfile
import os
import uuid


text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=50,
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
    k: int = 3
) -> list[dict]:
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