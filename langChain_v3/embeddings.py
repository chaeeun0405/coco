# # rag_engine/embeddings.py
# # 임베딩 모델 로더
# from langchain_community.embeddings import HuggingFaceEmbeddings


# def load_embedding_model():
#     """
#     HuggingFace 임베딩 모델 로더.
#     한국어용 ko-sbert-nli 사용.
#     """
#     return HuggingFaceEmbeddings(
#         model_name="jhgan/ko-sbert-nli",
#         model_kwargs={"device": "cuda"},
#         encode_kwargs={"normalize_embeddings": True},
#     )
# rag_engine/embeddings.py
from langchain_openai import OpenAIEmbeddings
import os


def load_embedding_model():
    """
    OpenAI 임베딩 모델 로더.
    text-embedding-3-small (저렴 + 성능 충분)
    """
    return OpenAIEmbeddings(
        model="text-embedding-3-small",
        api_key=os.environ["OPENAI_API_KEY"],
    )
