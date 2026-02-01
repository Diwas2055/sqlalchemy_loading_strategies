# SQLAlchemy Loading Strategies & Enterprise Demo

A comprehensive FastAPI + SQLAlchemy project demonstrating loading strategies, N+1 problem solutions, and enterprise-grade database patterns.

## Overview

This project demonstrates:

- **Loading Strategies**: Lazy, Eager (`joinedload`), and Selectin (`selectinload`).
- **Performance**: N+1 problem analysis and resolution.
- **Enterprise Architecture**:
  - PostgreSQL Primary + Read Replicas (Read/Write Splitting).
  - Async connection pooling with `asyncpg`.
  - Redis caching implementation.
  - Database migrations with Async Alembic.

## Project Structure

```
sqlalchemy_loading_demo/
├── app/
│   ├── api/
│   │   ├── routers/         # API endpoints (Read/Write demos)
│   │   └── dependencies.py  # Session injection (SessionWriteDep, SessionReadDep)
│   ├── core/
│   │   ├── database.py      # Async Database Manager (Read/Write splitting)
│   │   └── cache.py         # Redis caching layer
│   ├── models/
│   │   └── sql.py           # SQLAlchemy models with indexes
│   ├── schemas/
│   │   ├── requests.py      # Pydantic input models
│   │   └── responses.py     # Pydantic response models
│   ├── services/
│   │   └── loading_service.py # Business logic
│   └── main.py              # App entry point
├── scripts/                 # Utility scripts (seeding)
├── alembic/                 # Async migrations
└── requirements.txt
```

## Setup

### Prerequisites

- Python 3.10+
- PostgreSQL (Primary + Optional Replicas)
- Redis

### Installation

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Set the following environment variables (or rely on defaults in `app/core/database.py`):

- `PRIMARY_DB_URL`: `postgresql+asyncpg://user:pass@localhost:5432/db`
- `REPLICA_DB_URLS`: JSON list of replica URLs (optional)
- `REDIS_URL`: `redis://localhost:6379/0`

### Migrations

```bash
# Initialize migrations
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

### Run

```bash
# Seed database (ensure DB is running first)
python scripts/seed_db.py

# Start server
uvicorn app.main:app --reload
```

## Features Explained

### Database Architecture

- **Primary**: Handles all WRITE operations (INSERT, UPDATE, DELETE).
- **Replicas**: Handles READ operations via Round-Robin load balancing.
- **Connection Pool**: Tuned with `pool_size`, `max_overflow`, and `pool_recycle`.

### Read/Write Splitting

- **Write Operations**: Use `SessionWriteDep` to inject a session bound to the Primary engine.
  - Example: `POST /authors`
- **Read Operations**: Use `SessionReadDep` to inject a session bound to a Replica engine.
  - Example: `GET /authors/lazy`

### Caching Strategy

- **Redis**: Used for high-frequency reads.
- **Cache-Aside Pattern**: Application checks cache first, then DB, then populates cache.
- **Warming**: Utility to pre-load popular data.

### Loading Strategies

- **Lazy Loading**: Default. Loads on demand. Risk of N+1.
- **Eager Loading (`joinedload`)**: Single JOIN. Good for many-to-one.
- **Selectin Loading (`selectinload`)**: Batch load. Good for collections.

## License

MIT License
