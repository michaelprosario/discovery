# Discovery

A local NotebookLM-like research application that helps you organize, analyze, and generate insights from your research materials. Built with Clean Architecture principles for maintainability and testability.

## Purpose & Vision

Discovery empowers researchers, students, and knowledge workers to build comprehensive research notebooks by collecting sources from various formats (PDFs, documents, web articles) and generating intelligent summaries and insights. Think of it as your personal research assistant that:

- **Organizes** your research materials into focused notebooks
- **Ingests** content from files (PDF, DOCX, TXT, MD) and web URLs  
- **Analyzes** your sources using vector-based semantic search
- **Generates** summaries, blog posts, and research outputs using AI
- **Maintains** full data privacy with local-first storage

### Future Roadmap

- **Pluggable Infrastructure**: Support for offline LLMs and embedding models for complete data sovereignty
- **Output Modules**: Generate specialized research artifacts like comparative analyses, executive briefings, and research reports
- **Enhanced Collaboration**: Export and share research notebooks while maintaining privacy controls

## Overview

This FastAPI-based application follows Clean Architecture principles, ensuring clear separation between business logic, infrastructure concerns, and API layers. All your data stays local while leveraging the power of modern AI for content analysis and generation.

### Notebook and sources

![Discovery notebooks](discovery-notebooks.png)

### Ask questions of your sources

![Discovery QA](discover-question-answer.png)

### Major Features

**🎯 Intelligent Research Management**
- **Multi-Source Ingestion**: Import content from PDFs, DOCX, TXT, Markdown files, and web URLs
- **Vector-Powered Search**: Semantic similarity search across all your research materials using MongoDB Vector Search
- **AI-Driven Insights**: Generate summaries, blog posts, and research outputs using Google Gemini
- **Question Answering**: Ask natural language questions and get AI-powered answers from your sources using RAG (Retrieval-Augmented Generation)

Web article imports accept absolute HTTP(S) publisher URLs only. Discovery validates
redirect destinations and blocks private, local, and unsupported targets before
fetching, and reports safe failure categories for inaccessible or low-quality pages.

**🛠️ Developer-First Design**
- **Clean Architecture**: Framework-independent core business logic, fully testable
- **RESTful API**: Comprehensive FastAPI backend with interactive documentation
- **CLI Tool**: Full-featured command-line interface for all operations


**🔒 Privacy & Control**
- **No Cloud Lock-in**: Works entirely offline (except for optional Gemini API calls)
- **Configurable AI**: Support for custom LLM and embedding model configurations

### Core Concepts

- **Notebooks**: A collection of related sources for a specific project or topic.
- **Sources**: Research materials imported into a notebook, such as files (PDF, DOCX, TXT, MD) and URLs.
- **Outputs**: Generated content, such as summaries or blog posts, created from the sources in a notebook.
- **Vector Search**: Semantic similarity search powered by vector database for finding relevant content chunks within notebooks.

## Getting Started for Developers

### Prerequisites

- **Python 3.12+** - Modern Python runtime
- **Docker** - For running MongoDB (Atlas Local, includes vector search)
- **uv** - Fast Python package manager (recommended)

### Quick Setup

1. **Clone and navigate to the repository:**
   ```bash
   git clone <repository-url>
   cd discovery
   ```

2. **Install uv (if not already installed):**
   ```bash
   # Unix/macOS/Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   
   # Or using pip
   pip install uv
   ```

3. **Set up the Python environment:**
   ```bash
   # Creates virtual environment and installs all dependencies
   uv sync
   
   # Activate the environment  
   source .venv/bin/activate  # Unix/macOS
   # or
   .venv\Scripts\activate     # Windows
   ```

### Environment Variables

Copy the sample environment file and fill in your keys:

```bash
cp .env.example .env
```

The key settings:

```bash
# MongoDB (system of record and default vector store)
MONGODB_URI="mongodb://localhost:27017/?directConnection=true"
MONGODB_DATABASE="discovery"

# AI Services
GEMINI_API_KEY="your_gemini_api_key_here"        # For Google Gemini LLM and embeddings
GEMINI_MODEL="gemini-3-flash-preview"              # Gemini model to use (optional, defaults to gemini-2.0-flash-001)

# Google Search Services
GOOGLE_CUSTOM_SEARCH_API_KEY="your_google_search_api_key"     # For web search features
GOOGLE_CUSTOM_SEARCH_ENGINE_ID="your_search_engine_id"        # Custom search engine ID

# Vector Database (optional - defaults to mongodb)
VECTOR_DB_PROVIDER="mongodb"                     # mongodb | weaviate | chroma
EMBEDDING_MODEL="gemini-embedding-001"           # Embedding model used for MongoDB vector search
EMBEDDING_DIMENSIONS="768"                       # Must match the vector index
```

**Environment Variable Details:**

| Variable | Purpose | Required | Default |
|----------|---------|----------|---------|
| `MONGODB_URI` | MongoDB connection string (Atlas `mongodb+srv://` supported) | Yes | `mongodb://localhost:27017/?directConnection=true` |
| `MONGODB_DATABASE` | Database name | No | `discovery` |
| `GEMINI_API_KEY` | Google Gemini API access for AI features and embeddings | Yes | None |
| `GEMINI_MODEL` | Gemini model name (e.g., gemini-3-pro-preview) | No | `gemini-2.0-flash-001` |
| `GOOGLE_CUSTOM_SEARCH_API_KEY` | Google Custom Search API for web search features | Yes | None |
| `GOOGLE_CUSTOM_SEARCH_ENGINE_ID` | Custom search engine identifier for Google search | Yes | None |
| `VECTOR_DB_PROVIDER` | Vector store: `mongodb`, `weaviate`, or `chroma` | No | `mongodb` |
| `EMBEDDING_MODEL` | Gemini embedding model (MongoDB provider) | No | `gemini-embedding-001` |
| `EMBEDDING_DIMENSIONS` | Embedding vector size (MongoDB provider) | No | `768` |
| `MONGODB_VECTOR_COLLECTION` | Collection holding vector chunks | No | `document_chunks` |
| `MONGODB_VECTOR_INDEX_NAME` | Vector search index name | No | `document_chunks_vector_index` |
| `WEAVIATE_URL` / `WEAVIATE_KEY` | Only when `VECTOR_DB_PROVIDER=weaviate` | No | `http://localhost:8080` / None |

### Starting Your Discovery Instance


#### 1. Start MongoDB

Start a local MongoDB instance with Docker. The compose file uses the **MongoDB Atlas Local** image, which supports the vector search indexes used for RAG (a plain `mongo` image does not):

```bash
# Start MongoDB (port 27017)
docker compose -f mongoDockerCompose/docker-compose.yaml up -d

# Stop it (add -v to also delete the data volumes)
docker compose -f mongoDockerCompose/docker-compose.yaml down
```

There are no migrations to run: collections are created on first write and indexes are created automatically when the API starts. To create them explicitly (or reset the database), see [Database Setup](#database-setup).

#### 2. Vector Search Setup

Nothing extra is needed with the default `mongodb` vector provider. The first time a notebook's collection is created or ingested, Discovery creates a single vector search index (`document_chunks_vector_index`) in MongoDB. Gemini generates the embeddings, so `GEMINI_API_KEY` must be set.

Using Weaviate or Chroma instead is still supported — set `VECTOR_DB_PROVIDER=weaviate` (start it with `docker compose -f weaviateDockerCompose/docker-compose.yaml up -d`) or `VECTOR_DB_PROVIDER=chroma`. See the [vector store docs](MkDocs/vector-stores/overview.md).

#### 3. Launch the Application

```bash
# Start the FastAPI server
./scripts/dev.sh

# Or manually:
uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

#### 4. Verify Installation

- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Create your first notebook**: Use the interactive docs or API endpoints

#### 5. Run the Test Suite

Verify everything works correctly:

```bash
# Run all tests
./scripts/test.sh

# Or using uv directly
uv run pytest tests/ -v
```

### Database Setup

Discovery stores all data in MongoDB. MongoDB is schemaless, so there are **no migrations**: collections are created on first write, and the required indexes (unique user emails, notebook/source lookups, etc.) are created idempotently when the API starts.

To create the indexes explicitly, or to wipe the database during development:

```bash
# Create indexes (safe to run repeatedly)
uv run python -m src.infrastructure.database.init_db

# Drop the whole database and recreate indexes (asks for confirmation)
uv run python -m src.infrastructure.database.init_db --reset
```

Connection settings come from `MONGODB_URI` and `MONGODB_DATABASE` in `.env`. The data model, indexes, and vector search design are documented in [mongoPivotTechSpec.md](mongoPivotTechSpec.md).

> **Upgrading from the PostgreSQL version?** Data is not migrated automatically. Start with a fresh MongoDB database and re-import sources and re-ingest vectors.

## Architecture & Clean Code Principles

Discovery follows **Clean Architecture** principles as advocated by Robert C. Martin and Steve Smith (Ardalis), ensuring maintainable, testable, and framework-independent code.

### Core Principles

- **Dependency Inversion**: Dependencies point inward toward the Core business logic
- **Framework Independence**: Core business logic has zero dependencies on external frameworks
- **Interface-Driven Design**: Inner layers define interfaces; outer layers implement them
- **Separation of Concerns**: Clear boundaries between business logic, infrastructure, and presentation

### Architecture Layers

```
┌─────────────────┐
│   API Layer     │  ← FastAPI, Routes, DTOs
│   (src/api/)    │
└────────┬────────┘
         │ depends on
┌────────▼────────┐
│   Core Layer    │  ← Entities, Services, Interfaces  
│   (src/core/)   │     (Framework Independent)
└────────┬────────┘
         │ implements
┌────────▼────────┐
│Infrastructure   │  ← Repositories, Providers, Database
│(src/infrastructure/)│
└─────────────────┘
```

### Clean Architecture Rules Applied

| Rule | Implementation |
|------|----------------|
| **Core Independence** | `src/core/` has minimal dependencies - only domain logic |
| **Interface Definition** | Core defines `INotebookRepository`, Infrastructure implements `MongoNotebookRepository` |
| **Dependency Direction** | API → Core ← Infrastructure (never Core → Infrastructure) |
| **Command/Query Pattern** | Services use structured command/query objects as inputs |
| **Result Pattern** | All services return `Result<T>` objects for consistent error handling |
| **Unit Testing** | Core services are easily testable without external dependencies |

### Project Structure

The project is organized into three main layers:

**Core Layer** (`src/core/`):
- `entities/`: Domain entities (Notebook, Source, etc.)
- `services/`: Business logic services
- `interfaces/`: Abstract interfaces for repositories and providers
- `commands/` & `queries/`: Structured input objects
- `results/`: Standardized result types

**Infrastructure Layer** (`src/infrastructure/`):
- `repositories/`: MongoDB repository implementations
- `providers/`: External service implementations (LLM, embeddings, vector DB)
- `database/`: MongoDB connection management and index bootstrap

**API Layer** (`src/api/`):
- `main.py`: FastAPI application setup
- `*_router.py`: Route definitions
- `dtos.py`: Data transfer objects for API serialization

## API Features & Endpoints

### Core Functionality

**Notebook Management:**
- `POST /api/notebooks` - Create new research notebook
- `GET /api/notebooks` - List all notebooks with metadata
- `GET /api/notebooks/{id}` - Get specific notebook details
- `PUT /api/notebooks/{id}` - Update notebook properties
- `DELETE /api/notebooks/{id}` - Delete notebook and all sources

**Source Management:**
- `POST /api/notebooks/{id}/sources/file` - Upload file source (PDF, DOCX, TXT, MD)
- `POST /api/notebooks/{id}/sources/url` - Add web URL as source
- `GET /api/notebooks/{id}/sources` - List all sources in notebook
- `DELETE /api/sources/{id}` - Remove source from notebook

**Content Generation:**
- `POST /api/notebooks/{id}/generate-summary` - Generate AI summary from selected sources
- `POST /api/notebooks/{id}/generate-output` - Create structured outputs (blog posts, briefs)

### Vector Search API

Enable semantic search across your research materials:

- `POST /api/notebooks/{id}/ingest` - Ingest content into vector database
- `GET /api/notebooks/{id}/similar` - Semantic similarity search
- `GET /api/notebooks/{id}/vectors/count` - Get vector count for notebook
- `DELETE /api/notebooks/{id}/vectors` - Clear all vectors for notebook


### Demo & Testing

Try the vector search capabilities:

```bash
# Run the Wikipedia demo (creates notebook with sample content)
python src/apps/ingest_notebook_into_vectordb.py

# This demonstrates:
# 1. Creating a notebook
# 2. Adding Wikipedia articles as sources  
# 3. Ingesting content for semantic search
# 4. Performing similarity queries
```

## Command-Line Interface (CLI)

Discovery includes a powerful CLI built with Typer for managing your research notebooks from the terminal. Perfect for automation, scripting, and quick workflows.

### CLI Installation & Setup

The CLI is automatically installed when you set up the project:

```bash
# After running 'uv sync', the CLI is available as:
python -m src.cli

# Or install globally with pipx for convenience:
pipx install .

# Then use directly:
discovery --help
```

### Initial Configuration

**1. Start the API server first:**
```bash
./scripts/dev.sh
# Server runs at http://localhost:8000
```

**2. Configure the CLI to connect to your API:**
```bash
# Initialize a configuration profile
python -m src.cli config init --url http://localhost:8000

# Test the connection
python -m src.cli config test

# View current configuration
python -m src.cli config show
```

Configuration is stored in `~/.discovery/config.toml`. You can manage multiple profiles for different environments.

### Essential CLI Commands

**Notebook Management:**
```bash
# List all notebooks
python -m src.cli notebooks list

# Create a new notebook
python -m src.cli notebooks create --name "AI Research" --tags "machine-learning,llm"

# Show notebook details
python -m src.cli notebooks show <notebook-id>

# Update notebook
python -m src.cli notebooks update <notebook-id> --name "Updated Name"

# Delete notebook
python -m src.cli notebooks delete <notebook-id>
```

**Source Management:**
```bash
# Add a web URL source
python -m src.cli sources add url \
  --notebook <notebook-id> \
  --url "https://en.wikipedia.org/wiki/Artificial_intelligence"

# Add a file source
python -m src.cli sources add file \
  --notebook <notebook-id> \
  --path /path/to/research-paper.pdf

# Add text content directly
python -m src.cli sources add text \
  --notebook <notebook-id> \
  --content "Your research notes here"

# List sources in a notebook
python -m src.cli sources list --notebook <notebook-id>

# Remove a source
python -m src.cli sources remove <source-id>
```

**Vector Database Operations:**
```bash
# Ingest notebook sources into vector database for semantic search
python -m src.cli vectors ingest --notebook <notebook-id>

# Perform similarity search
python -m src.cli vectors search \
  --notebook <notebook-id> \
  --query "machine learning applications" \
  --limit 5

# Check vector count
python -m src.cli vectors count --notebook <notebook-id>

# Clear vectors for a notebook
python -m src.cli vectors delete --notebook <notebook-id>
```

**Question Answering (RAG):**
```bash
# Ask a question and get AI-powered answers from your sources
python -m src.cli qa ask \
  --notebook <notebook-id> \
  --question "What are the main applications of deep learning?"

# Output in JSON format for scripting
python -m src.cli qa ask \
  --notebook <notebook-id> \
  --question "Summarize the key findings" \
  --format json
```

**Output Generation:**
```bash
# Generate a blog post from sources
python -m src.cli outputs create \
  --notebook <notebook-id> \
  --type "blog_post" \
  --prompt "Write a blog post about AI trends"

# List generated outputs
python -m src.cli outputs list --notebook <notebook-id>

# View output content
python -m src.cli outputs show <output-id>
```

### CLI Output Formats

All list and show commands support multiple output formats:

```bash
# Human-readable table (default)
python -m src.cli notebooks list --format table

# JSON for scripting
python -m src.cli notebooks list --format json

# YAML for configuration
python -m src.cli notebooks list --format yaml

# Plain text
python -m src.cli notebooks list --format text
```

### Scripting Examples

**Complete research workflow:**
```bash
#!/bin/bash
# Create notebook and add sources

NOTEBOOK_ID=$(python -m src.cli notebooks create \
  --name "AI Ethics Research" \
  --format json | jq -r '.id')

# Add multiple sources
for url in \
  "https://en.wikipedia.org/wiki/Ethics_of_artificial_intelligence" \
  "https://en.wikipedia.org/wiki/AI_safety"; do
  python -m src.cli sources add url --notebook $NOTEBOOK_ID --url "$url"
done

# Ingest into vector database
python -m src.cli vectors ingest --notebook $NOTEBOOK_ID

# Ask questions
python -m src.cli qa ask \
  --notebook $NOTEBOOK_ID \
  --question "What are the main ethical concerns with AI?" \
  --format json
```

**Extract notebook information:**
```bash
# Get all notebook IDs
python -m src.cli notebooks list --format json | jq -r '.notebooks[].id'

# Count sources per notebook
python -m src.cli notebooks list --format json | \
  jq '.notebooks[] | "\(.name): \(.source_count) sources"'
```

### CLI Aliases

The CLI provides convenient short aliases:

- `notebooks` → `nb`
- `sources` → `src`
- `vectors` → `vec`
- `outputs` → `out`

```bash
python -m src.cli nb list        # Same as 'notebooks list'
python -m src.cli src add url    # Same as 'sources add url'
python -m src.cli vec ingest     # Same as 'vectors ingest'
```

### Advanced CLI Features

**Profile Management:**
```bash
# Create profiles for different environments
python -m src.cli config init --profile production --url https://api.production.com
python -m src.cli config init --profile staging --url https://api.staging.com

# Use specific profile
python -m src.cli notebooks list --profile production

# Switch default profile
python -m src.cli config use --profile staging
```

**Environment Variables:**
```bash
# Export configuration as environment variables
python -m src.cli config env

# Use in scripts:
eval $(python -m src.cli config env)
echo $DISCOVERY_API_URL
```

**Notebook State Tracking:**
```bash
# CLI remembers your most recent notebook
python -m src.cli notebooks recent --set <notebook-id>

# Then commands work without specifying notebook ID
python -m src.cli sources list  # Uses recent notebook
python -m src.cli vectors ingest  # Uses recent notebook
```

For complete CLI documentation, see `src/cli/README.md`.

## Development & Testing

### Running Tests

The project includes comprehensive test coverage:

```bash
# Run all tests (~42 tests should pass)
./scripts/test.sh

# Or using uv directly  
uv run pytest tests/ -v

# Run specific test suites
uv run pytest tests/unit/ -v      # Unit tests (38 tests)
uv run pytest tests/integration/ -v  # Integration tests (4 tests)
```

### Development Workflow

```bash
# Start development environment
./scripts/dev.sh

# Or activate environment manually
source .venv/bin/activate
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### Contributing

1. Follow Clean Architecture principles
2. Write unit tests for all core business logic
3. Use command/query objects for service inputs
4. Return Result objects from services
5. Keep core layer framework-independent

## Additional Resources

- **User Stories**: `specs/core_stories.md` - Detailed feature requirements
- **Domain Model**: `specs/domain_model.md` - Entity relationships and design
- **Clean Architecture**: `specs/clean_architecture.md` - Architecture guidelines
- **Quick Start**: `QUICK_START.md` - Minimal setup guide

## License

This project is open source. See the repository for license details.
