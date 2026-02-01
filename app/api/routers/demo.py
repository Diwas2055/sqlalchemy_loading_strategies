from fastapi import APIRouter
from app.api.dependencies import SessionDep, SessionWriteDep
from app.services.loading_service import LoadingService
from app.schemas.responses import StrategyResponse, ComparisonResponse, AuthorBase
from app.schemas.requests import AuthorCreate

router = APIRouter()


@APIRouter(tags=["demo"])
@router.post("/authors", response_model=AuthorBase)
async def create_author(author: AuthorCreate, session: SessionWriteDep):
    """
    WRITE DATABASE DEMO - Creates an author.

    Uses SessionWriteDep to ensure connection to Primary DB.
    """
    service = LoadingService(session)
    return await service.create_author(author)


@router.get("/authors/lazy", response_model=StrategyResponse)
async def get_authors_lazy(session: SessionDep):
    """
    LAZY LOADING EXAMPLE - Demonstrates N+1 Problem.
    """
    service = LoadingService(session)
    return await service.get_authors_lazy()


@router.get("/authors/eager", response_model=StrategyResponse)
async def get_authors_eager(session: SessionDep):
    """
    EAGER LOADING EXAMPLE - Uses joinedload.
    """
    service = LoadingService(session)
    return await service.get_authors_eager()


@router.get("/authors/selectin", response_model=StrategyResponse)
async def get_authors_selectin(session: SessionDep):
    """
    SELECT IN LOADING EXAMPLE - Uses selectinload.
    """
    service = LoadingService(session)
    return await service.get_authors_selectin()


@router.get("/publishers", response_model=StrategyResponse)
async def get_publishers(session: SessionDep):
    """
    DEFAULT EAGER LOADING EXAMPLE.
    """
    service = LoadingService(session)
    return await service.get_publishers()


@router.get("/books/n-plus-one", response_model=StrategyResponse)
async def get_books_n_plus_one(session: SessionDep):
    """
    N+1 PROBLEM DEMONSTRATION.
    """
    service = LoadingService(session)
    return await service.get_books_n_plus_one()


@router.get("/books/fixed", response_model=StrategyResponse)
async def get_books_fixed(session: SessionDep):
    """
    FIXED N+1 WITH EAGER LOADING.
    """
    service = LoadingService(session)
    return await service.get_books_fixed()


@router.get("/customers/orders", response_model=StrategyResponse)
async def get_customers_with_orders(session: SessionDep):
    """
    NESTED EAGER LOADING EXAMPLE.
    """
    service = LoadingService(session)
    return await service.get_customers_nested()


@router.get("/performance/compare", response_model=ComparisonResponse)
async def compare_strategies(session: SessionDep):
    """
    COMPARISON OF ALL LOADING STRATEGIES.
    """
    service = LoadingService(session)
    return await service.compare_performance()
