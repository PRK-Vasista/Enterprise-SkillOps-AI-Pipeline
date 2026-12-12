from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

import numpy as np

from skillops.core.exceptions import StorageError
from skillops.core.logging_config import get_logger
from skillops.core.utils import chunk_text

logger = get_logger(__name__)

try:
    import chromadb
except Exception:  # pragma: no cover - fallback is exercised only if chroma is unavailable
    chromadb = None


class HashingEmbedder:
    """
    Purpose: Deterministic local bag-of-tokens hashing embedder enabling 100% offline vector retrieval with zero model downloads.
    Inputs: dimensions (int, default 384) output vector size.
    Outputs: HashingEmbedder producing L2-normalized float vectors.
    """

    def __init__(self, dimensions: int = 384):
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        """
        Purpose: Convert a text string into a deterministic L2-normalized 384-d float vector.
        Inputs: text (str) document chunk or search query.
        Outputs: list[float] unit-length embedding vector.
        """
        vector = np.zeros(self.dimensions, dtype=np.float32)
        tokens = re.findall(r"[a-z0-9_+#.-]+", (text or "").lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            weight = 1.0 + min(len(token), 24) / 24.0
            vector[index] += sign * weight
        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector = vector / norm
        return vector.tolist()

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        """
        Purpose: Embed a batch of text chunks deterministically.
        Inputs: texts (list[str]).
        Outputs: list[list[float]] embedding vectors aligned with input order.
        """
        return [self.embed(text) for text in texts]


class VectorStore:
    """
    Purpose: Persistent local ChromaDB vector store indexing redacted JDs, rubrics, PoC briefs, and notes with RBAC metadata filters.
    Inputs: path (Path) ChromaDB directory, collection_name (str).
    Outputs: VectorStore supporting chunk indexing, metadata-filtered semantic search, and collection reset.
    """

    def __init__(self, path: Path, collection_name: str = "ld_documents"):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self.embedder = HashingEmbedder()
        self.backend = "chromadb"
        if chromadb is None:
            raise StorageError("chromadb is not installed")
        self.client = chromadb.PersistentClient(path=str(self.path))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def index_document(
        self,
        *,
        doc_id: str,
        text: str,
        metadata: dict[str, Any],
        max_chars: int = 700,
    ) -> int:
        """
        Purpose: Chunk, embed, and upsert a redacted document into ChromaDB, replacing any prior chunks for doc_id.
        Inputs: doc_id (str), text (str), metadata (dict[str, Any] incl. access_class), max_chars (int).
        Outputs: int number of chunks indexed.
        """
        chunks = chunk_text(text, max_chars=max_chars)
        if not chunks:
            return 0
        try:
            self.collection.delete(where={"doc_id": doc_id})
        except Exception as exc:
            logger.debug("No existing chunks removed for doc_id=%s: %s", doc_id, exc)
        ids = [f"{doc_id}::chunk::{index}" for index in range(len(chunks))]
        metadatas = [{**metadata, "doc_id": doc_id, "chunk_index": index} for index in range(len(chunks))]
        try:
            self.collection.add(
                ids=ids,
                documents=chunks,
                embeddings=self.embedder.embed_many(chunks),
                metadatas=metadatas,
            )
        except Exception as exc:
            logger.exception("Failed indexing doc_id=%s into ChromaDB: %s", doc_id, exc)
            raise StorageError(f"Vector indexing failed for {doc_id}: {exc}") from exc
        return len(chunks)

    def search(
        self,
        query: str,
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Purpose: Perform cosine-similarity search with optional Chroma metadata filters (e.g., access_class / employee_id).
        Inputs: query (str), n_results (int), where (dict[str, Any] | None).
        Outputs: list[dict[str, Any]] ranked chunk matches with id, text, metadata, distance, and similarity score.
        """
        if self.collection.count() == 0:
            return []
        result = self.collection.query(
            query_embeddings=[self.embedder.embed(query)],
            n_results=min(n_results, self.collection.count()),
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        return [
            {
                "id": ids[index],
                "text": documents[index],
                "metadata": metadatas[index],
                "distance": distances[index],
                "score": max(0.0, 1.0 - float(distances[index])),
            }
            for index in range(len(ids))
        ]

    def count(self) -> int:
        """
        Purpose: Return total number of indexed chunks currently stored in ChromaDB.
        Inputs: None.
        Outputs: int chunk count.
        """
        return int(self.collection.count())

    def reset(self) -> None:
        """
        Purpose: Drop and recreate the ChromaDB collection for a clean re-index.
        Inputs: None.
        Outputs: None.
        """
        name = self.collection.name
        logger.info("Resetting ChromaDB collection '%s'", name)
        self.client.delete_collection(name=name)
        self.collection = self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )
