from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import re
import difflib

# ===============================
# ✅ 초성 처리 로직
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
    """
    입력이 초성만으로 이루어졌는지 확인
    예: 'ㅋㅍㅅㅁ' → True
        '캠퍼스맵' → False
    """
    if not text:
        return False
    return all(ch in CHOSUNG_LIST for ch in text)


app = FastAPI()


def correct_typo(msg: str, categories: list[str]) -> str | None:
    matches = difflib.get_close_matches(
        msg, categories, n=1, cutoff=0.6  # 가장 비슷한 1개만  # 유사도 기준 (0~1)
    )
    return matches[0] if matches else None


# 프론트(React)에서 호출 가능하게 CORS 허용
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok"}


# ✅ 카테고리 응답 사전
CATEGORY_RESPONSES = {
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


@app.post("/chat")
def chat(req: ChatRequest):
    msg = req.message.strip()

    # 1️⃣ 이모지 + 특수문자 제거
    msg = re.sub(r"[^\w가-힣]", "", msg)

    categories = list(CATEGORY_RESPONSES.keys())

    # 2️⃣ 정확히 일치하는 카테고리
    if msg in CATEGORY_RESPONSES:
        data = CATEGORY_RESPONSES[msg]
        return {
            "type": "category",
            "category": msg,
            "reply": data["reply"],
            "suggestions": [
                f"{msg} 상세 안내",
                f"{msg} 이용 방법",
                f"{msg} 관련 질문",
            ],
        }

    # 3️⃣ ⭐ 키워드 포함 문장 인식 (여기가 핵심)
    for category, data in CATEGORY_RESPONSES.items():
        if category in msg:
            return {
                "type": "category",
                "category": category,
                "reply": data["reply"],
                "suggestions": [
                    f"{category} 상세 안내",
                    f"{category} 이용 방법",
                    f"{category} 관련 질문",
                ],
            }

    # 4️⃣ 초성 검색
    if is_chosung_input(msg):
        user_chosung = msg
    else:
        user_chosung = get_chosung(msg)

    for category, data in CATEGORY_RESPONSES.items():
        if user_chosung == data["chosung"]:
            return {
                "type": "category",
                "category": category,
                "reply": data["reply"],
                "suggestions": [
                    f"{category} 상세 안내",
                    f"{category} 이용 방법",
                    f"{category} 관련 질문",
                ],
            }

    # 5️⃣ 오타 보정
    corrected = correct_typo(msg, categories)
    if corrected:
        data = CATEGORY_RESPONSES[corrected]
        return {
            "type": "category",
            "category": corrected,
            "reply": data["reply"],
            "suggestions": [
                f"{corrected} 상세 안내",
                f"{corrected} 이용 방법",
                f"{corrected} 관련 질문",
            ],
        }

    # 6️⃣ fallback
    return {"type": "text", "reply": f"아직 학습되지 않은 질문이에요: {req.message}"}
