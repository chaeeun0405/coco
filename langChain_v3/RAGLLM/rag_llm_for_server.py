from typing import Dict, Any, List

from langChain_v3.RAGLLM.rag import semantic_search
from langChain_v3.RAGLLM.llm_service import generate_answer


def answer_with_rag_for_server(
    question: str,
    k: int = 5,
    window: int = 1,
    index_dir: str = "faiss_index",
) -> Dict[str, Any]:
    """
    FastAPI 서버 전용 RAG 응답 함수
    - LLM 로딩 ❌
    - JSON-friendly 반환
    """

    # 1️⃣ 문서 검색
    retrieved: List[Dict[str, Any]] = semantic_search(
        query=question,
        k=k,
        window=window,
        index_dir=index_dir,
    )

    # 2️⃣ 검색 실패
    if not retrieved:
        answer = generate_answer(
            user_prompt=question,
            system_prompt=(
                "당신은 가천대학교 AI 챗봇입니다.\n"
                "관련 문서를 찾지 못한 경우, 일반적인 안내만 간단히 제공하세요.\n"
                "추측하지 말고 한국어로 답변하세요."
            ),
        )
        return {
            "answer": answer,
            "contexts": [],
            "used_rag": False,
        }

    # 3️⃣ 컨텍스트 구성
    context_blocks = []
    for r in retrieved:
        context_blocks.append(
            f"[제목] {r.get('title','')}\n"
            f"[URL] {r.get('url','')}\n"
            f"[내용]\n{r.get('context_text','')}"
        )

    context_text = "\n\n---\n\n".join(context_blocks)

    system_prompt = (
        "당신은 가천대학교 학사정보 RAG 어시스턴트입니다.\n"
        "아래 제공된 컨텍스트에 근거해서만 답변하세요.\n"
        "컨텍스트에 없는 내용은 '확인할 수 없습니다'라고 답하세요.\n"
        "한국어 존댓말로 1~3문장으로 답변하세요."
    )

    user_prompt = (
        f"[컨텍스트]\n{context_text}\n\n"
        f"[질문]\n{question}\n\n"
        "위 컨텍스트만 사용해 답변하세요."
    )

    # 4️⃣ LLM 호출 (이미 로드된 LLM)
    answer = generate_answer(
        user_prompt=user_prompt,
        system_prompt=system_prompt,
    )

    return {
        "answer": answer,
        "contexts": retrieved,
        "used_rag": True,
        "k": k,
        "window": window,
    }
