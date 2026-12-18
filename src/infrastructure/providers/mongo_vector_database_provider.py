"""MongoDB vector database provider using Atlas Vector Search ($vectorSearch)."""
import time
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

from pymongo import ReplaceOne
from pymongo.database import Database
from pymongo.errors import PyMongoError
from pymongo.operations import SearchIndexModel

from ...core.interfaces.providers.i_embedding_provider import IEmbeddingProvider
from ...core.interfaces.providers.i_vector_database_provider import IVectorDatabaseProvider
from ...core.results.result import Result

DEFAULT_CHUNK_COLLECTION = "document_chunks"
DEFAULT_NAMESPACE_COLLECTION = "vector_namespaces"
DEFAULT_VECTOR_INDEX_NAME = "document_chunks_vector_index"

# Metadata keys declared as ``filter`` fields in the vector index. $vectorSearch
# can only pre-filter on indexed fields, so extending this set requires
# rebuilding the index.
FILTERABLE_METADATA_KEYS = ("notebook_id", "source_id")

_EMBED_BATCH_SIZE = 100
_MAX_NUM_CANDIDATES = 10000


class MongoVectorDatabaseProvider(IVectorDatabaseProvider):
    """
    IVectorDatabaseProvider backed by MongoDB Atlas Vector Search.

    Works against MongoDB Atlas and the ``mongodb/mongodb-atlas-local`` image.

    Design:
    - All chunks live in ONE physical collection with ONE vector search index.
      The logical ``collection_name`` used by the application (one per notebook)
      is stored in each chunk's ``namespace`` field and applied as a
      pre-filter, which avoids creating a search index per notebook.
    - MongoDB does not embed text, so an ``IEmbeddingProvider`` produces the
      vectors at upsert and query time.
    - With cosine similarity, ``vectorSearchScore`` equals (1 + cos) / 2, which
      is exactly Weaviate's ``certainty``; ``distance`` is derived from it so
      callers see the same result shape as the other providers.
    """

    def __init__(
        self,
        database: Database,
        embedding_provider: IEmbeddingProvider,
        chunk_collection: str = DEFAULT_CHUNK_COLLECTION,
        namespace_collection: str = DEFAULT_NAMESPACE_COLLECTION,
        index_name: str = DEFAULT_VECTOR_INDEX_NAME,
        similarity: str = "cosine",
        index_ready_timeout_seconds: float = 30.0,
    ):
        self._db = database
        self._embedding_provider = embedding_provider
        self._chunks = database[chunk_collection]
        self._namespaces = database[namespace_collection]
        self._index_name = index_name
        self._similarity = similarity
        self._index_ready_timeout = index_ready_timeout_seconds

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _metadata_filter(filters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Translate flat metadata filters to dotted Mongo paths."""
        return {f"metadata.{key}": value for key, value in (filters or {}).items()}

    def _index_definition(self) -> Dict[str, Any]:
        fields: List[Dict[str, Any]] = [
            {
                "type": "vector",
                "path": "embedding",
                "numDimensions": self._embedding_provider.dimensions,
                "similarity": self._similarity,
            },
            {"type": "filter", "path": "namespace"},
        ]
        fields.extend(
            {"type": "filter", "path": f"metadata.{key}"} for key in FILTERABLE_METADATA_KEYS
        )
        return {"fields": fields}

    def _ensure_vector_index(self) -> None:
        existing = list(self._chunks.list_search_indexes(self._index_name))
        if existing:
            return

        self._chunks.create_search_index(
            SearchIndexModel(
                definition=self._index_definition(),
                name=self._index_name,
                type="vectorSearch",
            )
        )
        self._wait_until_queryable()

    def _wait_until_queryable(self) -> None:
        """Atlas builds search indexes asynchronously; wait briefly so first queries work."""
        deadline = time.monotonic() + self._index_ready_timeout
        while time.monotonic() < deadline:
            indexes = list(self._chunks.list_search_indexes(self._index_name))
            if indexes and indexes[0].get("queryable"):
                return
            time.sleep(1.0)

    # ---------------------------------------------------------- IVectorDatabase

    def create_collection_if_not_exists(
        self,
        collection_name: str,
        properties: Optional[List[Dict[str, Any]]] = None
    ) -> Result[None]:
        """
        Register a logical collection (namespace) and ensure the shared indexes exist.

        ``properties`` is accepted for interface compatibility; MongoDB is
        schemaless so it is ignored.
        """
        try:
            self._chunks.create_index([("namespace", 1), ("metadata.notebook_id", 1)])
            self._chunks.create_index([("namespace", 1), ("metadata.source_id", 1)])
            self._ensure_vector_index()

            self._namespaces.update_one(
                {"_id": collection_name},
                {"$setOnInsert": {"created_at": datetime.utcnow()}},
                upsert=True,
            )
            return Result.success(None)
        except PyMongoError as e:
            return Result.failure(
                f"Failed to create collection: {str(e)}. "
                "Vector search requires MongoDB Atlas or the mongodb-atlas-local image."
            )

    def upsert_documents(
        self,
        collection_name: str,
        documents: List[Dict[str, Any]]
    ) -> Result[List[str]]:
        try:
            if not documents:
                return Result.success([])

            document_ids: List[str] = []
            operations: List[ReplaceOne] = []

            for start in range(0, len(documents), _EMBED_BATCH_SIZE):
                batch = documents[start:start + _EMBED_BATCH_SIZE]
                embed_result = self._embedding_provider.embed_documents(
                    [doc.get("text", "") for doc in batch]
                )
                if embed_result.is_failure:
                    return Result.failure(f"Failed to embed documents: {embed_result.error}")

                for doc, vector in zip(batch, embed_result.value):
                    doc_id = str(doc.get("id") or uuid.uuid4())
                    document_ids.append(doc_id)
                    operations.append(ReplaceOne(
                        {"_id": doc_id},
                        {
                            "namespace": collection_name,
                            "text": doc.get("text", ""),
                            "embedding": vector,
                            "metadata": doc.get("metadata", {}),
                            "created_at": datetime.utcnow(),
                        },
                        upsert=True,
                    ))

            self._chunks.bulk_write(operations, ordered=False)
            return Result.success(document_ids)
        except PyMongoError as e:
            return Result.failure(f"Failed to upsert documents: {str(e)}")

    def query_similarity(
        self,
        collection_name: str,
        query_text: str,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> Result[List[Dict[str, Any]]]:
        try:
            unsupported = [k for k in (filters or {}) if k not in FILTERABLE_METADATA_KEYS]
            if unsupported:
                return Result.failure(
                    f"Unsupported filter field(s) {unsupported}; "
                    f"filterable fields: {list(FILTERABLE_METADATA_KEYS)}"
                )

            embed_result = self._embedding_provider.embed_query(query_text)
            if embed_result.is_failure:
                return Result.failure(f"Failed to embed query: {embed_result.error}")

            # Over-request candidates for better recall with approximate (ANN) search
            num_candidates = min(max(limit * 20, 100), _MAX_NUM_CANDIDATES)

            pipeline = [
                {
                    "$vectorSearch": {
                        "index": self._index_name,
                        "path": "embedding",
                        "queryVector": embed_result.value,
                        "numCandidates": num_candidates,
                        "limit": limit,
                        "filter": {
                            "namespace": collection_name,
                            **self._metadata_filter(filters),
                        },
                    }
                },
                {
                    "$project": {
                        "text": 1,
                        "metadata": 1,
                        "score": {"$meta": "vectorSearchScore"},
                    }
                },
            ]

            results = []
            for doc in self._chunks.aggregate(pipeline):
                score = doc.get("score")
                results.append({
                    "id": str(doc["_id"]),
                    "text": doc.get("text", ""),
                    "metadata": doc.get("metadata", {}),
                    "distance": (2.0 - 2.0 * score) if score is not None else None,
                    "certainty": score,
                })

            return Result.success(results)
        except PyMongoError as e:
            return Result.failure(f"Failed to query similarity: {str(e)}")

    def delete_documents(
        self,
        collection_name: str,
        filters: Dict[str, Any]
    ) -> Result[int]:
        try:
            if not filters:
                return Result.failure("No filters provided for deletion")

            result = self._chunks.delete_many({
                "namespace": collection_name,
                **self._metadata_filter(filters),
            })
            return Result.success(result.deleted_count)
        except PyMongoError as e:
            return Result.failure(f"Failed to delete documents: {str(e)}")

    def collection_exists(self, collection_name: str) -> Result[bool]:
        try:
            exists = self._namespaces.count_documents({"_id": collection_name}, limit=1) > 0
            return Result.success(exists)
        except PyMongoError as e:
            return Result.failure(f"Failed to check collection existence: {str(e)}")

    def get_document_count(
        self,
        collection_name: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> Result[int]:
        try:
            count = self._chunks.count_documents({
                "namespace": collection_name,
                **self._metadata_filter(filters),
            })
            return Result.success(count)
        except PyMongoError as e:
            return Result.failure(f"Failed to get document count: {str(e)}")

    def close(self):
        """No-op: the MongoClient is shared process-wide and closed at shutdown."""
        return None
