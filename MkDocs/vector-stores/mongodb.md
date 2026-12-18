# MongoDB Vector Store

MongoDB is Discovery's system of record **and** its default vector store, using Atlas Vector Search (`$vectorSearch`).

## Requirements

- MongoDB Atlas, or the `mongodb/mongodb-atlas-local` Docker image (see `mongoDockerCompose/docker-compose.yaml`).
- A plain `mongo`/`mongod` Community image does **not** support vector search indexes.
- `GEMINI_API_KEY` — MongoDB stores vectors but does not create them, so Gemini embeds chunks and queries.

## Start Locally

```bash
docker compose -f mongoDockerCompose/docker-compose.yaml up -d
```

```bash
VECTOR_DB_PROVIDER=mongodb
MONGODB_URI="mongodb://localhost:27017/?directConnection=true"
```

## How It Works

- All chunks are stored in one collection (`document_chunks`) with one vector search index (`document_chunks_vector_index`, cosine similarity).
- The logical collection name used per notebook is stored in a `namespace` field and applied as a pre-filter, so no index is needed per notebook.
- Each chunk document: `namespace`, `text`, `embedding`, `metadata` (`notebook_id`, `source_id`, `chunk_index`).
- Similarity queries embed the question, then run `$vectorSearch` with `namespace` and `notebook_id` filters. Only `notebook_id` and `source_id` can be used as filters.
- Scores follow the same scale as the other providers: `certainty = (1 + cosine) / 2`.

## Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGODB_URI` | `mongodb://localhost:27017/?directConnection=true` | Connection string |
| `MONGODB_DATABASE` | `discovery` | Database name |
| `MONGODB_VECTOR_COLLECTION` | `document_chunks` | Chunk collection |
| `MONGODB_VECTOR_INDEX_NAME` | `document_chunks_vector_index` | Vector index name |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | Embedding model |
| `EMBEDDING_DIMENSIONS` | `768` | Vector size; must match the index |

!!! warning
    Changing `EMBEDDING_MODEL` or `EMBEDDING_DIMENSIONS` invalidates stored vectors. Drop the `document_chunks` collection and its vector index, then re-ingest your notebooks.

!!! note
    Atlas builds search indexes asynchronously. Discovery waits up to ~30 seconds when it first creates the index; if a query returns nothing immediately after the first ingestion, retry after a few seconds.

See the full design in [mongoPivotTechSpec.md](https://github.com/michaelprosario/discovery/blob/main/mongoPivotTechSpec.md).
