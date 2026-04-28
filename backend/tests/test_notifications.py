"""Task 5：通知模块 API。"""

from datetime import datetime
from typing import Optional

import pytest

from app.database import SessionLocal
from app.models import Notification
from app.security import create_access_token


def _auth(uid: int):
    return {"Authorization": f"Bearer {create_access_token(str(uid))}"}


@pytest.fixture
def db_notifications_user1():
    """为 user_id=1 插入未读/已读通知；依赖 seed 后 demo 用户 id=1。"""
    db = SessionLocal()
    created_ids: list[int] = []
    try:
        n1 = Notification(
            user_id=1,
            type="approval_pending",
            instance_id=None,
            is_read=False,
            created_at=datetime.utcnow(),
        )
        n2 = Notification(
            user_id=1,
            type="approval_done",
            instance_id=None,
            is_read=False,
            created_at=datetime.utcnow(),
        )
        n3 = Notification(
            user_id=1,
            type="system",
            instance_id=None,
            is_read=True,
            created_at=datetime.utcnow(),
            read_at=datetime.utcnow(),
        )
        db.add_all([n1, n2, n3])
        db.commit()
        for n in (n1, n2, n3):
            db.refresh(n)
            created_ids.append(n.id)
        yield {
            "unread_ids": [n1.id, n2.id],
            "read_id": n3.id,
            "all_ids": list(created_ids),
        }
    finally:
        if created_ids:
            db.query(Notification).filter(Notification.id.in_(created_ids)).delete(
                synchronize_session=False
            )
            db.commit()
        db.close()


def test_unread_count_returns_count_field(client, db_notifications_user1):
    r = client.get("/api/notifications/unread-count", headers=_auth(1))
    assert r.status_code == 200
    body = r.json()
    assert "count" in body
    assert body["count"] == 2


def test_list_returns_current_user_notifications_only(client, db_notifications_user1):
    db = SessionLocal()
    oid: Optional[int] = None
    try:
        other = Notification(
            user_id=2,
            type="other",
            instance_id=None,
            is_read=False,
            created_at=datetime.utcnow(),
        )
        db.add(other)
        db.commit()
        db.refresh(other)
        oid = other.id

        r = client.get("/api/notifications", headers=_auth(1))
        assert r.status_code == 200
        items = r.json()
        assert isinstance(items, list)
        ids = {x["id"] for x in items}
        assert ids == set(db_notifications_user1["all_ids"])
        assert oid not in ids
    finally:
        if oid is not None:
            db.query(Notification).filter(Notification.id == oid).delete()
            db.commit()
        db.close()


def test_read_marks_notification_read(client, db_notifications_user1):
    nid = db_notifications_user1["unread_ids"][0]
    r = client.post(f"/api/notifications/{nid}/read", headers=_auth(1))
    assert r.status_code == 200
    out = r.json()
    assert out.get("is_read") is True
    assert out.get("read_at") is not None

    db = SessionLocal()
    try:
        n = db.get(Notification, nid)
        assert n is not None
        assert n.is_read is True
        assert n.read_at is not None
    finally:
        db.close()

    r2 = client.get("/api/notifications/unread-count", headers=_auth(1))
    assert r2.json()["count"] == 1
