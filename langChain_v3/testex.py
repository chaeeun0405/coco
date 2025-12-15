# build_index.py
from langChain_v3.vectorstore import build_vectorstore

if __name__ == "__main__":
    # 필요하면 chunk_size, overlap 조정
    build_vectorstore(index_dir="faiss_index", chunk_size=500, overlap=100)

#############################

# 벡터 DB 빌드

# from rag_engine.vectorstore import build_vectorstore
# build_vectorstore()


# 벡터 DB 불러오기

# from rag_engine.vectorstore import load_vectorstore
# load_vectorstore
##############################


# 텍스트 수집(Main) → chunker로 조각 → Document 변환 → 임베딩 → FAISS 저장
# 검색 시: Query → 임베딩 → FAISS 검색 → metadata JOIN → 결과 반환


# # search_test.py
# from langChain_v3.rag import semantic_search

# if __name__ == "__main__":
#     query = "등록금 납부 기간 알려줘"
#     results = semantic_search(query, k=3)

#     print(f"Query: {query}")
#     for i, r in enumerate(results, start=1):
#         print(f"\n=== RESULT {i} ===")
#         print("meta_id:", r["meta_id"])
#         print("title  :", r["title"])
#         print("url    :", r["url"])
#         print("score  :", r["score"])
#         print("chunk  :", r["chunk_text"][:200], "...")
