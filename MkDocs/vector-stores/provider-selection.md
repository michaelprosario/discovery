# Provider Selection

Discovery chooses the vector provider from `VECTOR_DB_PROVIDER`.

## Selection Rules

- `weaviate` (default) -> Weaviate provider
- `chroma` -> Chroma provider

## Chroma Mode Rules

When using Chroma:

- If `CHROMA_HOST` is set, Discovery uses client-server mode.
- If `CHROMA_HOST` is not set, Discovery uses persistent local mode and `CHROMA_PERSIST_DIR`.

## Example

```bash
# Weaviate
VECTOR_DB_PROVIDER=weaviate

# Chroma local persistent
VECTOR_DB_PROVIDER=chroma
CHROMA_PERSIST_DIR=./chroma_data
```
