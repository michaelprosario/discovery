# Run And Verify

## Start API Server

```bash
uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

## Verify Health

- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

## Run Test Suite

```bash
uv run pytest tests/ -v
```

## First Functional Check

1. Create a notebook through API docs.
2. Add a source.
3. Run vector ingestion.
4. Ask a QA question.

You can perform the same flow from the terminal with the CLI. See [CLI Quickstart](../cli/quickstart.md).
