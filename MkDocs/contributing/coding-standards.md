# Coding Standards

## Architectural Rules

- Keep core logic framework-independent.
- Depend on interfaces in core, not concrete infrastructure types.
- Keep API routers thin and delegate business behavior to services.

## General Practices

- Add tests for behavior changes.
- Keep changes focused and cohesive.
- Update docs when command or API behavior changes.
