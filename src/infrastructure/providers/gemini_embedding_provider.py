"""Gemini embedding provider implementation using the Google Gen AI SDK."""
import os
from typing import List, Optional

from ...core.interfaces.providers.i_embedding_provider import IEmbeddingProvider
from ...core.results.result import Result

DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
DEFAULT_EMBEDDING_DIMENSIONS = 768


class GeminiEmbeddingProvider(IEmbeddingProvider):
    """
    Concrete IEmbeddingProvider using Gemini embedding models.

    Documents and queries use different task types (RETRIEVAL_DOCUMENT /
    RETRIEVAL_QUERY), which Gemini optimizes for retrieval quality.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        dimensions: Optional[int] = None,
    ):
        self._api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not self._api_key:
            raise ValueError(
                "Gemini API key must be provided via parameter or GEMINI_API_KEY/GOOGLE_API_KEY environment variable"
            )

        self._model_name = model_name or os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
        self._dimensions = dimensions or int(
            os.getenv("EMBEDDING_DIMENSIONS", str(DEFAULT_EMBEDDING_DIMENSIONS))
        )
        self._client = None

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _get_client(self):
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def _embed(self, texts: List[str], task_type: str) -> List[List[float]]:
        from google.genai import types

        response = self._get_client().models.embed_content(
            model=self._model_name,
            contents=texts,
            config=types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=self._dimensions,
            ),
        )
        return [list(e.values) for e in response.embeddings]

    def embed_documents(self, texts: List[str]) -> Result[List[List[float]]]:
        try:
            if not texts:
                return Result.success([])
            vectors = self._embed(texts, "RETRIEVAL_DOCUMENT")
            if len(vectors) != len(texts):
                return Result.failure(
                    f"Embedding count mismatch: expected {len(texts)}, got {len(vectors)}"
                )
            return Result.success(vectors)
        except Exception as e:
            return Result.failure(f"Failed to embed documents: {str(e)}")

    def embed_query(self, text: str) -> Result[List[float]]:
        try:
            return Result.success(self._embed([text], "RETRIEVAL_QUERY")[0])
        except Exception as e:
            return Result.failure(f"Failed to embed query: {str(e)}")
