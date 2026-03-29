---
name: hiking-route-website-fastapi
description: Create a FastAPI-based hiking route website with interactive maps, trail search, and RESTful API
tags: fastapi, hiking, trails, maps, geolocation, web-development
---

# hiking-route-website-fastapi

## Instructions
1. Create project structure with pyproject.toml using FastAPI, Pydantic, geopy, folium, and jinja2
2. Implement main.py with FastAPI app following internal guidelines (APIRouter usage, request validation, consistent error detail format)
3. Create Trail models with Pydantic validation for difficulty, coordinates, length, features
4. Implement TrailService for in-memory trail storage with sample data
5. Create API endpoints: GET /api/trails/, GET /api/trails/search (location-based), GET /api/trails/{id}, POST /api/trails/
6. Add health check endpoint
7. Create templates/index.html with responsive design, Leaflet map, and interactive trail search
8. Implement geolocation support in frontend
9. Add error handling and consistent error response format
10. Include comprehensive README.md with setup instructions and API documentation

## Examples
- Input: 我想构建一个展示附近徒步路线的网站项目。
- Output: Created hiking route website project with FastAPI backend, interactive map frontend, and RESTful API
