"""Unit tests for MongoVectorDatabaseProvider (query construction and bookkeeping).

$vectorSearch itself needs Atlas / mongodb-atlas-local, so the pipeline sent to
MongoDB is asserted against a mocked collection here; end-to-end behavior is
verified against the Docker image (see mongoDockerCompose/).
"""
from unittest.mock import MagicMock

import pytest

from src.core.interfaces.providers.i_embedding_provider import IEmbeddingProvider
from src.core.results.result import Result
from src.infrastructure.providers.mongo_vector_database_provider import (
    MongoVectorDatabaseProvider,
)


class FakeEmbeddings(IEmbeddingProvider):
    dimensions = 3

    def __init__(self):
        self.fail = False

    def embed_documents(self, texts):
        if self.fail:
            return Result.failure("boom")
        return Result.success([[1.0, 0.0, 0.0] for _ in texts])

    def embed_query(self, text):
        if self.fail:
            return Result.failure("boom")
        return Result.success([0.0, 1.0, 0.0])


@pytest.fixture
def embeddings():
    return FakeEmbeddings()


@pytest.fixture
def provider(mongo_db, embeddings, monkeypatch):
    provider = MongoVectorDatabaseProvider(mongo_db, embeddings)

    # mongomock's bulk API lags behind pymongo's ReplaceOne; emulate it with replace_one
    def bulk_write(operations, ordered=False):
        for op in operations:
            mongo_db["document_chunks"].replace_one(op._filter, op._doc, upsert=True)

    monkeypatch.setattr(provider._chunks, "bulk_write", bulk_write, raising=False)
    return provider


def test_upsert_embeds_and_stores_chunks_with_namespace(provider, mongo_db):
    result = provider.upsert_documents(
        "nb-1",
        [
            {"id": "c1", "text": "alpha", "metadata": {"notebook_id": "n1", "source_id": "s1"}},
            {"text": "beta", "metadata": {"notebook_id": "n1", "source_id": "s2"}},
        ],
    )

    assert result.is_success and result.value[0] == "c1" and len(result.value) == 2
    stored = mongo_db["document_chunks"].find_one({"_id": "c1"})
    assert stored["namespace"] == "nb-1"
    assert stored["embedding"] == [1.0, 0.0, 0.0]
    assert stored["metadata"]["source_id"] == "s1"

    # Re-upserting the same id replaces rather than duplicates
    provider.upsert_documents("nb-1", [{"id": "c1", "text": "alpha2", "metadata": {}}])
    assert mongo_db["document_chunks"].count_documents({"_id": "c1"}) == 1
    assert mongo_db["document_chunks"].find_one({"_id": "c1"})["text"] == "alpha2"


def test_upsert_surfaces_embedding_failure(provider, embeddings):
    embeddings.fail = True
    result = provider.upsert_documents("nb-1", [{"text": "x", "metadata": {}}])
    assert result.is_failure and "embed" in result.error.lower()


def test_query_builds_filtered_vector_search_pipeline(embeddings):
    collection = MagicMock()
    collection.aggregate.return_value = [
        {"_id": "c1", "text": "alpha", "metadata": {"notebook_id": "n1"}, "score": 0.9}
    ]
    database = MagicMock()
    database.__getitem__.return_value = collection
    provider = MongoVectorDatabaseProvider(database, embeddings, index_name="idx")

    result = provider.query_similarity("nb-1", "question", limit=5, filters={"notebook_id": "n1"})

    stage = collection.aggregate.call_args[0][0][0]["$vectorSearch"]
    assert stage["index"] == "idx"
    assert stage["path"] == "embedding"
    assert stage["queryVector"] == [0.0, 1.0, 0.0]
    assert stage["limit"] == 5
    assert stage["numCandidates"] >= 5
    assert stage["filter"] == {"namespace": "nb-1", "metadata.notebook_id": "n1"}

    hit = result.value[0]
    assert hit["id"] == "c1" and hit["text"] == "alpha"
    assert hit["certainty"] == pytest.approx(0.9)
    assert hit["distance"] == pytest.approx(0.2)


def test_query_rejects_non_indexed_filter_fields(provider):
    result = provider.query_similarity("nb-1", "q", filters={"chunk_index": 1})
    assert result.is_failure and "chunk_index" in result.error


def test_delete_scopes_to_namespace_and_requires_filters(provider, mongo_db):
    provider.upsert_documents("nb-1", [{"text": "a", "metadata": {"notebook_id": "n1"}}])
    provider.upsert_documents("nb-2", [{"text": "b", "metadata": {"notebook_id": "n1"}}])

    assert provider.delete_documents("nb-1", {}).is_failure
    assert provider.delete_documents("nb-1", {"notebook_id": "n1"}).value == 1
    assert provider.get_document_count("nb-1").value == 0
    assert provider.get_document_count("nb-2", {"notebook_id": "n1"}).value == 1


def test_collection_exists_uses_namespace_registry(provider, mongo_db):
    assert provider.collection_exists("nb-1").value is False
    mongo_db["vector_namespaces"].insert_one({"_id": "nb-1"})
    assert provider.collection_exists("nb-1").value is True
