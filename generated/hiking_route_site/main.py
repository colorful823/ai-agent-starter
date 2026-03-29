"""
Hiking Route Explorer - Main Application
A FastAPI web application for discovering and exploring nearby hiking trails
"""

import os
from typing import List, Optional
from datetime import datetime

from fastapi import FastAPI, APIRouter, HTTPException, Depends, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings
import httpx
from geopy.distance import geodesic
import folium

# Configuration
class Settings(BaseSettings):
    app_name: str = "Hiking Route Explorer"
    debug: bool = False
    mapbox_access_token: str = ""
    openstreetmap_enabled: bool = True
    api_timeout: int = 30
    
    class Config:
        env_file = ".env"

# Models
class TrailBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    difficulty: str = Field(..., pattern="^(easy|moderate|hard|expert)$")
    length_km: float = Field(..., gt=0, le=100)
    elevation_gain_m: Optional[int] = None
    estimated_time_hours: Optional[float] = None
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    features: List[str] = []
    
    @validator('features')
    def validate_features(cls, v):
        valid_features = {'waterfall', 'lake', 'summit', 'forest', 'wildlife', 'camping', 'picnic'}
        for feature in v:
            if feature not in valid_features:
                raise ValueError(f"Invalid feature: {feature}. Must be one of {valid_features}")
        return v

class TrailCreate(TrailBase):
    pass

class TrailResponse(TrailBase):
    id: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class TrailSearchParams(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    radius_km: float = Field(10, gt=0, le=100)
    difficulty: Optional[str] = None
    min_length_km: Optional[float] = None
    max_length_km: Optional[float] = None
    features: Optional[List[str]] = None

class ErrorDetail(BaseModel):
    detail: str
    code: Optional[str] = None
    field: Optional[str] = None

# Services
class TrailService:
    def __init__(self):
        # In-memory storage for demo purposes
        self.trails = {}
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        """Initialize with sample hiking trails"""
        sample_trails = [
            {
                "id": "1",
                "name": "Mountain Peak Trail",
                "description": "A challenging hike to the mountain summit with panoramic views",
                "difficulty": "hard",
                "length_km": 8.5,
                "elevation_gain_m": 1200,
                "estimated_time_hours": 5.5,
                "latitude": 40.7128,
                "longitude": -74.0060,
                "features": ["summit", "forest", "wildlife"],
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "id": "2",
                "name": "Lakeside Loop",
                "description": "Gentle walk around the scenic lake",
                "difficulty": "easy",
                "length_km": 3.2,
                "elevation_gain_m": 50,
                "estimated_time_hours": 1.5,
                "latitude": 40.7580,
                "longitude": -73.9855,
                "features": ["lake", "picnic"],
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "id": "3",
                "name": "Waterfall Adventure",
                "description": "Moderate hike to a beautiful waterfall",
                "difficulty": "moderate",
                "length_km": 5.0,
                "elevation_gain_m": 300,
                "estimated_time_hours": 2.5,
                "latitude": 40.7831,
                "longitude": -73.9712,
                "features": ["waterfall", "forest"],
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            }
        ]
        
        for trail in sample_trails:
            self.trails[trail["id"]] = trail
    
    def get_trail(self, trail_id: str) -> Optional[dict]:
        return self.trails.get(trail_id)
    
    def get_all_trails(self) -> List[dict]:
        return list(self.trails.values())
    
    def search_trails(self, params: TrailSearchParams) -> List[dict]:
        """Search trails based on location and filters"""
        results = []
        
        for trail in self.trails.values():
            # Calculate distance
            trail_coords = (trail["latitude"], trail["longitude"])
            search_coords = (params.latitude, params.longitude)
            distance = geodesic(trail_coords, search_coords).kilometers
            
            if distance > params.radius_km:
                continue
            
            # Apply filters
            if params.difficulty and trail["difficulty"] != params.difficulty:
                continue
            
            if params.min_length_km and trail["length_km"] < params.min_length_km:
                continue
            
            if params.max_length_km and trail["length_km"] > params.max_length_km:
                continue
            
            if params.features:
                if not any(feature in trail["features"] for feature in params.features):
                    continue
            
            # Add distance to result
            trail_with_distance = trail.copy()
            trail_with_distance["distance_km"] = round(distance, 2)
            results.append(trail_with_distance)
        
        # Sort by distance
        results.sort(key=lambda x: x["distance_km"])
        return results
    
    def create_trail(self, trail_data: TrailCreate) -> dict:
        """Create a new trail (for admin use)"""
        trail_id = str(len(self.trails) + 1)
        now = datetime.now()
        
        trail = {
            "id": trail_id,
            **trail_data.dict(),
            "created_at": now,
            "updated_at": now
        }
        
        self.trails[trail_id] = trail
        return trail

class ExternalTrailAPI:
    """Service for integrating with external trail APIs"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30)
    
    async def search_openstreetmap(self, lat: float, lon: float, radius: float = 10):
        """Search for trails in OpenStreetMap"""
        # This is a simplified example - actual OSM API would be more complex
        try:
            # In a real implementation, you would query the OSM Overpass API
            # For now, return mock data
            return []
        except Exception as e:
            print(f"OpenStreetMap API error: {e}")
            return []
    
    async def close(self):
        await self.client.aclose()

# API Routers
trails_router = APIRouter(prefix="/api/trails", tags=["trails"])

@trails_router.get("/", response_model=List[TrailResponse])
async def get_trails(
    difficulty: Optional[str] = Query(None, pattern="^(easy|moderate|hard|expert)$"),
    min_length: Optional[float] = Query(None, gt=0),
    max_length: Optional[float] = Query(None, gt=0),
    service: TrailService = Depends(lambda: TrailService())
):
    """Get all hiking trails with optional filtering"""
    trails = service.get_all_trails()
    
    # Apply filters
    if difficulty:
        trails = [t for t in trails if t["difficulty"] == difficulty]
    
    if min_length:
        trails = [t for t in trails if t["length_km"] >= min_length]
    
    if max_length:
        trails = [t for t in trails if t["length_km"] <= max_length]
    
    return trails

@trails_router.get("/search", response_model=List[TrailResponse])
async def search_trails(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude"),
    radius: float = Query(10, gt=0, le=100, description="Search radius in kilometers"),
    difficulty: Optional[str] = Query(None, pattern="^(easy|moderate|hard|expert)$"),
    service: TrailService = Depends(lambda: TrailService())
):
    """Search for trails near a location"""
    params = TrailSearchParams(
        latitude=lat,
        longitude=lon,
        radius_km=radius,
        difficulty=difficulty
    )
    
    trails = service.search_trails(params)
    return trails

@trails_router.get("/{trail_id}", response_model=TrailResponse)
async def get_trail(
    trail_id: str,
    service: TrailService = Depends(lambda: TrailService())
):
    """Get a specific trail by ID"""
    trail = service.get_trail(trail_id)
    if not trail:
        raise HTTPException(
            status_code=404,
            detail=ErrorDetail(
                detail=f"Trail with ID {trail_id} not found",
                code="TRAIL_NOT_FOUND"
            ).dict()
        )
    return trail

@trails_router.post("/", response_model=TrailResponse, status_code=201)
async def create_trail(
    trail: TrailCreate,
    service: TrailService = Depends(lambda: TrailService())
):
    """Create a new hiking trail (admin endpoint)"""
    created_trail = service.create_trail(trail)
    return created_trail

# Health check router
health_router = APIRouter(tags=["health"])

@health_router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "hiking-route-explorer"
    }

# Main application
app = FastAPI(
    title="Hiking Route Explorer",
    description="A web application for discovering and exploring nearby hiking trails",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Include routers
app.include_router(trails_router)
app.include_router(health_router)

# Templates and static files
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page with interactive map"""
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "Hiking Route Explorer"}
    )

@app.get("/map")
async def get_trail_map():
    """Generate a map with trail markers"""
    # Create a base map
    m = folium.Map(location=[40.7128, -74.0060], zoom_start=10)
    
    # Add sample trail markers
    service = TrailService()
    trails = service.get_all_trails()
    
    for trail in trails:
        popup_html = f"""
        <b>{trail['name']}</b><br>
        Difficulty: {trail['difficulty']}<br>
        Length: {trail['length_km']} km<br>
        {trail['description']}
        """
        
        folium.Marker(
            location=[trail['latitude'], trail['longitude']],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=trail['name']
        ).add_to(m)
    
    # Return map as HTML
    return HTMLResponse(content=m._repr_html_())

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorDetail(
            detail=exc.detail if isinstance(exc.detail, str) else "An error occurred",
            code=getattr(exc, "code", None)
        ).dict()
    )

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    print("Hiking Route Explorer starting up...")

@app.on_event("shutdown")
async def shutdown_event():
    print("Hiking Route Explorer shutting down...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )