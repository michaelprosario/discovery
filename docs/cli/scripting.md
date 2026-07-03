# CLI Scripting

## Structured Output

Use machine-readable formats for pipelines:

```bash
discovery notebooks list --format json
discovery outputs list --format yaml
```

## Capture Notebook ID With jq

```bash
NOTEBOOK_ID=$(discovery notebooks list --format json | jq -r '.[0].id')
echo "$NOTEBOOK_ID"
```

## Batch Remove Sources

```bash
discovery sources list --notebook "$NOTEBOOK_ID" --format json \
  | jq -r '.[].id' \
  | xargs -I{} discovery sources remove {}
```

## Profile-Specific Runs

```bash
discovery notebooks list --profile staging
```
