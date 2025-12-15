# rag_engine/mapping.py
# 매핑 테이블에 저장하는 코드
from .repository import clear_faiss_mapping, insert_faiss_mapping
import logging
logger = logging.getLogger(__name__)

def save_faiss_mapping(vectorstore):
    """
    LangChain FAISS vectorstore에서
    faiss_id ↔ chunk_id, meta_id 매핑을 추출해서
    faiss_mapping 테이블에 저장한다.
    """
    clear_faiss_mapping()

    ntotal = vectorstore.index.ntotal
    print(f"[INFO] FAISS ntotal = {ntotal}")

    for faiss_id in range(ntotal):
        doc_id = vectorstore.index_to_docstore_id[faiss_id]
        doc = vectorstore.docstore.search(doc_id)

        chunk_id = doc.metadata.get("chunk_id")
        meta_id = doc.metadata.get("meta_id")

        insert_faiss_mapping(faiss_id=faiss_id, chunk_id=chunk_id, meta_id=meta_id)

    logger.info("[INFO] faiss_mapping 저장 완료")
