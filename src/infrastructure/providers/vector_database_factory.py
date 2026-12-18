"""Factory for creating vector database providers based on configuration."""
import os
from typing import Optional

from ...core.interfaces.providers.i_vector_database_provider import IVectorDatabaseProvider
from .weaviate_vector_database_provider import WeaviateVectorDatabaseProvider
from .chroma_vector_database_provider import ChromaVectorDatabaseProvider
from .mongo_vector_database_provider import (
    MongoVectorDatabaseProvider,
    DEFAULT_CHUNK_COLLECTION,
    DEFAULT_VECTOR_INDEX_NAME,
)
from .gemini_embedding_provider import GeminiEmbeddingProvider
from ..database.mongo_connection import get_database


def create_vector_database_provider() -> IVectorDatabaseProvider:
    """
    Create a vector database provider based on environment configuration.

    Reads VECTOR_DB_PROVIDER environment variable to determine which provider to use.
    Supported values:
    - "mongodb" (default): Use MongoVectorDatabaseProvider (MongoDB Vector Search)
    - "weaviate": Use WeaviateVectorDatabaseProvider
    - "chroma": Use ChromaVectorDatabaseProvider

    For MongoDB (shares the application database configured by MONGODB_URI / MONGODB_DATABASE):
    - MONGODB_VECTOR_COLLECTION: Chunk collection (default: document_chunks)
    - MONGODB_VECTOR_INDEX_NAME: Vector search index name (default: document_chunks_vector_index)
    - EMBEDDING_MODEL / EMBEDDING_DIMENSIONS: Gemini embedding model and vector size

    For Weaviate:
    - WEAVIATE_URL: URL of the Weaviate instance (default: http://localhost:8080)
    - WEAVIATE_KEY: Optional API key for cloud instances

    For ChromaDB:
    - CHROMA_HOST: Host for client-server mode (if not set, uses persistent local mode)
    - CHROMA_PORT: Port for client-server mode (default: 8000)
    - CHROMA_PERSIST_DIR: Directory to persist data (default: ./chroma_data)

    Returns:
        IVectorDatabaseProvider: Configured vector database provider instance

    Raises:
        ValueError: If an unsupported provider type is specified
    """
    provider_type = get_vector_db_provider_type()

    if provider_type == "mongodb":
        return MongoVectorDatabaseProvider(
            database=get_database(),
            embedding_provider=GeminiEmbeddingProvider(),
            chunk_collection=os.getenv("MONGODB_VECTOR_COLLECTION", DEFAULT_CHUNK_COLLECTION),
            index_name=os.getenv("MONGODB_VECTOR_INDEX_NAME", DEFAULT_VECTOR_INDEX_NAME),
        )

    elif provider_type == "weaviate":
        # Create Weaviate provider
        weaviate_url = os.getenv("WEAVIATE_URL", "http://localhost:8080")
        weaviate_key = os.getenv("WEAVIATE_KEY")
        weaviate_index_type = os.getenv("WEAVIATE_VECTOR_INDEX_TYPE")
        
        return WeaviateVectorDatabaseProvider(
            url=weaviate_url,
            api_key=weaviate_key,
            vector_index_type=weaviate_index_type
        )

    elif provider_type == "chroma":
        # Create ChromaDB provider
        chroma_host = os.getenv("CHROMA_HOST")
        chroma_port = os.getenv("CHROMA_PORT", "8000")
        chroma_persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_data")

        if chroma_host:
            # Client-server mode
            return ChromaVectorDatabaseProvider(
                host=chroma_host,
                port=int(chroma_port)
            )
        else:
            # Persistent local mode
            return ChromaVectorDatabaseProvider(
                persist_directory=chroma_persist_dir
            )

    else:
        raise ValueError(
            f"Unsupported vector database provider: {provider_type}. "
            f"Supported providers: 'mongodb', 'weaviate', 'chroma'"
        )


def get_vector_db_provider_type() -> str:
    """
    Get the configured vector database provider type.

    Returns:
        str: The provider type ("mongodb", "weaviate" or "chroma")
    """
    return os.getenv("VECTOR_DB_PROVIDER", "mongodb").lower()
