# langChains_v3/rag.py
# FAISS에서 top-k chunk 검색 후, 검색된 결과에 대해 문맥 확장된 청크를 전송
# rag_engine/rag.py
from typing import List, Dict, Any

from langChain_v3.vectorstore import load_vectorstore
from langChain_v3.db import get_connection

#문맥 확장 함수
def expand_context(cur, meta_id: str, center_index: int, window: int = 1) -> str:
    """
    같은 문서(meta_id) 안에서 center_index 주변 청크들을 window 범위만큼 합쳐서
    하나의 텍스트 블록으로 만들어준다.
    예: window = 1 → chunk_index 6,7,8 (±1 확장)
    """
    cur.execute(
        """
        SELECT chunk_index, text
        FROM chunks
        WHERE meta_id = %s
          AND chunk_index BETWEEN %s AND %s
        ORDER BY chunk_index
        """,
        (meta_id, center_index - window, center_index + window),
    )
    rows = cur.fetchall()

    # 텍스트만 정렬된 순서대로 이어붙임
    texts = [r["text"] for r in rows if r["text"]]
    return "\n\n".join(texts)


#   의미 기반 검색 함수 + 문맥 확장.
def semantic_search(
    query: str,
    k: int = 5,
    index_dir: str = "faiss_index",
    window: int = 1,  # 문맥 확장을 위한 추가 파라미터
) -> List[Dict[str, Any]]:
    """
    - FAISS 인덱스에서 top-k chunk 검색
    - 각 chunk의 meta_id를 이용해 metadata에서 title, url 조회
    - 같은 meta_id의 주변 청크(chunk_index ± window)까지 붙여 문맥 확장(context_text) 생성
    - 결과를 리스트[dict] 형태로 반환
    """
    vectorstore, _ = load_vectorstore(index_dir=index_dir)

    # doc, score 튜플들을 가져옴
    docs_and_scores = vectorstore.similarity_search_with_score(query, k=k)

    results: List[Dict[str, Any]] = []

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            for doc, score in docs_and_scores:
                meta = doc.metadata
                meta_id = meta.get("meta_id")
                chunk_id = meta.get("chunk_id")
                chunk_index = meta.get("chunk_index")

                # 문서 제목/URL 조회
                cur.execute(
                    """
                    SELECT title, url
                    FROM metadata
                    WHERE meta_id = %s
                    """,
                    (meta_id,),
                )
                row = cur.fetchone()
                title = row["title"] if row else None
                url = row["url"] if row else None

                # 🔥 문맥 확장 수행
                # chunk_index 주변 window 만큼 청크를 합쳐 context_text 생성
                context_text = expand_context(cur, meta_id, chunk_index, window)

                # 결과 저장
                results.append(
                    {
                        "meta_id": meta_id,
                        "chunk_id": chunk_id,
                        "chunk_index": chunk_index,

                        # 검색 점수(그대로 사용)
                        "score": float(score),

                        # 문서 정보
                        "title": title,
                        "url": url,

                        # 기존 단일 청크 텍스트
                        "chunk_text": doc.page_content,

                        # 🔥 문맥 확장된 블록 (LLM에는 이걸 주면 됨)
                        "context_text": context_text,
                        "context_window": window,
                    }
                )
    finally:
        conn.close()

    return results



