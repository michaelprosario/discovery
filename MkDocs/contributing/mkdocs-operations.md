# MkDocs Operations

This page is the practical playbook for common documentation operations.

## Install Docs Tooling

```bash
uv sync --extra docs
```

## Run Local Docs Server

```bash
uv run mkdocs serve
```

Default local URL:

- http://127.0.0.1:8000

## Build Static Site

```bash
uv run mkdocs build --strict
```

Generated output goes to `site/`.

## Common Day-To-Day Operations

## 1) Add A New Page

1. Create a markdown file under `docs/`.
2. Add it to `nav` in `mkdocs.yml`.
3. Run `uv run mkdocs build --strict`.

## 2) Reorder Navigation

Edit the `nav` section in `mkdocs.yml` and move entries to desired order.

## 3) Rename A Page

1. Rename file under `docs/`.
2. Update `mkdocs.yml` nav entry.
3. Fix links that pointed to old path.
4. Build with `--strict`.

## 4) Add Code Blocks With Copy Button

Use fenced code blocks:

```markdown
```bash
discovery notebooks list
```
```

## 5) Add Admonitions

```markdown
!!! note
    This operation requires a running API server.
```

## 6) Validate Broken Links Early

Always run:

```bash
uv run mkdocs build --strict
```

`--strict` fails build on warnings that can hide doc issues.

## Deploy Operations

## Deploy to GitHub Pages (basic)

```bash
uv run mkdocs gh-deploy --clean
```

## Versioned Docs With mike (optional)

```bash
uv run mike deploy 0.1 latest
uv run mike set-default latest
```

Use this once you publish release versions and want parallel docs tracks.

## CI Operation (recommended)

Add a CI step that runs:

```bash
uv sync --extra docs
uv run mkdocs build --strict
```

## Troubleshooting

## Command not found: mkdocs

Run `uv sync --extra docs` and retry.

## Theme/plugin errors

Ensure optional docs dependencies are installed and lockfile is current.

## Build passes locally but fails in CI

- Confirm same Python version.
- Confirm docs extras are installed in CI.
- Confirm paths and links are case-correct.
