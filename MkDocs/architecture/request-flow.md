# Request Flow

Typical request flow:

1. HTTP request enters FastAPI router.
2. Router validates auth and payload.
3. Core service executes use-case logic.
4. Repositories/providers persist or retrieve data.
5. Router returns typed API response.

For vector-powered flows:

1. Source content is chunked.
2. Chunks are upserted into configured vector store.
3. Similarity query fetches relevant chunks.
4. QA/output generation uses retrieved context.
