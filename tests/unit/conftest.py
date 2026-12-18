"""Shared fixtures for unit tests."""
import mongomock
import pytest


@pytest.fixture
def mongo_db():
    """In-memory MongoDB database (mongomock) for repository unit tests."""
    client = mongomock.MongoClient()
    yield client["discovery_test"]
    client.close()
