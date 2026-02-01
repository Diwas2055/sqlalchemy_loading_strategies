from typing import List, Optional, Any
from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BookBase(BaseSchema):
    id: int
    title: str


class ReviewSchema(BaseSchema):
    id: int
    rating: int
    comment: str
    reviewer_name: str


class BookWithReviews(BookBase):
    reviews: List[ReviewSchema] = []
    author_name: Optional[str] = None
    reviews_count: int = 0
    categories: List["CategorySchema"] = []


class AuthorBase(BaseSchema):
    id: int
    name: str
    email: str
    bio: Optional[str] = None


class PublisherSchema(BaseSchema):
    id: int
    name: str
    founded_year: Optional[int] = None
    books_count: int = 0
    books: List[BookBase] = []


class CategorySchema(BaseSchema):
    id: int
    name: str
    description: Optional[str] = None


class OrderItemSchema(BaseSchema):
    id: int
    quantity: int
    unit_price: float
    book_id: int


class OrderSchema(BaseSchema):
    id: int
    total: float
    items: List[OrderItemSchema] = []


class CustomerSchema(BaseSchema):
    id: int
    name: str
    orders_count: int = 0
    orders: List[OrderSchema] = []


class StrategyResponse(BaseModel):
    strategy: str
    description: str
    execution_time_ms: float
    expected_queries: str
    data: Any
    authors_count: Optional[int] = None
    total_books_loaded: Optional[int] = None
    books_count: Optional[int] = None
    customers_count: Optional[int] = None
    warning: Optional[str] = None
    improvement: Optional[str] = None
    note: Optional[str] = None


class PerformanceMetric(BaseModel):
    strategy: str
    time_ms: float
    queries: int
    pros: List[str]
    cons: List[str]
    use_when: str


class ComparisonResponse(BaseModel):
    comparison: List[PerformanceMetric]
    recommendation: str
