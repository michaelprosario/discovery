# Discovery CLI

A Typer-powered command line interface for orchestrating the Discovery research system over its FastAPI backend. The CLI enables you to configure API profiles, manage notebooks and sources, trigger vector ingestion, generate outputs, and run question answering – all from a terminal session or within shell scripts.

## Installation

```bash
# from the repository root
python -m pip install -e .

# or install into an isolated environment via pipx
pipx install path/to/discovery
```

The project publishes the console script `discovery` via the entry point declared in `pyproject.toml`.

## First Run

1. Boot the Discovery FastAPI service (e.g., `scripts/dev.sh` or Docker).
2. Point the CLI at the API by creating a profile:
   ```bash
   discovery config init --url http://localhost:8000
   ```
3. Login with email/password to obtain JWT tokens:
   ```bash
   discovery auth login --email you@example.com
   ```

4. Verify connectivity:
   ```bash
   discovery config test
   ```
5. List notebooks to confirm everything is wired up:
   ```bash
   discovery notebooks list
   ```

Configuration is stored in `~/.discovery/config.toml` (override with `DISCOVERY_CONFIG_HOME`). Runtime state such as the most recently used notebook GUID lives in `state.json` in the same directory.

## Authentication

The Discovery CLI uses JWT bearer authentication to communicate with the FastAPI backend.

### Setup

1. Initialize your profile with API URL:
   ```bash
   discovery config init --url http://localhost:8000
   ```

2. Login and store JWT tokens:
   ```bash
   discovery auth login --email you@example.com
   ```

### Authentication Commands

```bash
discovery auth login --email <you@example.com> # Login and store JWT tokens
discovery auth status                          # Check authentication status
discovery auth logout                          # Clear stored JWT tokens
```

### Multiple Profiles

Work with different API environments using profiles:

```bash
# Create profile
discovery config init --url https://api.staging.com --profile staging

# Use specific profile for commands
discovery notebooks list --profile staging

# Switch active profile
discovery config use staging

# Check status of a specific profile
discovery auth status --profile staging
```

## Output Formats

Every resource listing command accepts `--format/--format json|yaml|text|table`. Table output (default) uses `rich`; JSON/YAML are convenient for scripting pipelines.

## Command Groups

| Command | Alias | Highlights |
| --- | --- | --- |
| `discovery config` | — | Initialize profiles, switch `--profile`, emit `.env` snippets, run health checks. |
| `discovery auth` | — | Manage JWT authentication: register, login, status, logout. |
| `discovery notebooks` | `discovery nb` | CRUD operations, tag management, recent notebook tracking, blog post generation. |
| `discovery sources` | `discovery src` | Add URL/file/text sources, list or inspect sources, delete entries. |
| `discovery vectors` | `discovery vec` | Ingest notebooks, run semantic similarity queries, count/purge vectors, create collections. |
| `discovery outputs` | `discovery out` | List/create/search outputs, preview content, delete artefacts. |
| `discovery articles` | — | Fetch candidate articles for a research question. |
| `discovery qa` | — | Ask a notebook question with RAG and view service health. |

All commands respect `--profile` to target a specific configuration profile. When a notebook GUID is not supplied the CLI falls back to the last notebook you touched (`discovery notebooks recent --set <id>` to override).

## Scripting Tips

- Use `--format json` or `--format yaml` for machine-readable responses.
- Pipe results through `jq`, e.g., `discovery notebooks list --format json | jq '.notebooks[0].id'`.
- Combine with `xargs` to batch operations: `discovery sources list -n <id> --format json | jq -r '.[] | .id' | xargs -I{} discovery sources remove {}`.

## Environment Variables

- `DISCOVERY_CONFIG_HOME`: override the configuration directory (default `~/.discovery`).
- `DISCOVERY_API_URL`, `DISCOVERY_NOTEBOOK_GUID`: produced by `discovery config env` for shell integration.

## Development Notes

- Commands live under `src/cli/commands/` and share helpers (`config_store.py`, `runtime.py`, `output.py`, `utils.py`).
- Add new command groups by creating a Typer app and registering it in `src/cli/__main__.py`.
- Integration tests can mock the API using `httpx.MockTransport` or `respx`; see `tests/cli/` (create as needed).

## Discovery CLI Examples
  
```bash
# General help
discovery --help
discovery notebooks --help

# Initialize and authenticate
discovery config init --url http://localhost:8000
discovery auth login --email you@example.com

# Work with notebooks
discovery notebooks list --format json

# Add notebook
discovery notebooks create

48a0acad-e09e-4da0-bfd9-c3fff8b42dca

# Add sources

discovery src add url --notebook 48a0acad-e09e-4da0-bfd9-c3fff8b42dca --format json --url https://en.wikipedia.org/wiki/Genetic_algorithm



# Ingest vectors
discovery vectors ingest --notebook 48a0acad-e09e-4da0-bfd9-c3fff8b42dca



# Ask questions
discovery qa ask --notebook 48a0acad-e09e-4da0-bfd9-c3fff8b42dca --format json --question "How does a genetic algorithm work?"
```
