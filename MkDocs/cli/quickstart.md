# CLI Quickstart

## Install CLI From Repository

```bash
python -m pip install -e .
```

## Configure API Profile

```bash
discovery config init --url http://localhost:8000
```

## Authenticate

```bash
discovery auth login --email you@example.com
```

## Verify Connectivity

```bash
discovery config test
discovery auth status
```

## First Notebook Flow

```bash
discovery notebooks create --name "My Notebook"
discovery notebooks list
```
