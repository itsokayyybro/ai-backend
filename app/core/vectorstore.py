import chromadb
from langchain_chroma import Chroma
from app.core.embeddings import get_embedding_model
from functools import lru_cache


CHROMA_PATH = "./chroma_db"
COLLECTION_NAME = "documents"


@lru_cache()
def get_vectorstore() -> Chroma:
    client = chromadb.PersistentClient(path=CHROMA_PATH)

    return Chroma(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding_function=get_embedding_model(),
    )