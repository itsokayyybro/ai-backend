from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.document import DocumentResponse, QueryRequest, QueryResponse, QueryResult, RAGResponse
from app.services.document import ingest_document, query_documents, list_documents, delete_document, answer_question, answer_question_stream
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_TYPES = ["application/pdf", "text/plain","application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not supported. Allowed: PDF, TXT"
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File too large. Maximum size is 10MB"
        )

    result = await ingest_document(
        content=content,
        filename=file.filename,
        file_type=file.content_type,
    )

    return DocumentResponse(**result)


@router.post("/query", response_model=QueryResponse)
async def query(
    data: QueryRequest,
    current_user: User = Depends(get_current_user)
):
    results = await query_documents(
        query=data.query,
        k=data.k,
    )

    return QueryResponse(
        query=data.query,
        results=[QueryResult(**r) for r in results]
    )


@router.get("/", response_model=list[DocumentResponse])
async def get_documents(
    current_user: User = Depends(get_current_user)
):
    return await list_documents()


@router.delete("/{doc_id}")
async def delete(
    doc_id: str,
    current_user: User = Depends(get_current_user)
):
    deleted = await delete_document(doc_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return {"message": "Document deleted successfully"}

@router.post("/ask", response_model=None)
async def ask(
    data: QueryRequest,
    current_user: User = Depends(get_current_user)
):
    if data.stream:
        return StreamingResponse(
            answer_question_stream(
                question=data.query,
                k=data.k,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )

    result = await answer_question(
        question=data.query,
        k=data.k,
    )
    return RAGResponse(**result)