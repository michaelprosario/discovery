# Vector Stores Overview

Discovery supports three vector providers through a common interface (`IVectorDatabaseProvider`):

- **MongoDB Vector Search** (default)
- Weaviate
- ChromaDB

Provider selection is controlled with environment variables and resolved via provider factory logic.

See:

- [MongoDB](mongodb.md)
- [Chroma](chroma.md)
- [Weaviate](weaviate.md)
- [Provider Selection](provider-selection.md)
