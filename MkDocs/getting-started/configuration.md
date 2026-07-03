# Configuration

Create a `.env` file in the repository root.

## Required Core Settings

```bash
DATABASE_URL="postgresql://postgres:Foobar321@localhost:5432/postgres"
GEMINI_API_KEY="your_gemini_api_key"
```

## Optional Model Settings

```bash
GEMINI_MODEL="gemini-3.5-flash"
```

## Vector Provider Selection

### Weaviate (default)

```bash
VECTOR_DB_PROVIDER=weaviate
WEAVIATE_URL="http://localhost:8080"
WEAVIATE_KEY=""
```

### Chroma (local persistent)

```bash
VECTOR_DB_PROVIDER=chroma
CHROMA_PERSIST_DIR="./chroma_data"
```

### Chroma (client/server)

```bash
VECTOR_DB_PROVIDER=chroma
CHROMA_HOST="localhost"
CHROMA_PORT="8000"
```

For deeper guidance, see [Chroma](../vector-stores/chroma.md) and [Provider Selection](../vector-stores/provider-selection.md).
