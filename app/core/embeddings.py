from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from functools import lru_cache


@lru_cache()
def get_embedding_model():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )