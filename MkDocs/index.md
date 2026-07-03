# Discovery

Discovery is a local-first research system inspired by NotebookLM. It helps you create notebooks, ingest sources, index content into a vector store, and generate useful outputs such as summaries, blog posts, and Q&A responses.

## Project At A Glance

- API backend: FastAPI
- Core design: Clean Architecture
- Vector stores: Weaviate and ChromaDB
- CLI: Typer-based `discovery` command
- Storage: PostgreSQL for records, vector DB for semantic retrieval

## Primary Workflows

1. Create a notebook.
2. Add URL, file, or text sources.
3. Ingest notebook content into vectors.
4. Query via semantic search and QA.
5. Generate outputs (blog posts, mindmaps, and more).

## Where To Start

- New users: [Getting Started](getting-started/prerequisites.md)
- Terminal-first usage: [CLI Guide](cli/overview.md)
- Vector setup: [Chroma Guide](vector-stores/chroma.md)
- System design: [Architecture](architecture/clean-architecture.md)
- Endpoints: [API Reference](api/overview.md)
- Contribution process: [Contributing](contributing/contribution-guidelines.md)
