# CLI Tech Plan

## Goal

Restore reliable CLI workflows against the current backend auth model and align CLI use cases with protected API contracts.

## Current State Review

### API auth protection in src/api

- Auth is JWT-based with OAuth2 password grant:
  - Token issue endpoint: [src/api/auth_router.py](src/api/auth_router.py)
  - JWT verification dependency: [src/api/auth/jwt_auth.py](src/api/auth/jwt_auth.py)
- Most business endpoints are protected via `Depends(get_current_user_email_with_api_key)`:
  - notebooks: [src/api/notebooks_router.py](src/api/notebooks_router.py)
  - sources: [src/api/sources_router.py](src/api/sources_router.py)
  - outputs: [src/api/outputs_router.py](src/api/outputs_router.py)
  - vectors: [src/api/vector_search_router.py](src/api/vector_search_router.py)
  - qa: [src/api/qa_router.py](src/api/qa_router.py)
  - mindmap: [src/api/mindmap_router.py](src/api/mindmap_router.py)
  - articles: [src/api/article_search_router.py](src/api/article_search_router.py)
- Public/unprotected endpoints appear intentional:
  - [src/api/main.py](src/api/main.py): `/health`
  - [src/api/qa_router.py](src/api/qa_router.py): `/api/notebooks/qa/health`

### CLI auth behavior in src/cli

- CLI supports JWT login and refresh token rotation:
  - auth commands: [src/cli/commands/auth.py](src/cli/commands/auth.py)
  - HTTP token refresh retry: [src/cli/http_client.py](src/cli/http_client.py)
  - token persistence in profile: [src/cli/config_store.py](src/cli/config_store.py)
- CLI still exposes legacy API key flow:
  - `discovery auth set-api-key` in [src/cli/commands/auth.py](src/cli/commands/auth.py)
  - API key fallback header in [src/cli/http_client.py](src/cli/http_client.py)
- Backend currently does not implement `X-API-Key` auth verification, so API-key-only profiles will fail on protected routes.

### CLI-to-backend route alignment

- Core CLI commands map correctly to existing routes:
  - notebooks: [src/cli/commands/notebooks.py](src/cli/commands/notebooks.py)
  - sources: [src/cli/commands/sources.py](src/cli/commands/sources.py)
  - outputs: [src/cli/commands/outputs.py](src/cli/commands/outputs.py)
  - vectors: [src/cli/commands/vectors.py](src/cli/commands/vectors.py)
  - qa: [src/cli/commands/qa.py](src/cli/commands/qa.py)
  - articles: [src/cli/commands/articles.py](src/cli/commands/articles.py)
- Notable API path inconsistency:
  - article router is `/articles/*` while most others are `/api/*` in [src/api/article_search_router.py](src/api/article_search_router.py)

## Main Gaps Blocking "CLI Works Again"

1. Authentication mode mismatch
- CLI still encourages API key usage in docs and command surface, but backend protected routes require JWT bearer tokens.

2. Legacy docs are misleading
- CLI README and auth docs still describe API-key-first or Firebase-era flows that no longer match current code and backend strategy.

3. Incomplete authorization hardening on some protected routes
- Several routers authenticate requests but do not consistently verify ownership checks after loading resources (especially sources/vector/qa/mindmap paths).
- This is a security gap and also affects confidence in CLI behavior for multi-user usage.

4. Missing CLI parity for a few backend use cases
- Existing CLI covers the major workflows, but still lacks commands for some backend operations such as source rename/restore/extract and search-and-add batch flow.

## Proposed Changes

### A. Make JWT the only supported CLI auth path

Backend:
- Keep OAuth2/JWT auth endpoints as canonical in [src/api/auth_router.py](src/api/auth_router.py).
- Remove API key wording from auth helper comments in [src/api/auth/jwt_auth.py](src/api/auth/jwt_auth.py) and [src/api/auth/authorization.py](src/api/auth/authorization.py).

CLI:
- Deprecate then remove `auth set-api-key` from [src/cli/commands/auth.py](src/cli/commands/auth.py).
- Remove `X-API-Key` fallback from [src/cli/http_client.py](src/cli/http_client.py).
- Update `auth status` to only report JWT states (authenticated, expired, refresh-failed, logged-out).

### B. Add consistent auth guard UX in CLI

- Add a shared preflight helper that checks token presence before protected commands.
- On 401 with refresh failure, emit a single actionable message:
  - `Run discovery auth login --email <email>`
- Apply this consistently in command groups under [src/cli/commands](src/cli/commands).

### C. Harden authorization checks in API

- Ensure owner checks are applied where missing:
  - sources endpoints in [src/api/sources_router.py](src/api/sources_router.py)
  - vector endpoints in [src/api/vector_search_router.py](src/api/vector_search_router.py)
  - QA endpoints in [src/api/qa_router.py](src/api/qa_router.py)
  - mindmap endpoints in [src/api/mindmap_router.py](src/api/mindmap_router.py)
- Reuse existing helpers from [src/api/auth/authorization.py](src/api/auth/authorization.py).

### D. Normalize API route conventions

- Decide and document whether article routes should be under `/api/articles`.
- If changed, provide backward compatibility alias for `/articles/search` during transition.

### E. Expand CLI command parity for backend use cases

- Add commands in [src/cli/commands/sources.py](src/cli/commands/sources.py):
  - rename
  - restore
  - extract
  - preview
  - search-and-add
- Keep command naming aligned with existing UX patterns.

### F. Refresh docs to the real flow

- Update [src/cli/README.md](src/cli/README.md) with email/password JWT setup.
- Update auth docs under [docs](docs) to remove Firebase/API-key-era instructions.
- Provide a short migration section: old API key profile -> JWT login profile.

## Implementation Phases

### Phase 1: Stabilize auth and docs (highest priority)

1. Remove API key runtime path from CLI client and command surface.
2. Update docs and quick start examples to JWT login flow.
3. Add auth preflight messaging for protected commands.

Acceptance:
- A profile with only URL and successful `auth login` can run notebooks/sources/outputs/vectors/qa commands.
- A profile with only legacy API key fails fast with clear migration guidance.

### Phase 2: Authorization correctness

1. Add/standardize ownership checks in sources, vectors, qa, and mindmap routers.
2. Add tests for cross-user access denial (403/404 behavior as intended).

Acceptance:
- Authenticated user cannot read or mutate another user’s resources by UUID.

### Phase 3: CLI parity improvements

1. Add missing source subcommands for restore/rename/extract/preview/search-and-add.
2. Add CLI integration tests for primary use cases.

Acceptance:
- CLI can execute all requested core use cases end-to-end with only JWT auth.

## Test Plan

### API tests

- Auth flow:
  - register -> token -> me -> refresh -> logout
- Authorization:
  - user A resource access from user B should be denied
- Route compatibility:
  - if article path is migrated, both old and new paths should pass during transition

### CLI tests

- Profile setup and login:
  - `config init`
  - `auth register`
  - `auth login`
  - `auth status`
- Command smoke suite using authenticated profile:
  - notebooks list/create/show/update/rename/delete
  - sources add/list/show/remove
  - vectors ingest/similar/count
  - outputs list/create/show/preview/search/delete
  - qa ask/health

## Risks and Mitigations

- Risk: Breaking existing local scripts that still use API key.
  - Mitigation: short deprecation window and clear migration output.

- Risk: Ownership checks may expose latent repository query assumptions.
  - Mitigation: add focused tests before refactor and run staged rollout.

- Risk: Route normalization for articles may break clients.
  - Mitigation: maintain alias route temporarily and announce cutoff version.

## Recommended Immediate Next Step

Implement Phase 1 first so CLI reliability returns quickly: remove API-key runtime path, tighten auth error UX, and align docs with JWT login.