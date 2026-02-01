from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_write_db, get_read_db

SessionWriteDep = Annotated[AsyncSession, Depends(get_write_db)]
SessionReadDep = Annotated[AsyncSession, Depends(get_read_db)]

# Default to read for safe-by-default, or write if simplicity is preferred.
# For this demo, most endpoints are Read-Only.
SessionDep = SessionReadDep
