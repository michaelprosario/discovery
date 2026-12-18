# Docker Setup for Discovery API

This document explains how to run Discovery (API + MongoDB) with Docker and Docker Compose.

## Prerequisites

- Docker installed and running
- Docker Compose installed
- `.env` file with required environment variables (`cp .env.example .env`)

## Quick Start

### 1. Build and Start Services

```bash
docker compose up -d
```

This will:
- Start MongoDB (MongoDB Atlas Local image, with vector search) on port 27017
- Build and start the FastAPI application on port 8000 once MongoDB is healthy

### 2. Check Service Status

```bash
docker compose ps
```

### 3. View Logs

```bash
# All services
docker compose logs -f

# API only
docker compose logs -f api

# MongoDB only
docker compose logs -f mongodb
```

### 4. Access the Application

- **API Documentation**: http://localhost:8000/docs
- **API Alternative Docs**: http://localhost:8000/redoc
- **Main UI**: http://localhost:8000/
- **Health Check**: http://localhost:8000/health

## MongoDB only (local development)

To run the API on your host (`uv run uvicorn ...`) and only containerize MongoDB:

```bash
docker compose -f mongoDockerCompose/docker-compose.yaml up -d
```

Then use `MONGODB_URI=mongodb://localhost:27017/?directConnection=true` in `.env`.

> The compose files use the `mongodb/mongodb-atlas-local` image because Atlas Vector Search (`$vectorSearch`) is required for RAG. A plain `mongo` image does not support vector search indexes. Authentication is disabled for local testing — do not expose port 27017 beyond localhost.

## Environment Variables

`docker-compose.yml` reads these from your `.env` file:

- `MONGODB_DATABASE` - Database name (default `discovery`); `MONGODB_URI` is set by compose to the internal `mongodb` service
- `MONGODB_IMAGE_TAG` / `MONGODB_PORT` - MongoDB image tag (default `8.0`) and published port (default `27017`)
- `EMBEDDING_MODEL` / `EMBEDDING_DIMENSIONS` - Embedding model and vector size for vector search
- `JWT_SECRET_KEY` - Secret for signing access tokens (set a stable value outside dev)
- `GEMINI_API_KEY` - Google Gemini API key (LLM and embeddings)
- `GOOGLE_CUSTOM_SEARCH_API_KEY` - Google Custom Search API key
- `GOOGLE_CUSTOM_SEARCH_ENGINE_ID` - Google Custom Search Engine ID

## Common Commands

### Stop Services

```bash
docker compose down
```

### Stop and Remove Volumes (Clean Slate)

```bash
docker compose down -v
```

### Rebuild API Service

```bash
docker compose build api
docker compose up -d api
```

### Create Indexes / Reset the Database

Indexes are created automatically on API startup. To run it explicitly:

```bash
docker compose exec api python -m src.infrastructure.database.init_db
```

There are no migrations; MongoDB is schemaless.

### Access the MongoDB Shell

```bash
docker compose exec mongodb mongosh discovery
```

### Shell Access to API Container

```bash
docker compose exec api bash
```

## Troubleshooting

### API Won't Start

1. Check if MongoDB is healthy:
   ```bash
   docker compose ps
   ```

2. View API logs:
   ```bash
   docker compose logs api
   ```

### Database Connection Issues

Inside the compose network the API must use the service name, not `localhost`:
```
MONGODB_URI=mongodb://mongodb:27017/?directConnection=true
```
(`docker-compose.yml` already sets this.) `directConnection=true` is required for the single-node Atlas Local container.

### Vector search returns no results right after ingestion

Atlas builds search indexes asynchronously. The first time a notebook collection is created the provider waits up to ~30 seconds for the index to become queryable; on slow machines, retry the query after a few seconds.

### Port Conflicts

If ports 27017 or 8000 are already in use, change them in `.env` (`MONGODB_PORT`) or in `docker-compose.yml`:

```yaml
ports:
  - "27018:27017"  # Use host port 27018 instead of 27017
```

### Rebuild from Scratch

```bash
docker compose down -v
docker compose build --no-cache
docker compose up -d
```

## Development vs Production

### Development Mode (with hot reload)

For development with code hot-reloading, you can mount the source code:

```yaml
volumes:
  - ./src:/app/src
  - ./storage:/app/storage
```

Then restart with:
```bash
docker compose restart api
```

### Production Mode

For production:

1. Remove CORS wildcard in `src/api/main.py`
2. Use proper secrets management instead of `.env`
3. Use MongoDB Atlas (or a secured replica set with vector search) and set `MONGODB_URI` accordingly; do not use the auth-less local container
4. Set a stable `JWT_SECRET_KEY`
5. Configure proper logging
6. Set up reverse proxy (nginx/traefik)
7. Enable HTTPS

## Network Architecture

```
┌─────────────────────┐
│   Host Machine      │
│   localhost:8000    │
└──────────┬──────────┘
           │
    ┌──────▼──────────────────────┐
    │  compose default network    │
    │                             │
    │  ┌─────────────────────┐   │
    │  │  discovery_api      │   │
    │  │  port: 8000         │   │
    │  └──────────┬──────────┘   │
    │             │               │
    │  ┌──────────▼──────────┐   │
    │  │  discovery_mongodb  │   │
    │  │  port: 27017        │   │
    │  └─────────────────────┘   │
    └─────────────────────────────┘
```

## Storage

- **MongoDB Data**: Persisted in Docker volumes `mongodb_data`, `mongodb_config`, `mongodb_mongot`
- **Notebooks**: Stored in `./storage` directory (mounted to container)

## Health Checks

- **MongoDB**: `mongosh` ping; the API waits for it (`depends_on: service_healthy`)
- **API**: Checks if the `/health` endpoint responds successfully
