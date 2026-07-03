# Source Ingestion

Discovery supports URL, file, and text sources.

## URL Source

```bash
discovery sources add url --notebook <notebook-id> --url "https://example.com/article"
```

## File Source

```bash
discovery sources add file --notebook <notebook-id> --path ./sample.pdf
```

## Text Source

```bash
discovery sources add text --notebook <notebook-id> --title "Raw Notes" --content "Important ideas..."
```

## List And Inspect Sources

```bash
discovery sources list --notebook <notebook-id>
discovery sources show <source-id>
```
