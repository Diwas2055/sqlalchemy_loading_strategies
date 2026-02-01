import time
from typing import List, Dict, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from app.models.sql import Author, Book, Publisher, Customer, Order
from app.schemas.responses import (
    StrategyResponse,
    PerformanceMetric,
    ComparisonResponse,
)
from app.schemas.requests import AuthorCreate


class LoadingService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_author(self, author_in: AuthorCreate) -> Author:
        """Create a new author (Write Operation)."""
        author = Author(name=author_in.name, email=author_in.email, bio=author_in.bio)
        self.session.add(author)
        await self.session.commit()
        await self.session.refresh(author)
        return author

    async def get_authors_lazy(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(select(Author))
        authors = result.scalars().all()

        authors_data = []
        for author in authors:
            author_data = {
                "id": author.id,
                "name": author.name,
                "email": author.email,
                "books": [{"id": b.id, "title": b.title} for b in author.books],
            }
            authors_data.append(author_data)

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="LAZY LOADING (N+1 Problem)",
            description="Triggers additional query for each author's books",
            authors_count=len(authors_data),
            total_books_loaded=sum(len(a["books"]) for a in authors_data),
            execution_time_ms=round(execution_time, 2),
            expected_queries=f"{len(authors_data) + 1} queries (1 + N)",
            data=authors_data,
        )

    async def get_authors_eager(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(
            select(Author).options(joinedload(Author.books))
        )
        authors = result.unique().scalars().all()

        authors_data = []
        for author in authors:
            authors_data.append(
                {
                    "id": author.id,
                    "name": author.name,
                    "email": author.email,
                    "books": [{"id": b.id, "title": b.title} for b in author.books],
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="EAGER LOADING (joinedload)",
            description="Loads all data in single JOIN query",
            authors_count=len(authors_data),
            total_books_loaded=sum(len(a["books"]) for a in authors_data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="1 query (JOIN)",
            data=authors_data,
        )

    async def get_authors_selectin(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(
            select(Author).options(selectinload(Author.books))
        )
        authors = result.scalars().all()

        authors_data = []
        for author in authors:
            authors_data.append(
                {
                    "id": author.id,
                    "name": author.name,
                    "email": author.email,
                    "books": [{"id": b.id, "title": b.title} for b in author.books],
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="SELECT IN LOADING (selectinload)",
            description="Uses WHERE IN clause for batch loading",
            authors_count=len(authors_data),
            total_books_loaded=sum(len(a["books"]) for a in authors_data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="2 queries (1 for authors, 1 batch for books)",
            data=authors_data,
        )

    async def get_publishers(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(select(Publisher))
        publishers = result.scalars().all()

        data = []
        for pub in publishers:
            data.append(
                {
                    "id": pub.id,
                    "name": pub.name,
                    "books_count": len(pub.books),
                    "books": [{"id": b.id, "title": b.title} for b in pub.books],
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="DEFAULT EAGER (Model Configuration)",
            description="Relationship defined with lazy='joined'",
            data=data,
            execution_time_ms=round(execution_time, 2),
            expected_queries="1 query with JOIN",
        )

    async def get_books_n_plus_one(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(select(Book))
        books = result.scalars().all()

        data = []
        for book in books:
            data.append(
                {
                    "id": book.id,
                    "title": book.title,
                    "author_name": book.author.name,
                    "reviews_count": len(book.reviews),
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="N+1 PROBLEM (Multiple lazy loads)",
            description="Demonstrates worst-case scenario with multiple lazy relationships",
            books_count=len(data),
            execution_time_ms=round(execution_time, 2),
            expected_queries=f"{len(data) * 2 + 1} queries",
            warning="This is what you want to avoid!",
            data=data,
        )

    async def get_books_fixed(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(
            select(Book).options(
                joinedload(Book.author),
                selectinload(Book.reviews),
            )
        )
        books = result.unique().scalars().all()

        data = []
        for book in books:
            data.append(
                {
                    "id": book.id,
                    "title": book.title,
                    "author_name": book.author.name,
                    "reviews_count": len(book.reviews),
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="FIXED N+1 (joinedload + selectinload)",
            description="Uses combined loading strategies",
            books_count=len(data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="2 queries (1 with joins, 1 batch)",
            improvement="Dramatic reduction in query count",
            data=data,
        )

    async def get_customers_nested(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(
            select(Customer).options(
                selectinload(Customer.orders).selectinload(Order.items)
            )
        )
        customers = result.scalars().all()

        data = []
        for customer in customers:
            orders_data = []
            for order in customer.orders:
                items_data = []
                for item in order.items:
                    items_data.append(
                        {
                            "id": item.id,
                            "quantity": item.quantity,
                            "book_id": item.book_id,
                        }
                    )
                orders_data.append(
                    {
                        "id": order.id,
                        "total": order.total_amount,
                        "items": items_data,
                    }
                )

            data.append(
                {
                    "id": customer.id,
                    "name": customer.name,
                    "orders_count": len(orders_data),
                    "orders": orders_data,
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="NESTED EAGER LOADING",
            description="Chains selectinload for deep relationships",
            customers_count=len(data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="3 queries (customers, orders, items)",
            note="Book uses lazy='raise' - will error if accessed",
            data=data,
        )

    async def compare_performance(self) -> ComparisonResponse:
        results = []

        start = time.time()
        result = await self.session.execute(select(Author))
        authors = result.scalars().all()
        for author in authors:
            _ = [b.title for b in author.books]
        results.append(
            PerformanceMetric(
                strategy="Lazy Loading",
                time_ms=round((time.time() - start) * 1000, 2),
                queries=len(authors) + 1,
                pros=["Memory efficient", "Fast initial load"],
                cons=["N+1 problem", "Multiple round trips"],
                use_when="You don't need related data",
            )
        )

        start = time.time()
        result = await self.session.execute(
            select(Author).options(joinedload(Author.books))
        )
        authors = result.unique().scalars().all()
        for author in authors:
            _ = [b.title for b in author.books]
        results.append(
            PerformanceMetric(
                strategy="Eager (joinedload)",
                time_ms=round((time.time() - start) * 1000, 2),
                queries=1,
                pros=["Single query", "Fast for small collections"],
                cons=["Memory overhead", "Cartesian product"],
                use_when="Always need related data, small collections",
            )
        )

        start = time.time()
        result = await self.session.execute(
            select(Author).options(selectinload(Author.books))
        )
        authors = result.scalars().all()
        for author in authors:
            _ = [b.title for b in author.books]
        results.append(
            PerformanceMetric(
                strategy="Selectin Loading",
                time_ms=round((time.time() - start) * 1000, 2),
                queries=2,
                pros=["No cartesian product", "Efficient for large collections"],
                cons=["2 queries", "Slightly more complex"],
                use_when="Large collections, one-to-many relationships",
            )
        )

        return ComparisonResponse(
            comparison=results,
            recommendation="Use selectinload for collections, joinedload for single relationships",
        )

    async def get_authors_eager(self) -> StrategyResponse:
        start_time = time.time()

        # Joined load
        result = await self.session.execute(
            select(Author).options(joinedload(Author.books))
        )
        authors = result.unique().scalars().all()

        authors_data = []
        for author in authors:
            authors_data.append(
                {
                    "id": author.id,
                    "name": author.name,
                    "email": author.email,
                    "books": [{"id": b.id, "title": b.title} for b in author.books],
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="EAGER LOADING (joinedload)",
            description="Loads all data in single JOIN query",
            authors_count=len(authors_data),
            total_books_loaded=sum(len(a["books"]) for a in authors_data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="1 query (JOIN)",
            data=authors_data,
        )

    async def get_authors_selectin(self) -> StrategyResponse:
        start_time = time.time()

        # Selectin load
        result = await self.session.execute(
            select(Author).options(selectinload(Author.books))
        )
        authors = result.scalars().all()

        authors_data = []
        for author in authors:
            authors_data.append(
                {
                    "id": author.id,
                    "name": author.name,
                    "email": author.email,
                    "books": [{"id": b.id, "title": b.title} for b in author.books],
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="SELECT IN LOADING (selectinload)",
            description="Uses WHERE IN clause for batch loading",
            authors_count=len(authors_data),
            total_books_loaded=sum(len(a["books"]) for a in authors_data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="2 queries (1 for authors, 1 batch for books)",
            data=authors_data,
        )

    async def get_publishers(self) -> StrategyResponse:
        start_time = time.time()

        # Model-configured eager load
        result = await self.session.execute(select(Publisher))
        publishers = result.scalars().all()

        data = []
        for pub in publishers:
            data.append(
                {
                    "id": pub.id,
                    "name": pub.name,
                    "books_count": len(pub.books),
                    "books": [{"id": b.id, "title": b.title} for b in pub.books],
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="DEFAULT EAGER (Model Configuration)",
            description="Relationship defined with lazy='joined'",
            data=data,
            execution_time_ms=round(execution_time, 2),
            expected_queries="1 query with JOIN",
        )

    async def get_books_n_plus_one(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(select(Book))
        books = result.scalars().all()

        data = []
        for book in books:
            data.append(
                {
                    "id": book.id,
                    "title": book.title,
                    "author_name": book.author.name,  # N query
                    "reviews_count": len(book.reviews),  # N query
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="N+1 PROBLEM (Multiple lazy loads)",
            description="Demonstrates worst-case scenario with multiple lazy relationships",
            books_count=len(data),
            execution_time_ms=round(execution_time, 2),
            expected_queries=f"{len(data) * 2 + 1} queries",
            warning="This is what you want to avoid!",
            data=data,
        )

    async def get_books_fixed(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(
            select(Book).options(
                joinedload(Book.author),
                selectinload(Book.reviews),
            )
        )
        books = result.unique().scalars().all()

        data = []
        for book in books:
            data.append(
                {
                    "id": book.id,
                    "title": book.title,
                    "author_name": book.author.name,
                    "reviews_count": len(book.reviews),
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="FIXED N+1 (joinedload + selectinload)",
            description="Uses combined loading strategies",
            books_count=len(data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="2 queries (1 with joins, 1 batch)",
            improvement="Dramatic reduction in query count",
            data=data,
        )

    async def get_customers_nested(self) -> StrategyResponse:
        start_time = time.time()

        result = await self.session.execute(
            select(Customer).options(
                selectinload(Customer.orders).selectinload(Order.items)
            )
        )
        customers = result.scalars().all()

        data = []
        for customer in customers:
            orders_data = []
            for order in customer.orders:
                items_data = []
                for item in order.items:
                    items_data.append(
                        {
                            "id": item.id,
                            "quantity": item.quantity,
                            "book_id": item.book_id,
                        }
                    )
                orders_data.append(
                    {
                        "id": order.id,
                        "total": order.total_amount,
                        "items": items_data,
                    }
                )

            data.append(
                {
                    "id": customer.id,
                    "name": customer.name,
                    "orders_count": len(orders_data),
                    "orders": orders_data,
                }
            )

        execution_time = (time.time() - start_time) * 1000

        return StrategyResponse(
            strategy="NESTED EAGER LOADING",
            description="Chains selectinload for deep relationships",
            customers_count=len(data),
            execution_time_ms=round(execution_time, 2),
            expected_queries="3 queries (customers, orders, items)",
            note="Book uses lazy='raise' - will error if accessed",
            data=data,
        )

    async def compare_performance(self) -> ComparisonResponse:
        results = []

        # 1. Lazy
        start = time.time()
        result = await self.session.execute(select(Author))
        authors = result.scalars().all()
        for author in authors:
            _ = [b.title for b in author.books]
        results.append(
            PerformanceMetric(
                strategy="Lazy Loading",
                time_ms=round((time.time() - start) * 1000, 2),
                queries=len(authors) + 1,
                pros=["Memory efficient", "Fast initial load"],
                cons=["N+1 problem", "Multiple round trips"],
                use_when="You don't need related data",
            )
        )

        # 2. Eager Joined
        start = time.time()
        result = await self.session.execute(
            select(Author).options(joinedload(Author.books))
        )
        authors = result.unique().scalars().all()
        for author in authors:
            _ = [b.title for b in author.books]
        results.append(
            PerformanceMetric(
                strategy="Eager (joinedload)",
                time_ms=round((time.time() - start) * 1000, 2),
                queries=1,
                pros=["Single query", "Fast for small collections"],
                cons=["Memory overhead", "Cartesian product"],
                use_when="Always need related data, small collections",
            )
        )

        # 3. Selectin
        start = time.time()
        result = await self.session.execute(
            select(Author).options(selectinload(Author.books))
        )
        authors = result.scalars().all()
        for author in authors:
            _ = [b.title for b in author.books]
        results.append(
            PerformanceMetric(
                strategy="Selectin Loading",
                time_ms=round((time.time() - start) * 1000, 2),
                queries=2,
                pros=["No cartesian product", "Efficient for large collections"],
                cons=["2 queries", "Slightly more complex"],
                use_when="Large collections, one-to-many relationships",
            )
        )

        return ComparisonResponse(
            comparison=results,
            recommendation="Use selectinload for collections, joinedload for single relationships",
        )
