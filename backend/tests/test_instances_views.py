import uuid
from typing import Optional

import pytest

from app.security import create_access_token


def _idem(h: dict, key: Optional[str] = None) -> dict:
    return {**h, "Idempotency-Key": key or str(uuid.uuid4())}


@pytest.mark.parametrize("view", ["todo", "done", "created", "cc"])
def test_list_instances_each_view_returns_200(client, auth_header, view):
    """GET /api/instances：四个 view 均返回 200 且 body 为列表。"""
    resp = client.get(
        "/api/instances",
        params={
            "view": view,
            "page": 1,
            "page_size": 50,
            "sort": "updated_at_desc",
        },
        headers=auth_header,
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_instances_invalid_view_returns_400(client, auth_header):
    resp = client.get(
        "/api/instances",
        params={"view": "not_a_view", "sort": "updated_at_desc"},
        headers=auth_header,
    )
    assert resp.status_code == 400


def test_list_instances_invalid_sort_returns_400(client, auth_header):
    resp = client.get(
        "/api/instances",
        params={"view": "created", "sort": "created_at_desc"},
        headers=auth_header,
    )
    assert resp.status_code == 400


@pytest.mark.parametrize(
    "scope",
    ["my_created", "my_pending", "my_done", "cc_my"],
)
def test_list_instances_scope_maps_to_view_ok(client, auth_header, scope):
    resp = client.get(
        "/api/instances",
        params={"scope": scope, "sort": "updated_at_desc"},
        headers=auth_header,
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_instances_invalid_scope_returns_400(client, auth_header):
    resp = client.get(
        "/api/instances",
        params={"scope": "not_a_scope", "sort": "updated_at_desc"},
        headers=auth_header,
    )
    assert resp.status_code == 400


def test_list_instances_view_takes_precedence_over_scope(client, auth_header, published_template_id):
    """审批人同时传 view=created 与 scope=my_pending 时，应按「我发起」筛选（通常为空），而非待办。"""
    body = {
        "template_id": published_template_id,
        "title": "view 优先",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    approver_id = inst["tasks"][0]["assignee_id"]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(approver_id))}"}

    r1 = client.get(
        "/api/instances",
        params={"view": "created", "scope": "my_pending", "sort": "updated_at_desc"},
        headers=approver_headers,
    )
    assert r1.status_code == 200
    assert r1.json() == []


def test_list_instances_no_params_defaults_to_created(client, auth_header):
    r_default = client.get("/api/instances", params={"sort": "updated_at_desc"}, headers=auth_header)
    r_explicit = client.get(
        "/api/instances",
        params={"view": "created", "sort": "updated_at_desc"},
        headers=auth_header,
    )
    assert r_default.status_code == 200
    assert r_explicit.status_code == 200
    ids_default = [x["id"] for x in r_default.json()]
    ids_created = [x["id"] for x in r_explicit.json()]
    assert ids_default == ids_created


def test_test_harness_bootstrap(client, auth_header):
    resp = client.get("/api/auth/me", headers=auth_header)
    assert resp.status_code == 200
    assert resp.json()["username"] == "demo"


def test_assignee_override_editable_node_uses_form_data(client, auth_header):
    """assignee_editable 节点：form_data.__oa_node_assignees 覆盖首节点审批人。"""
    r_tpl = client.post(
        "/api/templates",
        headers=auth_header,
        json={
            "name": "可改审批人模板",
            "description": "",
            "form_schema": [
                {"key": "task_desc", "label": "说明", "type": "textarea", "required": False},
            ],
            "flow_json": {
                "nodes": [
                    {
                        "key": "step1",
                        "type": "approval",
                        "name": "审批",
                        "approval_mode": "or",
                        "approver_type": "fixed",
                        "approver_user_ids": [2],
                        "assignee_editable": True,
                        "reject_policy": {"default": "applicant"},
                    },
                ],
                "edges": [],
            },
            "is_published": True,
        },
    )
    assert r_tpl.status_code == 201, r_tpl.text
    tid = r_tpl.json()["id"]
    body = {
        "template_id": tid,
        "title": "覆盖审批人",
        "form_data": {
            "task_desc": "测",
            "__oa_node_assignees": {"step1": [3]},
        },
        "submit": True,
    }
    resp = client.post("/api/instances", json=body, headers=auth_header)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["tasks"]
    assert data["tasks"][0]["assignee_id"] == 3


def test_create_with_submit_instance_status_in_progress(client, auth_header, published_template_id):
    """一期：发起后 instance 为 in_progress（非 draft/pending）。"""
    body = {
        "template_id": published_template_id,
        "title": "状态机对齐",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    resp = client.post("/api/instances", json=body, headers=auth_header)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "in_progress"
    assert data["tasks"]
    assert data["tasks"][0]["status"] == "pending"


def test_approve_completes_task_with_status_approved_not_done(client, auth_header, published_template_id):
    """任务同意后终态为 approved，不再使用 done。"""
    body = {
        "template_id": published_template_id,
        "title": "审批终态",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    task_id = inst["tasks"][0]["id"]
    approver_id = inst["tasks"][0]["assignee_id"]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(approver_id))}"}

    r1 = client.post(
        f"/api/instances/tasks/{task_id}/approve",
        json={"comment": "ok"},
        headers=_idem(approver_headers),
    )
    assert r1.status_code == 200
    out = r1.json()
    done_task = next(t for t in out["tasks"] if t["id"] == task_id)
    assert done_task["status"] == "approved"
    assert done_task["status"] != "done"
    assert done_task["result"] == "approve"


def test_get_instance_forbidden_for_unrelated_user(client, auth_header, published_template_id):
    """非发起人、非任务处理人、非抄送人不得查看详情。"""
    body = {
        "template_id": published_template_id,
        "title": "可见性",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    instance_id = r0.json()["id"]
    # seed：demo=user1；模板1 首节点审批人、抄送均不含 user10
    stranger_headers = {"Authorization": f"Bearer {create_access_token('10')}"}
    r1 = client.get(f"/api/instances/{instance_id}", headers=stranger_headers)
    assert r1.status_code == 403


@pytest.mark.parametrize(
    "reject_json",
    [
        {},
        {"comment": ""},
        {"comment": "   \t"},
    ],
)
def test_reject_empty_or_whitespace_comment_returns_400(client, auth_header, published_template_id, reject_json):
    """驳回时 comment 为空或全空白须 400，且不得改变任务状态。"""
    body = {
        "template_id": published_template_id,
        "title": "驳回原因必填",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    task_id = inst["tasks"][0]["id"]
    approver_id = inst["tasks"][0]["assignee_id"]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(approver_id))}"}

    r1 = client.post(
        f"/api/instances/tasks/{task_id}/reject",
        json=reject_json,
        headers=_idem(approver_headers),
    )
    assert r1.status_code == 400
    assert r1.json()["message"] == "驳回原因必填"

    r2 = client.get(f"/api/instances/{inst['id']}", headers=auth_header)
    assert r2.status_code == 200
    task = next(t for t in r2.json()["tasks"] if t["id"] == task_id)
    assert task["status"] == "pending"


def test_reject_with_non_empty_comment_returns_200(client, auth_header, published_template_id):
    """驳回 comment 非空时正常结束为 rejected。"""
    body = {
        "template_id": published_template_id,
        "title": "驳回成功流",
        "form_data": {"title": "测", "task_desc": "说明"},
        "submit": True,
    }
    r0 = client.post("/api/instances", json=body, headers=auth_header)
    assert r0.status_code == 200
    inst = r0.json()
    task_id = inst["tasks"][0]["id"]
    approver_id = inst["tasks"][0]["assignee_id"]
    approver_headers = {"Authorization": f"Bearer {create_access_token(str(approver_id))}"}

    r1 = client.post(
        f"/api/instances/tasks/{task_id}/reject",
        json={"comment": "材料不齐，请补充", "target": "end"},
        headers=_idem(approver_headers),
    )
    assert r1.status_code == 200
    out = r1.json()
    assert out["status"] == "rejected"
    done_task = next(t for t in out["tasks"] if t["id"] == task_id)
    assert done_task["status"] == "rejected"
    assert done_task["result"] == "reject"
