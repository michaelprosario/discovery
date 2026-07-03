# Auth Model

Discovery API uses JWT-based authentication.

## High-Level Flow

1. User registers or logs in via auth endpoints.
2. API issues access/refresh tokens.
3. Protected routes require bearer token.
4. CLI stores and reuses tokens per profile.

## Operational Guidance

- Re-run login when token refresh fails.
- Use profile-aware CLI runs for multiple environments.
