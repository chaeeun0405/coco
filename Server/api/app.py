from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import re
import difflib
from pathlib import Path
from typing import Optional, List, Dict, Any
from collections import defaultdict

# from langChain_v3.RAGLLM.rag_llm_for_server import answer_with_rag_for_server
from pathlib import Path
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path("C:/Users/s7302/Downloads/coco/muhanchatbot-main")
# ===============================
# FastAPI
# ===============================
app = FastAPI(title="∞ Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===============================
# In-memory session chat store
# ===============================
CHAT_DB: Dict[str, List[Dict[str, str]]] = defaultdict(list)


def load_history(session_id: str) -> List[Dict[str, str]]:
    return CHAT_DB.get(session_id, [])


def save_turn(session_id: str, user_msg: str, assistant_msg: str) -> None:
    CHAT_DB[session_id].append({"role": "user", "content": user_msg})
    CHAT_DB[session_id].append({"role": "assistant", "content": assistant_msg})


# ===============================
# Request Models
# ===============================
class AskRequest(BaseModel):
    question: str
    sessionId: str


# ===============================
# Health
# ===============================
@app.get("/api/health")
def health():
    return {"status": "ok"}


# ===============================
# 초성 유틸
# ===============================
CHOSUNG_LIST = [
    "ㄱ",
    "ㄲ",
    "ㄴ",
    "ㄷ",
    "ㄸ",
    "ㄹ",
    "ㅁ",
    "ㅂ",
    "ㅃ",
    "ㅅ",
    "ㅆ",
    "ㅇ",
    "ㅈ",
    "ㅉ",
    "ㅊ",
    "ㅋ",
    "ㅌ",
    "ㅍ",
    "ㅎ",
]


def get_chosung(text: str) -> str:
    result = []
    for ch in text:
        code = ord(ch)
        if 0xAC00 <= code <= 0xD7A3:
            idx = (code - 0xAC00) // 588
            result.append(CHOSUNG_LIST[idx])
    return "".join(result)


def is_chosung_input(text: str) -> bool:
    return bool(text) and all(ch in CHOSUNG_LIST for ch in text)


def correct_typo(msg: str, categories: List[str]) -> Optional[str]:
    matches = difflib.get_close_matches(msg, categories, n=1, cutoff=0.6)
    return matches[0] if matches else None


# ===============================
# 카테고리 데이터
# ===============================
CATEGORY_DATA: Dict[str, Dict[str, Any]] = {
    "캠퍼스맵": {
        "reply": "가천대학교 캠퍼스맵 안내입니다.",
        "chosung": "ㅋㅍㅅㅁ",
        "questions": [
            "캠퍼스맵 링크",
            "가천대 건물 위치",
            "AI관",
            "비전타워",
            "바이오나노",
        ],
    },
    "학사일정": {
        "reply": "학사일정 안내입니다.",
        "chosung": "ㅎㅅㅇㅈ",
        "questions": ["학사일정 언제 공개돼?", "휴학 신청 기간", "복학 신청 기간"],
    },
    "수강신청": {
        "reply": "수강신청 관련 안내입니다.",
        "chosung": "ㅅㄱㅅㅊ",
        "questions": ["수강신청 기간", "수강신청 정정 기간", "수강신청 방법"],
    },
    "교내연락처": {
        "reply": "교내 주요 부서 연락처 안내입니다.",
        "chosung": "ㄱㄴㅇㄹㅊ",
        "questions": ["학사팀 연락처", "장학팀 연락처", "시설팀 연락처"],
    },
    "등록금": {
        "reply": "등록금 납부 안내입니다.",
        "chosung": "ㄷㄹㄱ",
        "questions": ["등록금 납부 기간", "등록금 분할납부", "등록금 고지서 확인"],
    },
    "편의시설": {
        "reply": "편의시설 안내입니다.",
        "chosung": "ㅍㅇㅅㅅ",
        "questions": ["학교 식당 위치", "편의점 위치", "ATM 위치"],
    },
    "도서관": {
        "reply": "도서관 이용 안내입니다.",
        "chosung": "ㄷㅅㄱ",
        "questions": ["운영시간", "좌석 예약 방법", "대출/반납 규정"],
    },
}


# ===============================
# 카테고리 응답 빌더 (핵심)
# ===============================
def category_suggestions(category: str, limit: int = 6) -> List[str]:
    return CATEGORY_DATA.get(category, {}).get("questions", [])[:limit]


def category_prompt(category: str) -> str:
    if category == "교내연락처":
        return "어떤 부서를 찾으시나요?"
    if category == "캠퍼스맵":
        return "어느 위치를 찾으시나요?"
    if category == "도서관":
        return "어떤 이용 정보가 필요하신가요?"
    return "어떤 도움이 필요하세요?"


def build_category_response(
    category: str,
    *,
    raw_question: str,
    corrected_from: Optional[str] = None,
) -> Dict[str, Any]:
    base = CATEGORY_DATA[category]["reply"]
    prompt = category_prompt(category)

    if corrected_from:
        reply = (
            f"‘{corrected_from}’은 ‘{category}’으로 보정해서 안내드릴게요. "
            f"{base} {prompt}"
        )
    else:
        reply = f"{base} {prompt}"

    resp: Dict[str, Any] = {
        "type": "category",
        "category": category,
        "reply": reply,
        "suggestions": category_suggestions(category),
    }

    if corrected_from:
        resp["corrected"] = {"from": corrected_from, "to": category}

    return resp


# ===============================
# /api/ask
# ===============================
@app.post("/api/ask")
def ask(req: AskRequest):
    raw_question = req.question
    session_id = req.sessionId

    msg = re.sub(r"[^0-9A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ]", "", raw_question.strip())
    categories = list(CATEGORY_DATA.keys())

    # 1) 포함 매칭
    for category in CATEGORY_DATA:
        if category in msg:
            resp = build_category_response(category, raw_question=raw_question)
            save_turn(session_id, raw_question, resp["reply"])
            return resp

    # 2) 초성 매칭
    user_chosung = msg if is_chosung_input(msg) else get_chosung(msg)
    for category, data in CATEGORY_DATA.items():
        if user_chosung == data["chosung"]:
            resp = build_category_response(category, raw_question=raw_question)
            save_turn(session_id, raw_question, resp["reply"])
            return resp

    # 3) 오타 보정
    corrected = correct_typo(msg, categories)
    if corrected:
        resp = build_category_response(
            corrected,
            raw_question=raw_question,
            corrected_from=msg,
        )
        save_turn(session_id, raw_question, resp["reply"])
        return resp

        # 4) RAG fallback
        # rag_result = answer_with_rag_for_server(raw_question)
        # answer = rag_result.get("answer", "")
        # contexts = rag_result.get("contexts", [])

        # if not answer or not contexts:
        # fallback = "관련 문서를 찾지 못했습니다. 아래 추천 질문을 눌러보세요."
        # suggestions = build_recommendations_from_categories()
        # save_turn(session_id, raw_question, fallback)
        # return {"type": "fallback", "reply": fallback, "suggestions": suggestions}

    # save_turn(session_id, raw_question, answer)
    # return {"type": "rag", "reply": answer, "contexts": contexts}


# ===============================
# 자동완성
# ===============================
def resolve_category_from_query(q_clean: str) -> Optional[str]:
    categories = list(CATEGORY_DATA.keys())

    # 1) 포함 매칭 (예: "도서관")
    for c in categories:
        if c in q_clean:
            return c

    # 2) 초성 매칭 (예: "ㄷㅅㄱ")
    q_ch = q_clean if is_chosung_input(q_clean) else get_chosung(q_clean)
    for c, data in CATEGORY_DATA.items():
        if q_ch == data["chosung"]:
            return c

    # 3) 오타 보정
    corrected = correct_typo(q_clean, categories)
    return corrected


@app.get("/api/autocomplete")
def autocomplete(query: str = Query(..., min_length=1), limit: int = 10):
    print("🔥 HIT /api/autocomplete:", query, "limit=", limit)  # <= 이 줄
    q_clean = re.sub(r"[^0-9A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ]", "", query.strip())
    if not q_clean:
        return {"query": query, "suggestions": []}

    resolved = resolve_category_from_query(q_clean)
    # ✅ 초성/오타/포함으로 카테고리가 잡히면 "표시용" 추천을 먼저 내려줌
    if resolved:
        suggestions = [
            f"{resolved} 검색하기",
            f"{resolved} 정보",
            f"{resolved} 조회",
        ]

        # 원하시면 여기서 도서관 운영시간 같은 질문도 같이 붙일 수 있음
        suggestions.extend(category_suggestions(resolved, limit=6))

        # limit 적용
        suggestions = suggestions[:limit]
        return {
            "query": query,
            "resolvedCategory": resolved,
            "suggestions": suggestions,
        }

    # ✅ 카테고리 못 잡으면 기존 로직대로(질문 풀에서 초성/접두 매칭)
    q_ch = q_clean if is_chosung_input(q_clean) else get_chosung(q_clean)

    pool = build_question_pool()
    results: List[str] = []

    for item in pool:
        clean = re.sub(r"[^\w가-힣]", "", item)
        ch = get_chosung(clean)
        if ch.startswith(q_ch) or clean.startswith(q_clean):
            results.append(item)
        if len(results) >= limit:
            break

    return {"query": query, "suggestions": results}


def build_question_pool() -> List[str]:
    pool: List[str] = []
    for data in CATEGORY_DATA.values():
        pool.extend(data.get("questions", []))
    return pool


def build_recommendations_from_categories(limit: int = 8) -> List[str]:
    return build_question_pool()[:limit]


# ===============================
# React dist 서빙
# ===============================
# ✅ 프로젝트 루트(muhanchatbot-main)까지 올라가기
# FastAPI 파일 위치에 따라 parent 개수가 달라질 수 있어서,
# 가장 안전하게 "루트 폴더명" 기준으로 찾는 방법을 추천합니다.
root = BASE_DIR

FRONTEND_DIR = root / "dist" / "public"

print("FRONTEND_DIR =", FRONTEND_DIR)
print("INDEX EXISTS =", (FRONTEND_DIR / "index.html").exists())

app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
