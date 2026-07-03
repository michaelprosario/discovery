# CLI Authentication Migration Summary

## Result

CLI authentication is now aligned with backend JWT auth.

## Implemented

- Removed legacy API-key runtime path in CLI HTTP client.
- Removed `discovery auth set-api-key` command.
- Removed `discovery config init --api-key` option.
- Added JWT auth preflight for protected CLI command groups.
- Standardized unauthorized guidance to:
  - `Authentication required. Run discovery auth login --email <email>`
- Updated auth status output to JWT-only states.
- Updated article CLI route to `/api/articles/search`.
- Added article route compatibility alias:
  - `/api/articles/search` (new)
  - `/articles/search` (legacy alias)
- Added missing source CLI commands:
  - `rename`, `restore`, `extract`, `preview`, `search-and-add`
- Added ownership checks in API routers for:
  - sources, vectors, qa, mindmap

## Migration Command

```bash
discovery config init --url http://localhost:8000
discovery auth login --email you@example.com
```
