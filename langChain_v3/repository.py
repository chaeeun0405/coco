# rag_engine/repository.py
from typing import List, Optional, Dict, Any
from .db import get_connection


# ========= Main / metadata =========

def load_main_texts(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    TestMain 테이블에서 청킹 대상 텍스트 로드.
    clean_data 우선, 없으면 raw_data 사용.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            sql = """
            SELECT
                M.meta_id,
                COALESCE(M.clean_data, M.raw_data) AS text
            FROM TestMain AS M
            WHERE COALESCE(M.clean_data, M.raw_data) IS NOT NULL
            """
            if limit is not None:
                sql += " LIMIT %s"
                cur.execute(sql, (limit,))
            else:
                cur.execute(sql)
            return cur.fetchall()
    finally:
        conn.close()


def get_metadata(meta_id: str) -> Optional[Dict[str, Any]]:
    """
    특정 meta_id에 대한 metadata 행 조회.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM metadata WHERE meta_id = %s",
                (meta_id,),
            )
            return cur.fetchone()
    finally:
        conn.close()


# ========= chunks =========

def get_existing_source_hash(meta_id: str) -> Optional[str]:
    """
    chunks 테이블에서 meta_id 기준으로
    기존 source_hash 조회.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT source_hash
                FROM chunks
                WHERE meta_id = %s
                LIMIT 1
                """,
                (meta_id,),
            )
            row = cur.fetchone()
            return row["source_hash"] if row else None
    finally:
        conn.close()


def delete_chunks_for_meta(meta_id: str):
    """
    특정 meta_id에 해당하는 모든 chunk 삭제 (재청킹용)

    주의:
    faiss_mapping.chunk_id 가 chunks.chunk_id 를 FK로 참조하므로,
    반드시 faiss_mapping(자식) → chunks(부모) 순서로 삭제해야 함.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # 1) 이 meta_id에 속한 chunks를 참조하는 faiss_mapping 먼저 삭제
            cur.execute(
                """
                DELETE fm
                FROM faiss_mapping fm
                JOIN chunks c ON c.chunk_id = fm.chunk_id
                WHERE c.meta_id = %s
                """,
                (meta_id,),
            )

            # 2) 그 다음 chunks 삭제
            cur.execute(
                "DELETE FROM chunks WHERE meta_id = %s",
                (meta_id,),
            )

        conn.commit()
    finally:
        conn.close()



def insert_chunk(
    meta_id: str,
    chunk_index: int,
    text: str,
    source_hash: str,
):
    """
    chunks 테이블에 단일 chunk INSERT.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO chunks (
                    meta_id,
                    chunk_index,
                    text,
                    source_hash
                )
                VALUES (%s, %s, %s, %s)
                """,
                (meta_id, chunk_index, text, source_hash),
            )
        conn.commit()
    finally:
        conn.close()


def load_all_chunks() -> List[Dict[str, Any]]:
    """
    chunks 테이블 전체 로드.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    chunk_id,
                    meta_id,
                    chunk_index,
                    text
                FROM chunks
                ORDER BY chunk_id
                """
            )
            return cur.fetchall()
    finally:
        conn.close()


# ========= faiss_mapping =========

def clear_faiss_mapping():
    """
    faiss_mapping 테이블 전체 삭제.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM faiss_mapping")
        conn.commit()
    finally:
        conn.close()


def insert_faiss_mapping(faiss_id: int, chunk_id: int, meta_id: str):
    """
    faiss_mapping 테이블에 매핑 INSERT.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO faiss_mapping (faiss_id, chunk_id, meta_id)
                VALUES (%s, %s, %s)
                """,
                (faiss_id, chunk_id, meta_id),
            )
        conn.commit()
    finally:
        conn.close()
