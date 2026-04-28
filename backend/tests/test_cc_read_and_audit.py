"""Task 4：抄送已读 POST /cc-read 与 cc_notify 审计。"""

import uuid
from typing import Optional

import pytest

from app.security import create_access_token

CC_DEMO_FLOW = {
    "nodes": [
        {
            "key": "leader",
            "type": "approval",
            "name": "主管",
            "approval_mode": "or",
            "approver_type": "fixed",
            "approver_user_ids": [2],
            "reject_policy": {"default": "applicant"},
        },
        {
            "key": "hr",
            "type": "approval",
            "name": "人事",
            "approval_mode": "or",
            "approver_type": "fixed",
            "approver_user_ids": [3],
            "reject_policy": {"default": "applicant"},
        },
        {
            "key": "cc_node",
            "type": "cc",
            "name": "抄送",
            "cc_user_ids": [2, 4],
        },
    ],
    "edges": [],
}


def _auth(uid: int):
    return {"Authorization": f"Bearer {create_access_token(str(uid))}"}


def _idem_auth(uid: int, key: Optional[str] = None) -> dict:
    return {**_auth(uid), "Idempotency-Key": key or str(uuid.uuid4())}


@pytest.fixture
def instance_through_cc_node(client, auth_header):
    """两审批节点后接抄送节点；抄送给 user02、user04（与种子用户 id 对齐）。"""
    r_tpl = client.post(
        "/api/templates",
        headers=auth_header,
        json={
            "name": "抄送审计测模板",
            "description": "",
            "form_schema": [{"key": "task_desc", "label": "说明", "type": "textarea", "required": False}],
            "flow_json": CC_DEMO_FLOW,
            "is_published": True,
        },
    )
    assert r_tpl.status_code == 201, r_tpl.text
    tid = r_tpl.json()["id"]
    body = {
        "template_id": tid,
        "title": "抄送审计流",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    leader_task = inst["tasks"][0]
    leader_uid = leader_task["assignee_id"]
    r1 = client.post(
        f"/api/instances/tasks/{leader_task['id']}/approve",
        json={"comment": "ok"},
        headers=_idem_auth(leader_uid),
    )
    assert r1.status_code == 200
    inst1 = r1.json()
    hr_task = next(t for t in inst1["tasks"] if t["status"] == "pending")
    hr_uid = hr_task["assignee_id"]
    r2 = client.post(
        f"/api/instances/tasks/{hr_task['id']}/approve",
        json={"comment": "ok"},
        headers=_idem_auth(hr_uid),
    )
    assert r2.status_code == 200
    return r2.json()


def test_cc_user_cc_read_success_and_log_contains_cc_read(client, instance_through_cc_node):
    inst = instance_through_cc_node
    instance_id = inst["id"]
    cc_uids = {c["user_id"] for c in inst["cc_records"]}
    assert len(cc_uids) >= 1
    cc_uid = next(iter(cc_uids))

    r = client.post(f"/api/instances/{instance_id}/cc-read", headers=_auth(cc_uid))
    assert r.status_code == 200
    out = r.json()
    assert any(log["action"] == "cc_read" for log in out["logs"])
    my_cc = [c for c in out["cc_records"] if c["user_id"] == cc_uid]
    assert my_cc
    assert all(c.get("read_at") is not None for c in my_cc)


def test_cc_read_idempotent_no_duplicate_logs(client, instance_through_cc_node):
    inst = instance_through_cc_node
    instance_id = inst["id"]
    cc_uid = next(c["user_id"] for c in inst["cc_records"])

    r1 = client.post(f"/api/instances/{instance_id}/cc-read", headers=_auth(cc_uid))
    assert r1.status_code == 200
    n1 = sum(1 for log in r1.json()["logs"] if log["action"] == "cc_read")

    r2 = client.post(f"/api/instances/{instance_id}/cc-read", headers=_auth(cc_uid))
    assert r2.status_code == 200
    n2 = sum(1 for log in r2.json()["logs"] if log["action"] == "cc_read")

    assert n1 == 1
    assert n2 == n1


def test_non_cc_user_cc_read_returns_403(client, instance_through_cc_node):
    inst = instance_through_cc_node
    instance_id = inst["id"]
    r = client.post(f"/api/instances/{instance_id}/cc-read", headers=_auth(10))
    assert r.status_code == 403


def test_instance_detail_logs_contain_cc_notify_after_cc_node(client, instance_through_cc_node, auth_header):
    inst = instance_through_cc_node
    instance_id = inst["id"]
    r = client.get(f"/api/instances/{instance_id}", headers=auth_header)
    assert r.status_code == 200
    data = r.json()
    assert any(log["action"] == "cc_notify" for log in data["logs"])
