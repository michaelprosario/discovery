# Output Generation

Outputs capture generated artifacts tied to a notebook.

## Create And List Outputs

```bash
discovery outputs create --notebook <notebook-id> --title "Draft Blog" --type blog_post
discovery outputs list --notebook <notebook-id>
```

## Inspect Output Content

```bash
discovery outputs show <output-id>
discovery outputs preview <output-id>
```

## Practical Pattern

1. Ingest source content into vectors.
2. Generate output from notebook context.
3. Review and iterate prompt/template settings.
