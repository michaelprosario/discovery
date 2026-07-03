# CLI JWT Authentication Migration Guide

## Overview

Discovery CLI now uses JWT bearer authentication via email/password login.
Legacy API-key-only profiles are no longer supported for protected endpoints.

## Old vs New

### Old profile (legacy)

```bash
discovery config init --url http://localhost:8000 --api-key <key>
```

### New profile (JWT)

```bash
discovery config init --url http://localhost:8000
discovery auth login --email you@example.com
```

## Migration Steps

1. Keep your existing profile URL (or re-init if needed).

```bash
discovery config init --url http://localhost:8000 --profile default
```

2. Login to receive access and refresh tokens.

```bash
discovery auth login --email you@example.com
```

3. Verify status.

```bash
discovery auth status
```

Expected states:
- `authenticated`
- `expired`
- `refresh-failed`
- `logged-out`

4. Re-run your normal CLI workflows.

```bash
discovery notebooks list
discovery sources list --notebook <notebook-id>
```

## What changed in command surface

- Removed: `discovery auth set-api-key`
- Removed: `discovery config init --api-key`
- Kept: `discovery auth register`, `discovery auth login`, `discovery auth status`, `discovery auth logout`

## Troubleshooting

If a protected command returns unauthorized:

```text
Authentication required. Run discovery auth login --email <email>
```

Then run:

```bash
discovery auth login --email you@example.com
```
