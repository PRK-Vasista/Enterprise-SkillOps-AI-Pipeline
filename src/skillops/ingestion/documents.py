from __future__ import annotations

from typing import Any

from skillops.core.db import Database
from skillops.core.logging_config import get_logger
from skillops.storage.vector import VectorStore

logger = get_logger(__name__)

INDEXABLE_DOC_TYPES = {
    "job_description",
    "learning_module",
    "rubric",
    "policy",
    "assignment_brief",
    "kt_doc",
    "meeting_note",
    "transcript",
}

ROLE_ACCESS = {
    "employee": {"internal"},
    "manager": {"internal", "team"},
    "hr": {"internal", "team", "restricted"},
    "l_and_d": {"internal", "team", "restricted"},
    "auditor": {"internal"},
    "admin": {"internal", "team", "restricted"},
}


class DocumentIndexer:
    """
    Purpose: Index redacted Silver documents into ChromaDB and enforce role-based access-class filtering during search.
    Inputs: db (Database), vector (VectorStore | None).
    Outputs: DocumentIndexer supporting batch indexing and access-controlled semantic search.
    """

    def __init__(self, db: Database, vector: VectorStore | None):
        self.db = db
        self.vector = vector

    def index_all(self, reset: bool = False) -> dict[str, Any]:
        """
        Purpose: Re-index all approved non-resume Silver documents (JDs, rubrics, briefs, KT notes) into ChromaDB.
        Inputs: reset (bool) whether to drop and recreate the ChromaDB collection first.
        Outputs: dict[str, Any] counts of documents_indexed, chunks, and vector_count.
        """
        if self.vector is None:
            logger.warning("Skipping vector indexing: VectorStore unavailable")
            return {"documents_indexed": 0, "chunks": 0, "vector_count": 0, "skipped": True}
        if reset:
            self.vector.reset()
        documents = self.db.query(
            "SELECT * FROM documents WHERE doc_type IN ({}) ORDER BY doc_id".format(
                ",".join("?" for _ in INDEXABLE_DOC_TYPES)
            ),
            tuple(sorted(INDEXABLE_DOC_TYPES)),
        )
        chunks = 0
        indexed = 0
        for document in documents:
            chunks += self.vector.index_document(
                doc_id=document["doc_id"],
                text=f"{document['title']}\n\n{document['text']}",
                metadata={
                    "doc_id": document["doc_id"],
                    "doc_type": document["doc_type"],
                    "employee_id": document.get("employee_id") or "",
                    "access_class": document.get("access_class") or "internal",
                    "version": document.get("version") or "1.0",
                    "effective_date": document.get("effective_date") or "",
                    "title": document["title"],
                },
            )
            indexed += 1
        logger.info("Indexed %d documents (%d chunks) into vector store", indexed, chunks)
        return {"documents_indexed": indexed, "chunks": chunks, "vector_count": self.vector.count()}

    def search(
        self,
        query: str,
        *,
        role: str = "employee",
        employee_id: str | None = None,
        n_results: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Purpose: Execute semantic document search filtered by caller role access class and employee ownership.
        Inputs: query (str), role (str), employee_id (str | None), n_results (int).
        Outputs: list[dict[str, Any]] authorized matching document chunks with similarity scores.
        """
        if self.vector is None:
            return []
        allowed = ROLE_ACCESS.get(role, {"internal"})
        results = self.vector.search(query, n_results=max(n_results * 4, 10))
        filtered: list[dict[str, Any]] = []
        for result in results:
            metadata = result["metadata"]
            access_class = metadata.get("access_class", "internal")
            if access_class not in allowed:
                continue
            if access_class == "team" and metadata.get("employee_id") not in {"", employee_id}:
                continue
            if access_class == "restricted" and role not in {"hr", "l_and_d", "admin"}:
                continue
            filtered.append(result)
            if len(filtered) >= n_results:
                break
        return filtered
