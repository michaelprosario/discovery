# Auth API

Auth endpoints handle registration, login, token refresh, and user identity checks.

## Common Operations

- Register account
- Login and receive tokens
- Refresh tokens
- Query current user

## Common Errors

- `401 Unauthorized`: missing or invalid bearer token
- `403 Forbidden`: authenticated but not allowed for resource
