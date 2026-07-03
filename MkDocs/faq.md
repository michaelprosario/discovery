# FAQ

## Why do I get 401 errors from CLI commands?

Your profile is likely missing valid JWT tokens. Re-run login:

```bash
discovery auth login --email you@example.com
```

## Why does vector search return no results?

- Confirm sources were added to the notebook.
- Confirm vectors were ingested.
- Confirm vector provider configuration is valid.

## Should I use Chroma or Weaviate?

- Use Chroma for simple local development and low setup overhead.
- Use Weaviate when you need a dedicated vector service and richer scale options.

## How do I reset local development state?

- Stop local services.
- Reset or recreate Postgres container data.
- Clear `chroma_data` only if you intentionally want to drop vector state.
