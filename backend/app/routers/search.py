from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.services.search_service import SearchService

router = APIRouter()
search_service = SearchService()


@router.get("/")
def search(
    q: str = Query(..., min_length=1, max_length=100, description="Search term"),
    type: Literal["all", "festivals", "users", "shortfilms"] = Query("all", description="Filter by type"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = search_service.search_all(db, q, type)
    total = len(results["festivals"]) + len(results["users"]) + len(results["shortfilms"])
    return {"query": q, "total": total, "results": results}
