# Internal FastAPI Guidelines

## Project Guidelines

These project guidelines define how backend APIs should be implemented:

- Use `APIRouter` per domain and keep route modules small.
- Validate all request payloads with Pydantic models.
- Return consistent error structures with clear `detail` fields.
- Prefer dependency injection for database and external clients.

## API Design

- Keep endpoint names predictable and REST-like.
- Use pagination for list endpoints.
- Include health checks for critical services.

## Testing

- Add unit tests for service logic.
- Add integration tests for key endpoints.
- Mock external providers in CI.
