# Deployment Guide

## GitHub Repository Setup

This project is ready to be pushed to GitHub at: `https://github.com/Dakshesh-007/fintech-wallet-api`

### Files Included in Repository:
- `main.py` - FastAPI application with all endpoints
- `models.py` - SQLAlchemy database models
- `schemas.py` - Pydantic validation schemas
- `utils.py` - Security utilities (JWT, password hashing)
- `database.py` - Database configuration
- `migrate_db.py` - Database migration script
- `requirements.txt` - Python dependencies
- `README.md` - Project documentation
- `tests/` - Complete test suite
- `.gitignore` - Git ignore rules

### Files Excluded (via .gitignore):
- `*.db` - Database files
- `*.log` - Log files
- `venv/` - Virtual environment
- `__pycache__/` - Python cache
- `.pytest_cache/` - Test cache

## Quick Start After Cloning

```bash
# Clone the repository
git clone https://github.com/Dakshesh-007/fintech-wallet-api.git
cd fintech-wallet-api

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Initialize database
python migrate_db.py

# Run the server
uvicorn main:app --reload

# Run tests
pytest tests/ -v
```

## Environment Setup

Create a `.env` file with:
```
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///./fintech_wallet.db
```

## API Documentation

Once running, access:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
