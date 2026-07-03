# Weaviate

Weaviate is the default provider when `VECTOR_DB_PROVIDER` is not set.

## Configuration

```bash
VECTOR_DB_PROVIDER=weaviate
WEAVIATE_URL=http://localhost:8080
WEAVIATE_KEY=
```

## Local Startup

```bash
docker-compose -f weaviateDockerCompose/docker-compose.yaml up -d
```

## Verify

```bash
curl http://localhost:8080/v1/meta
```
