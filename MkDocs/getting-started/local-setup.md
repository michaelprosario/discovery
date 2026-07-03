# Local Setup

## Install Python Dependencies

```bash
uv sync
```

To include docs tooling as well:

```bash
uv sync --extra docs
```

## Start PostgreSQL

```bash
docker-compose -f pgDockerCompose/docker-compose.yaml up -d
```

## Choose A Vector Store

You can use either Weaviate or Chroma.

### Option A: Weaviate

```bash
docker-compose -f weaviateDockerCompose/docker-compose.yaml up -d
```

### Option B: Chroma (persistent local mode)

No additional container is required for local persistent mode if configured with `CHROMA_PERSIST_DIR`.

## Run Migrations

```bash
uv run alembic upgrade head
```

Next: [Configuration](configuration.md)
