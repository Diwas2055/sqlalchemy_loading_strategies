"""Script to seed the database with sample data."""

import sys
import os

# Add project root to path for imports
sys.path.append(os.getcwd())

import asyncio
from app.core.database import db_manager, init_db
from scripts.seed_data import seed_database


async def main():
    """Initialize database and seed with data."""
    # Ensure tables exist
    await init_db()

    # Create session
    async with db_manager.primary_session_factory() as session:
        try:
            await seed_database(session)
            print("\nDatabase seeded successfully!")
            print("Run: uvicorn app.main:app --reload")
        except Exception as e:
            print(f"Error seeding database: {e}")
            await session.rollback()
            raise e


if __name__ == "__main__":
    asyncio.run(main())
