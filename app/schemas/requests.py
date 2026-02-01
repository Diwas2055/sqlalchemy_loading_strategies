from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class AuthorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    bio: Optional[str] = None


class BookCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    isbn: Optional[str] = Field(None, max_length=20)
    price: float = Field(0.0, ge=0)
    author_id: int
    publisher_id: Optional[int] = None
