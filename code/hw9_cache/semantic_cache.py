"""Redis vector cache for municipal-transit answers."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

import numpy as np
from redis import Redis
from sentence_transformers import (
    SentenceTransformer,
)

from hw9_cache.config import (
    DEFAULT_SIMILARITY_THRESHOLD,
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL,
    REDIS_DB,
    REDIS_HOST,
    REDIS_PORT,
    SEMANTIC_DOCUMENT_PREFIX,
    SEMANTIC_INDEX_NAME,
)


@dataclass(frozen=True)
class CacheMatch:
    """One semantic-cache match."""

    key: str
    query: str
    answer: str
    similarity: float
    data_version: str
    record_id: str


class SemanticResponseCache:
    """Store and search answer embeddings in Redis."""

    def __init__(
        self,
        threshold: float = (DEFAULT_SIMILARITY_THRESHOLD),
    ) -> None:
        self.threshold = threshold

        self.redis_client = Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            decode_responses=False,
        )

        if not self.redis_client.ping():
            raise ConnectionError("Redis connection failed")

        self.model = SentenceTransformer(EMBEDDING_MODEL)
        dimension = self.model.get_embedding_dimension()

        if dimension != EMBEDDING_DIMENSION:
            raise ValueError(f"Unexpected embedding dimension: {dimension}")

        self._create_index_if_needed()

    def _index_exists(self) -> bool:
        """Return whether the vector index exists."""

        indexes = self.redis_client.execute_command("FT._LIST")
        expected = SEMANTIC_INDEX_NAME.encode("utf-8")

        return expected in indexes

    def _create_index_if_needed(self) -> None:
        """Create the Redis vector index once."""

        if self._index_exists():
            return

        self.redis_client.execute_command(
            "FT.CREATE",
            SEMANTIC_INDEX_NAME,
            "ON",
            "HASH",
            "PREFIX",
            "1",
            SEMANTIC_DOCUMENT_PREFIX,
            "SCHEMA",
            "query",
            "TEXT",
            "answer",
            "TEXT",
            "data_version",
            "TAG",
            "record_id",
            "TAG",
            "created_at",
            "NUMERIC",
            "embedding",
            "VECTOR",
            "HNSW",
            "6",
            "TYPE",
            "FLOAT32",
            "DIM",
            str(EMBEDDING_DIMENSION),
            "DISTANCE_METRIC",
            "COSINE",
        )

        print(
            f"[CACHE] Created Redis vector index {SEMANTIC_INDEX_NAME}",
            flush=True,
        )

    def _encode(
        self,
        query: str,
    ) -> np.ndarray:
        """Return a normalized float32 embedding."""

        embedding = self.model.encode(
            query,
            normalize_embeddings=True,
        )

        return np.asarray(
            embedding,
            dtype=np.float32,
        )

    def _document_key(
        self,
        query: str,
    ) -> str:
        """Create a deterministic prefixed key."""

        digest = hashlib.sha256(query.encode("utf-8")).hexdigest()[:20]

        return f"{SEMANTIC_DOCUMENT_PREFIX}{digest}"

    def put(
        self,
        *,
        query: str,
        answer: str,
        data_version: str,
        record_id: str,
    ) -> str:
        """Store a query, embedding, and answer."""

        key = self._document_key(query)
        embedding = self._encode(query)

        self.redis_client.hset(
            key,
            mapping={
                "query": query,
                "answer": answer,
                "data_version": data_version,
                "record_id": record_id,
                "created_at": str(time.time()),
                "embedding": (embedding.tobytes()),
            },
        )

        return key

    @staticmethod
    def _decode(
        value: bytes | str,
    ) -> str:
        """Decode one Redis response value."""

        if isinstance(value, bytes):
            return value.decode("utf-8")

        return value

    def search(
        self,
        query: str,
        *,
        threshold: float | None = None,
    ) -> tuple[CacheMatch | None, float]:
        """Return a match and best similarity."""

        if self.document_count() == 0:
            return None, 0.0

        active_threshold = self.threshold if threshold is None else threshold
        embedding = self._encode(query)

        result = self.redis_client.execute_command(
            "FT.SEARCH",
            SEMANTIC_INDEX_NAME,
            ("*=>[KNN 1 @embedding $query_vector AS vector_distance]"),
            "PARAMS",
            "2",
            "query_vector",
            embedding.tobytes(),
            "SORTBY",
            "vector_distance",
            "ASC",
            "RETURN",
            "5",
            "query",
            "answer",
            "data_version",
            "record_id",
            "vector_distance",
            "DIALECT",
            "2",
        )

        if not result or int(result[0]) == 0:
            return None, 0.0

        key = self._decode(result[1])
        raw_fields = result[2]

        fields = {
            self._decode(raw_fields[index]): (self._decode(raw_fields[index + 1]))
            for index in range(
                0,
                len(raw_fields),
                2,
            )
        }

        distance = float(fields["vector_distance"])
        similarity = max(
            0.0,
            min(
                1.0,
                1.0 - distance,
            ),
        )

        if similarity < active_threshold:
            return None, similarity

        match = CacheMatch(
            key=key,
            query=fields["query"],
            answer=fields["answer"],
            similarity=similarity,
            data_version=fields["data_version"],
            record_id=fields["record_id"],
        )

        return match, similarity

    def document_count(self) -> int:
        """Return the number of cached documents."""

        return sum(
            1
            for _ in (
                self.redis_client.scan_iter(match=(f"{SEMANTIC_DOCUMENT_PREFIX}*"))
            )
        )

    def clear(self) -> int:
        """Delete only HW9 semantic documents."""

        keys = list(self.redis_client.scan_iter(match=(f"{SEMANTIC_DOCUMENT_PREFIX}*")))

        if not keys:
            return 0

        return int(self.redis_client.delete(*keys))

    def invalidate_record(
        self,
        record_id: str,
    ) -> int:
        """Delete cached answers for one record."""

        keys_to_delete: list[bytes] = []

        for key in self.redis_client.scan_iter(match=(f"{SEMANTIC_DOCUMENT_PREFIX}*")):
            cached_record_id = self.redis_client.hget(
                key,
                "record_id",
            )

            if cached_record_id is None:
                continue

            decoded_record_id = self._decode(cached_record_id)

            if decoded_record_id == record_id:
                keys_to_delete.append(key)

        if not keys_to_delete:
            return 0

        deleted = self.redis_client.delete(*keys_to_delete)

        print(
            f"[CACHE] Invalidated record_id={record_id} documents={deleted}",
            flush=True,
        )

        return int(deleted)

    def close(self) -> None:
        """Close the Redis connection."""

        self.redis_client.close()
