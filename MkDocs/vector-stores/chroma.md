# Chroma

This guide shows how to run Discovery with ChromaDB.

## Recommended Mode: Local Persistent

Set:

```bash
VECTOR_DB_PROVIDER=chroma
CHROMA_PERSIST_DIR=./chroma_data
```

This stores vectors in the repository-local data directory.

## Client-Server Mode

Set:

```bash
VECTOR_DB_PROVIDER=chroma
CHROMA_HOST=localhost
CHROMA_PORT=8000
```

Run Chroma server:

```bash
docker run -p 8000:8000 chromadb/chroma
```

## Verify End-To-End

1. Start Discovery API.
2. Create notebook and add source.
3. Run `discovery vectors ingest --notebook <id>`.
4. Run `discovery vectors similar --notebook <id> --query "..."`.

## Common Issues

- Empty search results: confirm ingestion completed.
- Permission errors: ensure `CHROMA_PERSIST_DIR` is writable.
- Server mode connection errors: verify host/port and container state.
