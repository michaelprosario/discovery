# Configuration

Copy the sample environment file in the repository root and edit it:

```bash
cp .env.example .env
```

## Required Core Settings

```bash
MONGODB_URI="mongodb://localhost:27017/?directConnection=true"
MONGODB_DATABASE="discovery"
GEMINI_API_KEY="your_gemini_api_key"
```

For MongoDB Atlas use the SRV connection string:

```bash
MONGODB_URI="mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"
```

## Optional Model Settings

```bash
GEMINI_MODEL="gemini-3.5-flash"
```

## Vector Provider Selection

### MongoDB Vector Search (default)

```bash
VECTOR_DB_PROVIDER=mongodb
EMBEDDING_MODEL="gemini-embedding-001"
EMBEDDING_DIMENSIONS=768
# Optional
MONGODB_VECTOR_COLLECTION="document_chunks"
MONGODB_VECTOR_INDEX_NAME="document_chunks_vector_index"
```

### Weaviate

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

For deeper guidance, see [MongoDB](../vector-stores/mongodb.md), [Chroma](../vector-stores/chroma.md) and [Provider Selection](../vector-stores/provider-selection.md).
