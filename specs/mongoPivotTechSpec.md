# MongoDB Pivot – Technical Specification

Status: **Implemented** (backend pivot from PostgreSQL to MongoDB; MongoDB Vector Search is the default RAG store)

## 1. Goals

| # | Requirement | Outcome |
|---|-------------|---------|
| 1 | Pivot the backend server to MongoDB | All persistence (notebooks, sources, outputs, users, refresh tokens) uses MongoDB via `pymongo`. |
| 2 | Remove PostgreSQL implementation details | SQLAlchemy models, Alembic migrations, Postgres repositories/tests, `pgDockerCompose/`, and Postgres dependencies/system packages removed. |
| 3 | Add infra for running on MongoDB | New connection module, Mongo repositories, index bootstrap, updated Dockerfile and `docker-compose.yml`, `.env.example`. |
| 4 | Docker Compose for a local MongoDB | `mongoDockerCompose/docker-compose.yaml` (Atlas Local image, vector search capable). |
| 5 | RAG operations use MongoDB vector features | `MongoVectorDatabaseProvider` implements `IVectorDatabaseProvider` with Atlas `$vectorSearch`. |
| 6 | Update README and docs | `README.md`, `DOCKER.md`, `QUICK_START.md`, MkDocs sources (and rebuilt `docs/` site). |

### Non-goals / decisions

- **Weaviate and Chroma providers are kept** as optional, unchanged alternatives behind `VECTOR_DB_PROVIDER`. MongoDB is the new default. They can be deleted later without touching Core.
- **No data migration tool** from PostgreSQL is provided. The pivot assumes a fresh MongoDB database (re-import sources and re-ingest vectors).
- **Core is untouched** except for one new interface (`IEmbeddingProvider`). Services, commands, queries, and result objects are unchanged — this is the payoff of the Clean Architecture boundary.

## 2. Architecture impact

```
src/
├── core/                                   (no framework dependencies)
│   └── interfaces/providers/
│       └── i_embedding_provider.py         NEW  – text -> vector abstraction
├── infrastructure/
│   ├── database/
│   │   ├── mongo_connection.py             NEW  – shared MongoClient, index bootstrap
│   │   └── init_db.py                      REWRITTEN – creates indexes / --reset drops DB
│   ├── repositories/
│   │   ├── mongo_notebook_repository.py    NEW  (replaces postgres_notebook_repository)
│   │   ├── mongo_source_repository.py      NEW  (replaces postgres_source_repository)
│   │   ├── mongo_output_repository.py      NEW  (replaces postgres_output_repository)
│   │   ├── mongo_user_repository.py        NEW  (replaces postgres_user_repository)
│   │   └── mongo_refresh_token_repository.py NEW (replaces postgres_refresh_token_repository)
│   └── providers/
│       ├── mongo_vector_database_provider.py NEW – $vectorSearch implementation
│       ├── gemini_embedding_provider.py    NEW  – IEmbeddingProvider via Gemini
│       └── vector_database_factory.py      UPDATED – "mongodb" provider (default)
└── api/                                    UPDATED – DI wiring only (no business logic)
```

Dependency rule is preserved: Core defines `IEmbeddingProvider`, `IVectorDatabaseProvider`, and the repository interfaces; Infrastructure implements them; the API layer only wires implementations.

## 3. Operational data model

MongoDB is schemaless, so the "schema" below is a convention enforced by the repositories and indexes. Entity UUIDs are stored as **strings** in `_id` (and in foreign-key-like fields) to keep documents readable and avoid driver UUID-representation pitfalls. Datetimes are stored as BSON dates (naive UTC, matching the existing entities).

| Collection | Document shape | Indexes |
|------------|----------------|---------|
| `notebooks` | `_id`, `name`, `name_lower`, `description`, `tags[]`, `created_by`, `created_at`, `updated_at`, `source_count`, `output_count` | `created_by`, `tags`, `name_lower` |
| `sources` | `_id`, `notebook_id`, `name`, `source_type`, `file_type`, `url`, `file_path`, `file_size`, `content_hash`, `extracted_text`, `metadata{}`, `created_by`, `created_at`, `updated_at`, `deleted_at` | `(notebook_id, deleted_at)`, `(notebook_id, content_hash)`, `created_by` |
| `outputs` | `_id`, `notebook_id`, `title`, `content`, `output_type`, `status`, `prompt`, `template_name`, `metadata{}`, `source_references[]`, `word_count`, `created_by`, `created_at`, `updated_at`, `completed_at` | `notebook_id`, `created_by` |
| `users` | `_id`, `email` (normalized), `password_hash`, `display_name`, `roles[]`, `is_active`, `created_at`, `updated_at` | **unique** `email` |
| `refresh_tokens` | `_id`, `user_id`, `token_hash`, `expires_at`, `created_at`, `revoked_at`, `replaced_by` | **unique** `token_hash`, `user_id` |
| `document_chunks` | vector chunks (see §5) | scalar + vector search index |
| `vector_namespaces` | registry of logical vector collections (`_id` = collection name) | – |

### Behavior mapping from PostgreSQL

| PostgreSQL behavior | MongoDB equivalent |
|---------------------|--------------------|
| `ILIKE` name uniqueness check | `name_lower` field (`name.strip().lower()`) exact match, excluding `exclude_id` |
| `ARRAY` tag `ANY` filter | `tags: {$in: [...]}` |
| `ON DELETE CASCADE` (notebook → sources/outputs) | `MongoNotebookRepository.delete` explicitly deletes child documents |
| Unique email constraint / `IntegrityError` | unique index + `DuplicateKeyError` → `Result.failure("... already exists")` |
| Soft delete (`deleted_at IS NULL`) | `deleted_at: None` filter (matches null and missing) |
| Output text search (`ILIKE %term%`) | case-insensitive `$regex` on `title`/`content` with `re.escape` |
| `created_at`/`created_by` immutable on update | excluded from `$set`; set via `$setOnInsert` on upsert |
| Alembic migrations | none – `create_indexes()` runs at startup (idempotent) |
| Session-per-request + commit/rollback | one process-wide thread-safe `MongoClient` (own connection pool); single-document writes are atomic |

Repositories still return `Result[T]` and catch `PyMongoError`, so services and API error handling are unchanged.

## 4. Connection management

`src/infrastructure/database/mongo_connection.py`

- `get_client()` – lazily creates one `MongoClient` (thread-safe, pooled) from `MONGODB_URI`.
- `get_database()` – returns `client[MONGODB_DATABASE]`; used by routers, scripts, and the vector provider factory.
- `create_indexes()` / `init_db()` – idempotent index creation; called from the FastAPI `startup` event (failures are logged, not fatal, as before).
- `close_client()` – called on FastAPI `shutdown`.
- `drop_database()` – used by `init_db.py --reset`.

| Variable | Default | Description |
|----------|---------|-------------|
| `MONGODB_URI` | `mongodb://localhost:27017/?directConnection=true` | Connection string (Atlas SRV strings supported) |
| `MONGODB_DATABASE` | `discovery` | Database name |
| `MONGODB_TIMEOUT_MS` | `5000` | Server selection timeout |

`directConnection=true` is needed for the single-node Atlas Local container.

## 5. RAG on MongoDB Vector Search

### 5.1 Why a new embedding abstraction

Weaviate/Chroma embedded text server-side (`near_text`). MongoDB stores and searches vectors but does not generate them, so the provider needs an embedder:

```python
class IEmbeddingProvider(ABC):           # core/interfaces/providers
    dimensions: int
    def embed_documents(self, texts) -> Result[List[List[float]]]
    def embed_query(self, text)      -> Result[List[float]]
```

`GeminiEmbeddingProvider` (`gemini-embedding-001`, default 768 dims) implements it with `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` task types. `IVectorDatabaseProvider` and every core service (`VectorIngestionService`, `QaRagService`, `ContentSimilarityService`, `MindMapService`) are **unchanged**.

### 5.2 Storage layout

Atlas Vector Search needs one search index per physical collection, and the application uses one logical collection per notebook. To avoid one index per notebook, all chunks share **one physical collection and one index**; the logical collection name is stored in a `namespace` field and applied as a pre-filter.

```jsonc
// document_chunks
{
  "_id": "<chunk uuid>",
  "namespace": "MY-NOTEBOOK",            // logical collection_name
  "text": "chunk text ...",
  "embedding": [0.012, -0.044, ...],     // EMBEDDING_DIMENSIONS floats
  "metadata": { "notebook_id": "...", "source_id": "...", "chunk_index": 3 },
  "created_at": ISODate(...)
}
```

Vector search index (`document_chunks_vector_index`, type `vectorSearch`):

```jsonc
{
  "fields": [
    { "type": "vector", "path": "embedding", "numDimensions": 768, "similarity": "cosine" },
    { "type": "filter", "path": "namespace" },
    { "type": "filter", "path": "metadata.notebook_id" },
    { "type": "filter", "path": "metadata.source_id" }
  ]
}
```

`$vectorSearch` can only pre-filter on fields declared as `filter` in the index, so queries accept only `notebook_id` and `source_id` filters (other keys return `Result.failure`). Adding a filter field requires rebuilding the index.

### 5.3 `MongoVectorDatabaseProvider` operations

| Interface method | MongoDB implementation |
|------------------|------------------------|
| `create_collection_if_not_exists` | create scalar indexes, create the vector search index if missing (waits up to ~30 s for it to become queryable), register the namespace in `vector_namespaces` |
| `upsert_documents` | embed texts in batches of 100, `bulk_write` of `ReplaceOne(upsert=True)` keyed by chunk id |
| `query_similarity` | embed query → `$vectorSearch` (`numCandidates = max(limit × 20, 100)`, capped at 10 000) with `namespace` + metadata pre-filter → `$project` text, metadata, `{$meta: "vectorSearchScore"}` |
| `delete_documents` | `delete_many` on namespace + metadata filters (empty filters rejected) |
| `collection_exists` | lookup in `vector_namespaces` |
| `get_document_count` | `count_documents` on namespace + metadata filters |
| `close` | no-op (shared client) |

Result shape matches the other providers (`id`, `text`, `metadata`, `distance`, `certainty`). With cosine similarity, `vectorSearchScore = (1 + cos) / 2`, which equals Weaviate's `certainty`; `distance = 2 − 2 × score`.

### 5.4 Provider selection

`VECTOR_DB_PROVIDER` (`mongodb` default, `weaviate`, `chroma`) is read by `vector_database_factory.create_vector_database_provider()`.

| Variable | Default | Description |
|----------|---------|-------------|
| `VECTOR_DB_PROVIDER` | `mongodb` | Vector store implementation |
| `MONGODB_VECTOR_COLLECTION` | `document_chunks` | Chunk collection |
| `MONGODB_VECTOR_INDEX_NAME` | `document_chunks_vector_index` | Vector index name |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | Embedding model |
| `EMBEDDING_DIMENSIONS` | `768` | Vector size; must match the index |

Changing `EMBEDDING_DIMENSIONS` or `EMBEDDING_MODEL` invalidates stored vectors: drop `document_chunks` + the index and re-ingest.

### 5.5 Requirements on the MongoDB deployment

`$vectorSearch` runs on **MongoDB Atlas** or the **`mongodb/mongodb-atlas-local`** image (mongod + mongot). A plain `mongo` / `mongod` Community image supports all the operational collections but **not** vector indexes, so `create_collection_if_not_exists` fails with a descriptive error there.

## 6. Local infrastructure

### 6.1 `mongoDockerCompose/docker-compose.yaml` (MongoDB only)

```bash
docker compose -f mongoDockerCompose/docker-compose.yaml up -d
```

Runs `mongodb/mongodb-atlas-local` (port `27017`, named volumes, healthcheck, no auth – local testing only). Image tag via `MONGODB_IMAGE_TAG` (default `8.0`), port via `MONGODB_PORT`.

### 6.2 Root `docker-compose.yml` (full stack)

`mongodb` (same image/healthcheck) + `api` (`depends_on: mongodb: service_healthy`) with `MONGODB_URI=mongodb://mongodb:27017/?directConnection=true`. The old external `postgres` network and `DATABASE_URL` are gone.

### 6.3 Dockerfile

Removed `postgresql-client`, `libpq-dev`, and `COPY alembic.ini`. `gcc` stays for native wheels.

### 6.4 Dependencies (`pyproject.toml`, `uv.lock`)

- Removed: `sqlalchemy`, `asyncpg`, `psycopg2-binary`, `alembic`
- Added: `pymongo>=4.10`; dev: `mongomock>=4.2`

## 7. API layer changes

Only dependency wiring changed. Per-request SQLAlchemy sessions (`next(get_db())` / `db.close()`) were replaced by `get_database()` (shared client), so the DI functions return repositories directly. `/api/notebooks/qa/health` now checks vector DB connectivity via the provider-agnostic `collection_exists` call instead of a Weaviate-specific client call. The demo scripts in `src/apps/` use the Mongo repositories and the vector DB factory.

## 8. Testing

| Layer | Approach |
|-------|----------|
| Repositories | `tests/unit/test_mongo_repositories.py` against `mongomock` (CRUD, soft delete, cascade, uniqueness, sorting/pagination, search escaping, token revocation) |
| Vector provider | `tests/unit/test_mongo_vector_database_provider.py`: pipeline/filter construction asserted on a mocked collection; upsert/delete/count/namespace logic on `mongomock` with a fake embedder |
| Core services | Unchanged tests (use mocks/in-memory repositories) |
| API integration | Unchanged (in-memory repository overrides) |
| End-to-end | Manual/smoke against `mongoDockerCompose` – verified: auth (register, login, refresh rotation/replay), notebook + source CRUD, collection creation (vector index build), ingest, similarity search, vector delete |

`mongomock` cannot execute `$vectorSearch`; real vector behavior is validated against the Atlas Local container.

Run: `uv run pytest tests/ -v`

## 9. Rollout / migration notes

1. `uv sync`
2. `docker compose -f mongoDockerCompose/docker-compose.yaml up -d`
3. `cp .env.example .env` and set `GOOGLE_API_KEY` (and `JWT_SECRET_KEY` for non-dev use)
4. `uv run uvicorn src.api.main:app --reload` (indexes are created on startup; `uv run python -m src.infrastructure.database.init_db` does it explicitly)
5. Existing PostgreSQL data is **not** migrated. Existing Weaviate/Chroma vectors are not reused — re-ingest notebooks (`POST /api/notebooks/{id}/ingest`).

## 10. Risks and follow-ups

| Risk | Mitigation / follow-up |
|------|------------------------|
| Atlas search index builds asynchronously; first query may return nothing | Provider waits for `queryable` after creating the index (30 s timeout) |
| Changing embedding dimensions/model | Documented; requires index rebuild + re-ingest |
| Filter fields limited to indexed keys | Explicit validation error; extend `FILTERABLE_METADATA_KEYS` and rebuild the index to add more |
| No transactions across collections (notebook delete cascade is multi-step) | Acceptable for current use; could use a multi-document transaction on a replica set (Atlas Local is one) if stricter atomicity is needed |
| Notebook `source_count`/`output_count` consistency | Maintained by services as before; unchanged |
| Optional: remove Weaviate/Chroma providers and their dependencies | Pure deletion in Infrastructure + factory + docs |
