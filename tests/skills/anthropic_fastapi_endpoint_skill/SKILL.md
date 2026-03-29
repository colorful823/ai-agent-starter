---
name: anthropic_fastapi_endpoint_skill
description: Build a FastAPI endpoint using internal API patterns.
tags: fastapi, backend, api, skill-example
---

# anthropic_fastapi_endpoint_skill

## Instructions
1. Create an APIRouter for the endpoint module.
2. Define request and response Pydantic models.
3. Validate business constraints early and return clear errors.
4. Keep handler logic thin and move business logic into services.
5. Add consistent status codes and error response schema.

## Examples
- Input: Create POST /users endpoint for onboarding.
- Output: FastAPI router with typed request/response and robust validation.
