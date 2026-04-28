"""发起人撤回：POST /api/instances/{id}/withdraw（Task 3）。"""

import uuid
from typing import Optional

from app.security import create_access_token

SERIAL_FIRST_NODE_FLOW = {
    "nodes": [
        {
            "key": "dept_admin",
            "type": "approval",
            "name": "部门行政",
            "approval_mode": "serial",
            "approver_type": "fixed",
            "approver_user_ids": [2, 3],
            "reject_policy": {"default": "applicant"},
        },
        {
            "key": "step2",
            "type": "approval",
            "name": "第二步",
            "approval_mode": "or",
            "approver_type": "fixed",
            "approver_user_ids": [2],
            "reject_policy": {"default": "applicant"},
        },
    ],
    "edges": [],
}


def _idem(h: dict, key: Optional[str] = None) -> dict:
    return {**h, "Idempotency-Key": key or str(uuid.uuid4())}


def test_initiator_withdraw_success(client, auth_header, published_template_id):
    body = {
        "template_id": published_template_id,
        "title": "撤回成功",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    instance_id = inst["id"]
    assert inst["status"] == "in_progress"
    assert any(t["status"] == "pending" for t in inst["tasks"])

    r1 = client.post(f"/api/instances/{instance_id}/withdraw", headers=_idem(auth_header))
    assert r1.status_code == 200
    out = r1.json()
    assert out["status"] == "withdrawn"
    assert not any(t["status"] == "pending" for t in out["tasks"])
    assert all(t["status"] == "withdrawn" for t in out["tasks"])
    withdraw_logs = [lg for lg in out["logs"] if lg["action"] == "withdraw"]
    assert withdraw_logs
    assert withdraw_logs[-1]["actor_id"] == 1


def test_non_initiator_withdraw_forbidden(client, auth_header, published_template_id):
    body = {
        "template_id": published_template_id,
        "title": "非发起人撤回",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    approver_id = inst["tasks"][0]["assignee_id"]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(approver_id))}"}

    r1 = client.post(f"/api/instances/{inst['id']}/withdraw", headers=_idem(approver_headers))
    assert r1.status_code == 403


def test_withdraw_fails_after_task_processed(client, auth_header):
    """当前节点已有审批等已处理任务时不可撤回（串签：第一人已同意、仍待第二人）。"""
    r_tpl = client.post(
        "/api/templates",
        headers=auth_header,
        json={
            "name": "串签撤回测模板",
            "description": "",
            "form_schema": [{"key": "task_desc", "label": "说明", "type": "textarea", "required": False}],
            "flow_json": SERIAL_FIRST_NODE_FLOW,
            "is_published": True,
        },
    )
    assert r_tpl.status_code == 201, r_tpl.text
    tid = r_tpl.json()["id"]
    body = {
        "template_id": tid,
        "title": "已处理后不可撤回",
        "form_data": {"title": "报销测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    t0 = inst["tasks"][0]
    r1 = client.post(
        f"/api/instances/tasks/{t0['id']}/approve",
        json={"comment": "ok"},
        headers=_idem({"Authorization": f"Bearer {create_access_token(str(t0['assignee_id']))}"}),
    )
    assert r1.status_code == 200
    inst2 = r1.json()
    assert inst2["current_node_key"] == "dept_admin"
    assert any(t["node_key"] == "dept_admin" and t["status"] == "approved" for t in inst2["tasks"])
    assert any(t["node_key"] == "dept_admin" and t["status"] == "pending" for t in inst2["tasks"])

    r_wd = client.post(f"/api/instances/{inst['id']}/withdraw", headers=_idem(auth_header))
    assert r_wd.status_code == 400
