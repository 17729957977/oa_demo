from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Notification, User

router = APIRouter()


def _notification_to_dict(n: Notification) -> Dict[str, Any]:
    return {
        "id": n.id,
        "user_id": n.user_id,
        "type": n.type,
        "instance_id": n.instance_id,
        "is_read": n.is_read,
        "created_at": n.created_at,
        "read_at": n.read_at,
    }


@router.get("/unread-count")
def unread_count(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, int]:
    q = select(func.count()).select_from(Notification).where(
        Notification.user_id == user.id,
        Notification.is_read.is_(False),
    )
    n = db.execute(q).scalar_one()
    return {"count": int(n)}


@router.get("")
def list_notifications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    q = (
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
    )
    rows = db.scalars(q).all()
    return [_notification_to_dict(x) for x in rows]


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    n = db.get(Notification, notification_id)
    if n is None or n.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="通知不存在")
    if not n.is_read:
        n.is_read = True
        n.read_at = datetime.utcnow()
        db.add(n)
        db.commit()
        db.refresh(n)
    return _notification_to_dict(n)
