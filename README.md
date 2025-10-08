# Voltai Backend API

FastAPI backend for the Voltai project.

## Setup

### 1. Create and activate virtual environment

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows PowerShell
.\venv\Scripts\Activate.ps1

# Activate on Windows CMD
.\venv\Scripts\activate.bat

# Activate on Linux/Mac
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the backend directory and add:
```env
APP_NAME=Voltai API
DEBUG=True
DATABASE_URL=sqlite:///./voltai.db
SECRET_KEY=your-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173,http://localhost:8080
FAL_KEY=your-fal-ai-api-key-here
```

- Set a secure `SECRET_KEY` (generate with: `openssl rand -hex 32`)
- Configure your `DATABASE_URL`
- Set appropriate `ALLOWED_ORIGINS` for CORS
- **Add your fal.ai API key** in `FAL_KEY` (get it from https://fal.ai/)

### 4. Run the development server

```bash
uvicorn app.main:app --reload
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive API docs (Swagger)**: http://localhost:8000/docs
- **Alternative API docs (ReDoc)**: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── __init__.py         # Package initialization
│   ├── main.py             # FastAPI app entry point
│   ├── config.py           # Configuration settings
│   ├── database.py         # Database connection & session
│   ├── models/             # SQLAlchemy models
│   ├── schemas/            # Pydantic schemas
│   ├── routes/             # API route handlers
│   └── services/           # Business logic layer
├── .env                    # Environment variables
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## API Endpoints

### Job Management (fal.ai Integration)

- **POST /api/jobs** - Submit an image editing job
  - Upload image + prompt
  - Returns job_id and status
  - Job is processed by fal.ai

- **GET /api/jobs/{id}** - Get job status
  - Poll for job completion
  - Returns status and result URL when ready

- **GET /api/jobs** - List all jobs
  - Returns all jobs from in-memory store

## Development

### Adding a new endpoint

1. Create a Pydantic schema in `app/schemas/`
2. Create a SQLAlchemy model in `app/models/` (if needed)
3. Create business logic in `app/services/`
4. Create route handler in `app/routes/`
5. Register the router in `app/main.py`

### Database migrations

Initialize Alembic (first time only):
```bash
alembic init alembic
```

Create a migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Testing

```bash
# Install testing dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest
```

## Production Deployment

1. Set `DEBUG=False` in `.env`
2. Use a production database (PostgreSQL recommended)
3. Generate a secure `SECRET_KEY`
4. Configure proper CORS origins
5. Use a production ASGI server like Gunicorn:

```bash
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

## License

[Your License Here]

