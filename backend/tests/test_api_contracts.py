"""Task 9：auth / template / audit 契约测试（先测后改）。"""

import pytest

from app.security import create_access_token


@pytest.fixture
def employee_header():
    """非管理员（seed 中 user02，id=2）。"""
    token = create_access_token("2")
    return {"Authorization": f"Bearer {token}"}


def test_auth_refresh_logout_contract(client, auth_header):
    r_refresh = client.post("/api/auth/refresh", headers=auth_header)
    assert r_refresh.status_code == 200
    body = r_refresh.json()
    assert "access_token" in body
    assert body.get("token_type") == "bearer"

    r_logout = client.post("/api/auth/logout", headers=auth_header)
    assert r_logout.status_code == 200


def test_audit_logs_role_boundary_employee_cross_operator_forbidden(client, employee_header):
    resp = client.get("/api/audit-logs?operator_id=999999", headers=employee_header)
    assert resp.status_code == 403


def test_address_book_matches_canonical_departments(client, auth_header):
    r = client.get("/api/meta/address-book", headers=auth_header)
    assert r.status_code == 200
    body = r.json()
    assert "departments" in body
    depts = body["departments"]
    assert len(depts) == 8
    names = [d["name"] for d in depts]
    assert names[0] == "总经办"
    assert all("members" in d and len(d["members"]) >= 5 for d in depts)


def test_template_list_excludes_legacy_demo_flow_names(client, auth_header):
    """种子不再预置「宝中 技术*」演示流程；列表中不应再出现这些名称。"""
    from app.seed import LEGACY_DEMO_TEMPLATE_NAMES

    r = client.get("/api/templates", headers=auth_header)
    assert r.status_code == 200
    names = {t["name"] for t in r.json()}
    for legacy in LEGACY_DEMO_TEMPLATE_NAMES:
        assert legacy not in names


def test_template_delete_admin_cascade(client, auth_header):
    r = client.post(
        "/api/templates",
        headers=auth_header,
        json={
            "name": "待删除契约模板",
            "description": "",
            "form_schema": [{"key": "x", "label": "x", "type": "text", "required": False}],
            "flow_json": {
                "nodes": [
                    {
                        "key": "s1",
                        "type": "approval",
                        "name": "审",
                        "approval_mode": "or",
                        "approver_type": "fixed",
                        "approver_user_ids": [2],
                        "reject_policy": {"default": "applicant"},
                    }
                ],
                "edges": [],
            },
            "is_published": False,
        },
    )
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r_del = client.delete(f"/api/templates/{tid}", headers=auth_header)
    assert r_del.status_code == 204
    assert r_del.content == b""
    r_get = client.get(f"/api/templates/{tid}", headers=auth_header)
    assert r_get.status_code == 404


def test_template_delete_forbidden_for_employee(client, employee_header, published_template_id):
    r = client.delete(f"/api/templates/{published_template_id}", headers=employee_header)
    assert r.status_code == 403


def test_template_list_and_detail_after_create(client, auth_header, published_template_id):
    tid = published_template_id
    r_list = client.get("/api/templates", headers=auth_header)
    assert r_list.status_code == 200
    items = r_list.json()
    assert any(x["id"] == tid for x in items)
    r_one = client.get(f"/api/templates/{tid}", headers=auth_header)
    assert r_one.status_code == 200
    one = r_one.json()
    from_list = next(x for x in items if x["id"] == tid)
    assert one["name"] == from_list["name"]
    assert one["form_schema"] == from_list["form_schema"]
    assert one["flow_json"] == from_list["flow_json"]


_AUDIT_LOG_EXTRA_KEYS = frozenset(
    {
        "trace_id",
        "before_status",
        "after_status",
        "operator_role",
        "ip",
        "user_agent",
        "payload_snapshot",
    }
)


def test_create_instance_assigns_unique_instance_sn(client, auth_header, published_template_id):
    tid = published_template_id
    base = {"template_id": tid, "form_data": {}, "submit": False}
    r1 = client.post("/api/instances", headers=auth_header, json={**base, "title": "sn-a"})
    r2 = client.post("/api/instances", headers=auth_header, json={**base, "title": "sn-b"})
    assert r1.status_code == 200 and r2.status_code == 200
    b1, b2 = r1.json(), r2.json()
    assert b1["instance_sn"].startswith("SP") and len(b1["instance_sn"]) >= 12
    assert b1["instance_sn"] != b2["instance_sn"]


def test_audit_log_list_includes_audit_envelope_fields(client, auth_header, published_template_id):
    tid = published_template_id
    cr = client.post(
        "/api/instances",
        headers=auth_header,
        json={"template_id": tid, "title": "audit-contract", "form_data": {}, "submit": False},
    )
    assert cr.status_code == 200
    r_logs = client.get("/api/audit-logs", headers=auth_header)
    assert r_logs.status_code == 200
    rows = r_logs.json()
    assert rows
    row = rows[0]
    assert _AUDIT_LOG_EXTRA_KEYS.issubset(row.keys())


def test_unknown_route_returns_unified_error_envelope(client):
    r = client.get("/api/route-that-does-not-exist-task11")
    assert r.status_code == 404
    body = r.json()
    assert set(body.keys()) == {"code", "message", "request_id"}
    assert isinstance(body["code"], int)
    assert isinstance(body["message"], str)
    assert isinstance(body["request_id"], str) and body["request_id"]


def test_http_exception_returns_unified_error_envelope(client, employee_header):
    r = client.get("/api/audit-logs?operator_id=999999", headers=employee_header)
    assert r.status_code == 403
    body = r.json()
    assert set(body.keys()) == {"code", "message", "request_id"}
    assert body["code"] == 403
    assert isinstance(body["message"], str)
    assert body["request_id"]
