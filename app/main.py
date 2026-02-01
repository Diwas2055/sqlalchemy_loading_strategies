from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.routers import demo
from app.core.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events."""
    await init_db()
    yield


app = FastAPI(title="SQLAlchemy Loading Demo", version="1.0.0", lifespan=lifespan)

app.include_router(demo.router)


@app.get("/")
async def root():
    """API information."""
    return {
        "message": "SQLAlchemy Loading Strategies Demo",
        "endpoints": [
            "POST /authors - Create author (Write DB)",
            "/authors/lazy - Demonstrates LAZY loading (N+1 problem)",
            "/authors/eager - Demonstrates EAGER loading (joinedload)",
            "/authors/selectin - Demonstrates SELECT IN loading",
            "/publishers - Demonstrates default eager loading",
            "/books/n-plus-one - Shows N+1 problem in action",
            "/books/fixed - Shows fixed N+1 with eager loading",
            "/customers/orders - Demonstrates nested eager loading",
            "/performance/compare - Compare all strategies",
        ],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
