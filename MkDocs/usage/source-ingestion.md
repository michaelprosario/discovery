# Source Ingestion

Discovery supports URL, file, and text sources.

## URL Source

URL imports accept only absolute HTTP(S) publisher links. Relative search links and
redirect references are validated before use. Discovery blocks private and local
network destinations and stores the verified final publisher URL as the source
citation. Protected, login, paywall, challenge, unsupported, and duplicate content
may be rejected with an actionable category.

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
