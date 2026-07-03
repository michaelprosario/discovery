# Notebook Lifecycle

This walkthrough shows the most common notebook flow.

## API Flow

1. Create notebook.
2. Read/list notebooks.
3. Update notebook metadata.
4. Rename notebook.
5. Delete notebook when done.

## CLI Flow

```bash
discovery notebooks create --name "AI Research" --description "Notes and sources"
discovery notebooks list
discovery notebooks update <notebook-id> --description "Updated description"
discovery notebooks rename <notebook-id> --name "AI Research 2026"
```

See command details in [CLI Command Groups](../cli/command-groups.md).
