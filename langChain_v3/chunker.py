# rag_engine/chunker.py
from typing import Optional
import logging

from .preprocess import chunk_text, sha256_text
from .repository import (
    load_main_texts,
    get_existing_source_hash,
    delete_chunks_for_meta,
    insert_chunk,
)

logger = logging.getLogger(__name__)

def rebuild_chunks(
    chunk_size: int = 350,
    overlap: int = 60,
    limit: Optional[int] = None,   # ✅ 추가
):
    """
    meta_id 기준으로 청킹을 재구성한다.
    - clean_data / raw_data → text
    - text 해시가 바뀐 문서만 재청킹
    """
    rows = load_main_texts(limit=limit)  # ✅ 여기서 limit 받기
    logger.info(f"[CHUNKER] 청킹 대상 문서 수: {len(rows)} (limit={limit})")

    if not rows:
        logger.info("[INFO] 청킹할 문서가 없습니다.")
        return

    for row in rows:
        meta_id = row["meta_id"]
        text = row["text"] or ""

        logger.info(f"[CHUNKER] meta_id={meta_id} 청킹 시작")

        if not text.strip():
            logger.error(f"[SKIP] 빈 텍스트: meta_id={meta_id}")
            continue

        new_hash = sha256_text(
            text + f"\n__chunk_size={chunk_size},overlap={overlap}__"
        )
        old_hash = get_existing_source_hash(meta_id)

        if old_hash == new_hash:
            logger.error(f"[SKIP] 내용 동일, 재청킹 생략: meta_id={meta_id}")
            continue

        delete_chunks_for_meta(meta_id)

        chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)

        for idx, chunk in enumerate(chunks):
            insert_chunk(
                meta_id=meta_id,
                chunk_index=idx,
                text=chunk,
                source_hash=new_hash,
            )

        logger.info(f"[CHUNKER] meta_id={meta_id} 청킹 완료 ({len(chunks)} chunks)")

    logger.info("[DONE] chunks 테이블 재구성 완료")
