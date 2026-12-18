# FAQ

## Why do I get 401 errors from CLI commands?

Your profile is likely missing valid JWT tokens. Re-run login:

```bash
discovery auth login --email you@example.com
```

## Why does vector search return no results?

- Confirm sources were added to the notebook.
- Confirm vectors were ingested.
- Confirm vector provider configuration is valid.

## Should I use MongoDB, Chroma or Weaviate for vectors?

- Use MongoDB (default) so records and vectors live in one database with no extra service. It needs MongoDB Atlas or the `mongodb-atlas-local` image.
- Use Chroma for simple local development without MongoDB vector search.
- Use Weaviate when you need a dedicated vector service and richer scale options.

## How do I reset local development state?

- Stop local services.
- Recreate the MongoDB container data: `docker compose -f mongoDockerCompose/docker-compose.yaml down -v`, or run `uv run python -m src.infrastructure.database.init_db --reset`.
- Clear `chroma_data` only if you intentionally want to drop vector state (Chroma provider).
