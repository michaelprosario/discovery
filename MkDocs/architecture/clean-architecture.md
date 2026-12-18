# Clean Architecture

Discovery follows a layered architecture that keeps business logic independent from frameworks and infrastructure details.

## Layers

- API layer: FastAPI routers, request/response contracts.
- Core layer: entities, use cases, service orchestration, interfaces.
- Infrastructure layer: MongoDB repositories, vector providers (MongoDB Vector Search by default), embedding providers, external integrations.

## Dependency Rule

Dependencies point inward:

- API -> Core
- Infrastructure -> Core
- Core does not depend on API or Infrastructure concrete implementations.
