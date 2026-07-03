# Vector Search And QA

## Ingest Notebook Sources Into Vector Store

```bash
discovery vectors ingest --notebook <notebook-id>
```

## Run Similarity Search

```bash
discovery vectors similar --notebook <notebook-id> --query "What are the main findings?" --limit 5
```

## Ask Notebook QA Question

```bash
discovery qa ask --notebook <notebook-id> --question "Summarize key takeaways"
```

## Troubleshooting Empty Results

- Confirm sources were successfully ingested.
- Confirm vector provider is configured and reachable.
- Try broader search phrasing.
