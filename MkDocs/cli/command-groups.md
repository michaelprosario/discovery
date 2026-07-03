# Command Groups

Use `discovery --help` and `discovery <group> --help` for full details.

## Config And Auth

- `discovery config`
- `discovery auth`

## Core Resource Groups

- `discovery notebooks` (`discovery nb`)
- `discovery sources` (`discovery src`)
- `discovery vectors` (`discovery vec`)
- `discovery outputs` (`discovery out`)

## Research Helpers

- `discovery qa`
- `discovery articles`

## Helpful Patterns

```bash
discovery notebooks list --format json
discovery sources list --notebook <notebook-id> --format yaml
```
