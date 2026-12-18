# Local Setup

## Install Python Dependencies

```bash
uv sync
```

To include docs tooling as well:

```bash
uv sync --extra docs
```

## Start MongoDB

The compose file runs the MongoDB Atlas Local image, which includes the vector search engine used for RAG:

```bash
docker compose -f mongoDockerCompose/docker-compose.yaml up -d
```

There are no migrations. Collections are created on first write and indexes are created automatically when the API starts (or run `uv run python -m src.infrastructure.database.init_db`).

## Choose A Vector Store

MongoDB Vector Search is the default and needs no extra service. Weaviate and Chroma remain available as alternatives.

### Option A: MongoDB (default)

Nothing else to start. See [MongoDB vector store](../vector-stores/mongodb.md).

### Option B: Weaviate

```bash
docker compose -f weaviateDockerCompose/docker-compose.yaml up -d
```

### Option C: Chroma (persistent local mode)

No additional container is required for local persistent mode if configured with `CHROMA_PERSIST_DIR`.

Next: [Configuration](configuration.md)
