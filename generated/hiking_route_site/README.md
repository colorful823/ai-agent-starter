# Hiking Route Explorer

A web application for discovering and exploring nearby hiking trails with interactive maps, trail details, and filtering capabilities.

## Features

- **Interactive Map**: View hiking trails on an interactive map using Leaflet/OpenStreetMap
- **Location-based Search**: Find trails near any location or use your current geolocation
- **Trail Filtering**: Filter by difficulty level (easy, moderate, hard, expert)
- **Detailed Trail Information**: View trail length, elevation gain, estimated time, and features
- **Responsive Design**: Works on desktop and mobile devices
- **RESTful API**: Fully documented API endpoints for programmatic access

## Tech Stack

- **Backend**: FastAPI with Python 3.9+
- **Frontend**: HTML/CSS/JavaScript with Leaflet.js for maps
- **Data Validation**: Pydantic models
- **Geospatial**: Geopy for distance calculations
- **Configuration**: Pydantic Settings with environment variables

## Installation

### Using uv (recommended)

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Navigate to project directory
cd hiking_route_site

# Create virtual environment and install dependencies
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -e .
```

### Using pip

```bash
cd hiking_route_site
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Running the Application

```bash
# Start the development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Or run directly:

```bash
python main.py
```

The application will be available at:
- Web Interface: http://localhost:8000
- API Documentation: http://localhost:8000/api/docs
- Alternative Docs: http://localhost:8000/api/redoc

## API Endpoints

### Trails API

- `GET /api/trails/` - List all trails with optional filtering
- `GET /api/trails/search` - Search trails near a location
  - Parameters: `lat`, `lon`, `radius` (km), `difficulty`
- `GET /api/trails/{trail_id}` - Get specific trail details
- `POST /api/trails/` - Create a new trail (admin)

### Health Check

- `GET /health` - Service health status

### Web Pages

- `GET /` - Main web interface with interactive map
- `GET /map` - Interactive trail map

## Project Structure

```
hiking_route_site/
├── main.py              # Main FastAPI application
├── pyproject.toml       # Project dependencies and configuration
├── requirements.txt     # Python dependencies
├── templates/
│   └── index.html      # Web interface template
└── README.md           # This file
```

## Configuration

Create a `.env` file in the project root:

```env
APP_NAME="Hiking Route Explorer"
DEBUG=false
MAPBOX_ACCESS_TOKEN=your_mapbox_token_here  # Optional
OPENSTREETMAP_ENABLED=true
API_TIMEOUT=30
```

## Development

### Code Quality

```bash
# Format code
black main.py

# Lint code
ruff check main.py

# Run tests (when available)
pytest
```

### Adding New Features

1. **New API Endpoints**: Add to the appropriate APIRouter in `main.py`
2. **New Models**: Create Pydantic models for data validation
3. **New Services**: Implement business logic in service classes
4. **Frontend Updates**: Modify `templates/index.html` and add JavaScript

## Sample Data

The application includes sample hiking trails for demonstration:

1. **Mountain Peak Trail** - Hard difficulty, 8.5km, 1200m elevation gain
2. **Lakeside Loop** - Easy difficulty, 3.2km, scenic lake views
3. **Waterfall Adventure** - Moderate difficulty, 5.0km, waterfall feature

## Deployment Considerations

1. **Database**: Replace in-memory storage with PostgreSQL/PostGIS for production
2. **Caching**: Add Redis for API response caching
3. **Authentication**: Implement JWT or OAuth for user accounts
4. **External APIs**: Integrate with AllTrails, OpenStreetMap, or other trail databases
5. **Monitoring**: Add logging, metrics, and health checks
6. **Security**: Implement rate limiting, CORS, and input validation

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request