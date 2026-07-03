# Discovery Documentation Site Plan (MkDocs)

## 1) Objective

Create a documentation site for Discovery that answers the most common open-source project needs:

- What is this project and why should I use it?
- How do I run it locally quickly?
- How do I use it through API and CLI?
- How does the architecture work?
- How do I contribute safely?
- What are common failure modes and fixes?

This plan uses MkDocs as the publishing platform and organizes docs for three audiences:

- Users: install, run, and use features.
- Developers: architecture, API details, local development workflows.
- Contributors: standards, testing, and pull request expectations.

## 2) Scope and Required Sections

This site will explicitly include the requested sections:

- README
- Getting Started
- Usage Examples
- API Reference
- Contribution Guidelines
- FAQ
- License

And it will include strong coverage for:

- CLI usage
- Chroma vector store usage
- Architecture

## 3) Recommended MkDocs Stack

### Core

- mkdocs
- mkdocs-material

### Useful plugins/extensions

- mkdocs-awesome-pages-plugin (simpler nav management)
- pymdown-extensions (tabs, details, highlighting)
- mike (versioned docs for releases)

### API docs approach

Use the existing `openapi.json` as the source of truth.

Two practical options:

1. Embed Swagger UI in MkDocs pages (best for interactive exploration).
2. Generate static endpoint pages from OpenAPI for searchable text docs.

Recommendation: start with embedded Swagger UI for speed, then add generated static endpoint pages if needed.

## 4) Proposed Documentation Information Architecture

### Top-level nav

- Home (README summary)
- Getting Started
- Usage Examples
- CLI Guide
- Vector Stores
- Architecture
- API Reference
- Contributing
- FAQ
- License

### Files and folders

```text
docs/
  index.md
  getting-started/
    prerequisites.md
    local-setup.md
    configuration.md
    run-and-verify.md
  usage/
    notebook-lifecycle.md
    source-ingestion.md
    vector-search-and-qa.md
    output-generation.md
  cli/
    overview.md
    quickstart.md
    command-groups.md
    scripting.md
  vector-stores/
    overview.md
    chroma.md
    weaviate.md
    provider-selection.md
  architecture/
    clean-architecture.md
    domain-model.md
    request-flow.md
    auth-model.md
  api/
    overview.md
    auth.md
    notebooks.md
    sources.md
    vectors.md
    outputs.md
    qa.md
    articles.md
  contributing/
    contribution-guidelines.md
    development-workflow.md
    coding-standards.md
    testing.md
  faq.md
  license.md
mkdocs.yml
```

## 5) Section-by-Section Content Plan

## README (Home)

Purpose: explain the project at a glance for all audiences.

Content:

- What Discovery is and who it is for.
- Core capabilities (notebooks, sources, vectors, outputs, QA).
- High-level architecture summary.
- Quick links to Getting Started, API, and CLI.

Source alignment:

- Reuse concise portions from existing root `README.md`.
- Keep root README and docs home synchronized.

## Getting Started

Purpose: get new users from clone to running system quickly.

Content:

- Prerequisites (`uv`, Python, Docker).
- Environment variables and `.env` template.
- Start PostgreSQL and vector backend.
- Run migrations.
- Start API server.
- Verify with `/health` and `/docs`.

Chroma-specific addition:

- Clear "Use Chroma in local mode" section with:
  - `VECTOR_DB_PROVIDER=chroma`
  - `CHROMA_PERSIST_DIR=./chroma_data`

## Usage Examples

Purpose: show realistic end-to-end use, not just endpoints.

Example flows:

- Create notebook -> add URL/file/text source -> ingest vectors -> ask QA question.
- Generate output (blog/mindmap) and inspect result.
- Search articles and add to notebook.

Each example includes:

- API version (curl/httpie)
- CLI version (`discovery ...`)

## API Reference

Purpose: technical depth for developers.

Content:

- Authentication model and token lifecycle.
- Endpoint groups by domain (notebooks, sources, vectors, outputs, QA, articles).
- Request/response examples and common error codes.
- Link/embedding of `openapi.json` spec-driven docs.

## Contribution Guidelines

Purpose: enable contributions with predictable quality.

Content:

- Branching and pull request workflow.
- Commit style expectations.
- Testing requirements (unit/integration).
- Architecture guardrails (core vs infrastructure dependencies).
- Documentation contribution rules.

## FAQ

Purpose: answer recurring setup and operations problems.

Initial entries:

- Why am I getting 401 from CLI/API?
- Why vector search returns empty results?
- Chroma vs Weaviate: when should I use each?
- Why ingestion fails for some file types?
- How to reset local state safely?

## License

Purpose: legal clarity.

Content:

- Include current project license text summary and link to root `LICENSE.md`.

## 6) Deep Coverage Requirements

## A) CLI Usage Coverage

Create a dedicated CLI area with:

- Install and entrypoint (`discovery`).
- Profile setup and auth (`config`, `auth`).
- Command-group cookbook:
  - notebooks
  - sources
  - vectors
  - outputs
  - qa
  - articles
- Script automation patterns using `--format json|yaml`.
- Troubleshooting auth/profile issues.

Primary source material:

- `src/cli/README.md`
- `src/cli/commands/*`

## B) Chroma as Vector Store Coverage

Create `vector-stores/chroma.md` with:

- Provider selection via `VECTOR_DB_PROVIDER=chroma`.
- Modes:
  - persistent local mode (recommended)
  - client/server mode (`CHROMA_HOST`, `CHROMA_PORT`)
  - in-memory testing mode
- Data persistence location (`CHROMA_PERSIST_DIR`, default `./chroma_data`).
- Troubleshooting and performance notes.

Primary source material:

- `src/infrastructure/providers/vector_database_factory.py`
- `agentPlans/VECTOR_DATABASE_CONFIGURATION.md`
- `src/infrastructure/providers/chroma_vector_database_provider.py`

## C) Architecture Coverage

Create architecture pages with diagrams and rules:

- Clean Architecture layers:
  - API
  - Core
  - Infrastructure
- Request flow from HTTP -> use case -> persistence/vector providers.
- Provider abstraction strategy (`IVectorDatabaseProvider` + factory).
- Auth flow (JWT, protected endpoints).

Primary source material:

- `specs/clean_architecture.md`
- `specs/domain_model.md`
- `src/core`, `src/api`, `src/infrastructure`

## 7) Suggested mkdocs.yml (initial)

```yaml
site_name: Discovery
site_description: Local NotebookLM-like research system
repo_url: https://github.com/michaelprosario/discovery
theme:
  name: material
nav:
  - Home: index.md
  - Getting Started:
      - Prerequisites: getting-started/prerequisites.md
      - Local Setup: getting-started/local-setup.md
      - Configuration: getting-started/configuration.md
      - Run and Verify: getting-started/run-and-verify.md
  - Usage Examples:
      - Notebook Lifecycle: usage/notebook-lifecycle.md
      - Source Ingestion: usage/source-ingestion.md
      - Vector Search and QA: usage/vector-search-and-qa.md
      - Output Generation: usage/output-generation.md
  - CLI Guide:
      - Overview: cli/overview.md
      - Quickstart: cli/quickstart.md
      - Command Groups: cli/command-groups.md
      - Scripting: cli/scripting.md
  - Vector Stores:
      - Overview: vector-stores/overview.md
      - Chroma: vector-stores/chroma.md
      - Weaviate: vector-stores/weaviate.md
      - Provider Selection: vector-stores/provider-selection.md
  - Architecture:
      - Clean Architecture: architecture/clean-architecture.md
      - Domain Model: architecture/domain-model.md
      - Request Flow: architecture/request-flow.md
      - Auth Model: architecture/auth-model.md
  - API Reference:
      - Overview: api/overview.md
      - Auth: api/auth.md
      - Notebooks: api/notebooks.md
      - Sources: api/sources.md
      - Vectors: api/vectors.md
      - Outputs: api/outputs.md
      - QA: api/qa.md
      - Articles: api/articles.md
  - Contributing:
      - Contribution Guidelines: contributing/contribution-guidelines.md
      - Development Workflow: contributing/development-workflow.md
      - Coding Standards: contributing/coding-standards.md
      - Testing: contributing/testing.md
  - FAQ: faq.md
  - License: license.md
markdown_extensions:
  - admonition
  - tables
  - toc:
      permalink: true
plugins:
  - search
```

## 8) Phased Implementation Plan

## Phase 1: Foundation (fast value)

- Add MkDocs scaffold and nav.
- Publish Home, Getting Started, FAQ, License.
- Add CLI quickstart and Chroma quickstart pages.

Exit criteria:

- New user can run local stack and execute at least one CLI workflow.

## Phase 2: Technical Depth

- Add Architecture pages with diagrams.
- Add full command-group CLI docs.
- Add API Reference pages linked to OpenAPI.

Exit criteria:

- Contributor can understand architecture boundaries and map feature requests to layers.

## Phase 3: Contributor Experience

- Add contributing workflow, coding/testing standards.
- Add troubleshooting playbooks and release/version docs.

Exit criteria:

- External contributor can submit a compliant PR without out-of-band guidance.

## 9) Documentation Quality Gates

- Every command example is copy/paste runnable.
- Every env var is documented once in a canonical page and linked elsewhere.
- Every API section includes auth requirements and error examples.
- Every architecture page ties to concrete code locations.
- CI check runs `mkdocs build` on pull requests.

## 10) Immediate Next Authoring Backlog

1. Create MkDocs scaffold (`mkdocs.yml`, `docs/`).
2. Migrate core onboarding content from root `README.md` and `QUICK_START.md`.
3. Write CLI docs from `src/cli/README.md` plus command source.
4. Write Chroma guide from vector provider factory/config docs.
5. Add architecture pages from `specs/clean_architecture.md` and `specs/domain_model.md`.
6. Integrate API reference from `openapi.json`.

## 11) Risks and Mitigations

- Risk: docs drift from implementation.
  - Mitigation: assign page owners and add docs checks to PR template.

- Risk: API reference becomes stale.
  - Mitigation: generate/validate from `openapi.json` in CI.

- Risk: too much overlap between root README and docs site.
  - Mitigation: keep root README concise and link to docs site for depth.

## 12) Definition of Done

The documentation site is complete when:

- All required sections are published.
- CLI, Chroma, and architecture docs are comprehensive and task-oriented.
- A first-time contributor can install, run, test, and submit a PR using docs only.
- Docs build succeeds in CI and is published from default branch.
