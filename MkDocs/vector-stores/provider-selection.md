# Provider Selection

Discovery chooses the vector provider from `VECTOR_DB_PROVIDER`.

## Selection Rules

- `mongodb` (default) -> MongoDB Vector Search provider (shares the application database)
- `weaviate` -> Weaviate provider
- `chroma` -> Chroma provider

## MongoDB Mode Rules

- Uses `MONGODB_URI` / `MONGODB_DATABASE`, the same database as the application data.
- Requires MongoDB Atlas or the `mongodb-atlas-local` image (vector search indexes).
- Requires a Gemini API key for embeddings (`EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS`).

## Chroma Mode Rules

When using Chroma:

- If `CHROMA_HOST` is set, Discovery uses client-server mode.
- If `CHROMA_HOST` is not set, Discovery uses persistent local mode and `CHROMA_PERSIST_DIR`.

## Example

```bash
# MongoDB (default)
VECTOR_DB_PROVIDER=mongodb

# Weaviate
VECTOR_DB_PROVIDER=weaviate

# Chroma local persistent
VECTOR_DB_PROVIDER=chroma
CHROMA_PERSIST_DIR=./chroma_data
```
