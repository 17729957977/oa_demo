"""Pytest 配置与共享 fixtures（Task 0）。"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security import create_access_token

MINIMAL_PUBLISHED_FLOW = {
    "nodes": [
        {
            "key": "step1",
            "type": "approval",
            "name": "审批",
            "approval_mode": "or",
            "approver_type": "fixed",
            "approver_user_ids": [2],
            "reject_policy": {"default": "applicant"},
        },
    ],
    "edges": [],
}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_header():
    # seed 后首个用户 id 为 1，与受保护路由的 get_current_user 一致
    token = create_access_token("1")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def published_template_id(client, auth_header) -> int:
    """已发布、单节点审批人 user02 的模板（种子不再预置演示模板，由测试自建）。"""
    r = client.post(
        "/api/templates",
        headers=auth_header,
        json={
            "name": "测试用已发布模板",
            "description": "",
            "form_schema": [
                {"key": "task_desc", "label": "说明", "type": "textarea", "required": False},
            ],
            "flow_json": MINIMAL_PUBLISHED_FLOW,
            "is_published": True,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]
