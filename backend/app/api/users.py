from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.auth import UserBrief

router = APIRouter()


@router.get("", response_model=List[UserBrief])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
    q: Optional[str] = Query(None, description="按姓名或用户名模糊搜索"),
    skip: int = 0,
    limit: int = 100,
):
    query = db.query(User).filter(User.is_active.is_(True))
    if q:
        like = f"%{q}%"
        query = query.filter((User.name.ilike(like)) | (User.username.ilike(like)))
    rows = query.order_by(User.id).offset(skip).limit(limit).all()
    return [UserBrief.model_validate(u) for u in rows]
