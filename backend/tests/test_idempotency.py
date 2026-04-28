"""幂等键：审批与撤回（Task 6）。"""

import uuid
from datetime import datetime, timedelta

from app.database import SessionLocal
from app.models import ApprovalIdempotencyRecord
from app.security import create_access_token

IDEM_HEADER = "Idempotency-Key"


def _idem_headers(auth: dict, key: str) -> dict:
    return {**auth, IDEM_HEADER: key}


def test_duplicate_approve_same_key_same_body_and_no_duplicate_logs(client, auth_header, published_template_id):
    body = {
        "template_id": published_template_id,
        "title": "幂等审批",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    task = inst["tasks"][0]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(task['assignee_id']))}"}
    key = str(uuid.uuid4())
    h = _idem_headers(approver_headers, key)
    r1 = client.post(
        f"/api/instances/tasks/{task['id']}/approve",
        json={"comment": "ok"},
        headers=h,
    )
    assert r1.status_code == 200
    d1 = r1.json()
    approve_logs = [lg for lg in d1["logs"] if lg["action"] == "approve"]
    assert len(approve_logs) == 1

    r2 = client.post(
        f"/api/instances/tasks/{task['id']}/approve",
        json={"comment": "ok"},
        headers=h,
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2 == d1
    approve_logs2 = [lg for lg in d2["logs"] if lg["action"] == "approve"]
    assert len(approve_logs2) == 1


def test_reject_replay_same_key_empty_comment_returns_first_success(client, auth_header, published_template_id):
    """同 key 重放优先于 comment 校验：首次驳回成功后，再次同 key 且 comment 空仍 200 且体与首次一致。"""
    body = {
        "template_id": published_template_id,
        "title": "驳回幂等重放",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    task = inst["tasks"][0]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(task['assignee_id']))}"}
    key = str(uuid.uuid4())
    h = _idem_headers(approver_headers, key)
    r1 = client.post(
        f"/api/instances/tasks/{task['id']}/reject",
        json={"comment": "材料不齐", "target": "end"},
        headers=h,
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["status"] == "rejected"

    r2 = client.post(
        f"/api/instances/tasks/{task['id']}/reject",
        json={},
        headers=h,
    )
    assert r2.status_code == 200
    assert r2.json() == d1


def test_expired_idempotency_record_does_not_replay_approve(client, auth_header, published_template_id):
    """created_at 超过 24h 的幂等记录不再命中，再次同 key 会走业务（已办任务 -> 400）。"""
    body = {
        "template_id": published_template_id,
        "title": "过期幂等",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    task = inst["tasks"][0]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(task['assignee_id']))}"}
    key = str(uuid.uuid4())
    h = _idem_headers(approver_headers, key)
    r1 = client.post(
        f"/api/instances/tasks/{task['id']}/approve",
        json={"comment": "ok"},
        headers=h,
    )
    assert r1.status_code == 200

    db = SessionLocal()
    try:
        rec = (
            db.query(ApprovalIdempotencyRecord)
            .filter(ApprovalIdempotencyRecord.idempotency_key == key)
            .one()
        )
        rec.created_at = datetime.utcnow() - timedelta(hours=25)
        db.commit()
    finally:
        db.close()

    r2 = client.post(
        f"/api/instances/tasks/{task['id']}/approve",
        json={"comment": "ok"},
        headers=h,
    )
    assert r2.status_code == 400
    assert "task already done" in str(r2.json().get("message", "")).lower()


def test_withdraw_without_idempotency_key_returns_400(client, auth_header, published_template_id):
    body = {
        "template_id": published_template_id,
        "title": "缺 key 撤回",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    instance_id = r0.json()["id"]
    r1 = client.post(f"/api/instances/{instance_id}/withdraw", headers=auth_header)
    assert r1.status_code == 400
