"""Embedding provider interface - defined in Core, implemented in Infrastructure."""
from abc import ABC, abstractmethod
from typing import List

from ...results.result import Result


class IEmbeddingProvider(ABC):
    """
    Interface for turning text into dense vectors.

    Vector databases such as MongoDB do not embed text themselves, so the
    vector database provider depends on this abstraction to embed document
    chunks at ingestion time and queries at search time.
    """

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Number of dimensions of every vector produced by this provider."""
        pass

    @abstractmethod
    def embed_documents(self, texts: List[str]) -> Result[List[List[float]]]:
        """
        Embed a batch of document chunks.

        Returns:
            Result[List[List[float]]]: One vector per input text, in input order
        """
        pass

    @abstractmethod
    def embed_query(self, text: str) -> Result[List[float]]:
        """
        Embed a search query.

        Returns:
            Result[List[float]]: A single vector
        """
        pass
