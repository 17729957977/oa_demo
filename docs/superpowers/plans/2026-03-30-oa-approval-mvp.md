# OA Approval MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 1 个月内交付“仅审批 OA”的可用 MVP，优先满足审计可追溯与责任清晰。  
**Architecture:** 复用现有 FastAPI + Vue 结构，采用单体后端与分层 API；通过最小增量扩展模型、接口和页面，先打通“提交-审批-抄送-审计-通知”。  
**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, Pytest, Vue 3, Pinia, TypeScript, Axios

---

## File Structure Map

### Backend files

- Modify: `backend/app/models/approval.py`（状态枚举、抄送已读、通知表）
- Modify: `backend/app/schemas/instance.py`（列表视图参数、动作与回执 schema）
- Modify: `backend/app/schemas/template.py`（模板 schema 校验）
- Modify: `backend/app/api/instances.py`（统一 view 参数、撤回、cc 已读）
- Modify: `backend/app/api/templates.py`（模板列表/详情契约稳定）
- Modify: `backend/app/api/auth.py`（登录/刷新/登出契约补齐）
- Create: `backend/app/api/notifications.py`（通知接口）
- Modify: `backend/app/api/__init__.py`（路由挂载）
- Modify: `backend/app/services/workflow_engine.py`（撤回、抄送节点、审计动作）
- Create: `backend/app/services/idempotency.py`（幂等键记录）
- Create: `backend/tests/conftest.py`（测试客户端、鉴权、基础 fixture）
- Create: `backend/tests/factories.py`（模板/实例/任务测试工厂）
- Create: `backend/tests/test_instances_views.py`
- Create: `backend/tests/test_instance_withdraw.py`
- Create: `backend/tests/test_cc_read_and_audit.py`
- Create: `backend/tests/test_notifications.py`
- Create: `backend/tests/test_idempotency.py`
- Create: `backend/tests/test_api_contracts.py`

### Frontend files

- Modify: `frontend/src/api/instances.ts`（view 参数、撤回、cc 已读）
- Modify: `frontend/src/api/templates.ts`（模板接口契约对齐）
- Create: `frontend/src/api/notifications.ts`
- Create: `frontend/src/api/audit.ts`
- Modify: `frontend/src/views/InstanceListView.vue`（四象限列表）
- Modify: `frontend/src/views/InstanceDetailView.vue`（抄送已读触发）
- Modify: `frontend/src/views/AppLayout.vue`（通知红点）
- Create: `frontend/src/views/AuditLogView.vue`
- Modify: `frontend/src/router/index.ts`
- Create: `frontend/src/stores/notifications.ts`
- Create: `frontend/src/types/notifications.ts`

### Docs

- Modify: `docs/superpowers/specs/2026-03-30-oa-approval-mvp-design.md`（仅在实施中发现偏差时最小修订）

---

### Task 0: Build backend test harness before feature TDD

**Files:**
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/factories.py`
- Test: `backend/tests/test_instances_views.py`

- [ ] **Step 1: Write a minimal smoke test that depends on fixtures**

```python
def test_test_harness_bootstrap(client, auth_header):
    resp = client.get("/health", headers=auth_header)
    assert resp.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend; pytest tests/test_instances_views.py::test_test_harness_bootstrap -v`  
Expected: FAIL with missing fixture errors (`client` / `auth_header`)

- [ ] **Step 3: Implement fixture harness**

```python
@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    return TestClient(app)
```

```python
@pytest.fixture
def auth_header(client):
    # create/login test user and return Authorization header
    ...
```

- [ ] **Step 4: Re-run test**

Run: `cd backend; pytest tests/test_instances_views.py::test_test_harness_bootstrap -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/tests/conftest.py backend/tests/factories.py backend/tests/test_instances_views.py
git commit -m "test: bootstrap backend fixtures for tdd workflow"
```

---

### Task 1: Align status machine across model, API and workflow engine

**Files:**
- Modify: `backend/app/models/approval.py`
- Modify: `backend/app/services/workflow_engine.py`
- Modify: `backend/app/api/instances.py`
- Test: `backend/tests/test_instances_views.py`

- [ ] **Step 1: Write the failing test**

```python
def test_instance_created_as_in_progress(client, auth_header, published_template_id):
    payload = {"template_id": published_template_id, "title": "请假申请", "form_data": {"days": 1}, "submit": True}
    resp = client.post("/api/instances", json=payload, headers=auth_header)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "in_progress"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend; pytest tests/test_instances_views.py::test_instance_created_as_in_progress -v`  
Expected: FAIL with status mismatch (`draft` vs `in_progress`)

- [ ] **Step 3: Write minimal implementation (all affected layers)**

```python
class InstanceStatus(str, enum.Enum):
    in_progress = "in_progress"
    approved = "approved"
    rejected = "rejected"
    withdrawn = "withdrawn"
```

```python
status: Mapped[str] = mapped_column(String(32), index=True, default=InstanceStatus.in_progress.value)
```

```python
# workflow_engine.py
instance.status = InstanceStatus.in_progress.value
```

```python
# task status migration
class TaskStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    withdrawn = "withdrawn"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend; pytest tests/test_instances_views.py::test_instance_created_as_in_progress -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/approval.py backend/app/services/workflow_engine.py backend/app/api/instances.py backend/tests/test_instances_views.py
git commit -m "feat: align status machine contract with approved spec"
```

---

### Task 2: Unify instance list views with `view` query parameter

**Files:**
- Modify: `backend/app/api/instances.py`
- Modify: `backend/app/schemas/instance.py`
- Test: `backend/tests/test_instances_views.py`

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("view", ["todo", "done", "created", "cc"])
def test_list_instances_supports_view(client, auth_header, view):
    resp = client.get(f"/api/instances?view={view}&page=1&page_size=20&sort=updated_at_desc", headers=auth_header)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
```

- [ ] **Step 2: Run tests to verify failure**

Run: `cd backend && pytest tests/test_instances_views.py -v`  
Expected: FAIL with unsupported query name/value

- [ ] **Step 3: Implement minimal API mapping**

```python
VIEW_TO_SCOPE = {
    "created": "my_created",
    "todo": "my_pending",
    "done": "my_done",
    "cc": "cc_my",
}
```

```python
view = Query("created")
sort = Query("updated_at_desc")
page = Query(1, ge=1)
page_size = Query(20, ge=1, le=200)
scope = VIEW_TO_SCOPE.get(view)
if not scope:
    raise HTTPException(status_code=400, detail="不支持的 view")
```

- [ ] **Step 4: Verify tests pass**

Run: `cd backend && pytest tests/test_instances_views.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/instances.py backend/app/schemas/instance.py backend/tests/test_instances_views.py
git commit -m "feat: support spec-compliant instance view query"
```

---

### Task 3: Implement applicant withdraw endpoint

**Files:**
- Modify: `backend/app/api/instances.py`
- Modify: `backend/app/services/workflow_engine.py`
- Test: `backend/tests/test_instance_withdraw.py`

- [ ] **Step 1: Write failing tests**

```python
def test_applicant_can_withdraw_pending_instance(client, applicant_header, instance_id):
    headers = {**applicant_header, "Idempotency-Key": "withdraw-001"}
    resp = client.post(f"/api/instances/{instance_id}/withdraw", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "withdrawn"
```

```python
def test_non_applicant_cannot_withdraw(client, other_header, instance_id):
    headers = {**other_header, "Idempotency-Key": "withdraw-002"}
    resp = client.post(f"/api/instances/{instance_id}/withdraw", headers=headers)
    assert resp.status_code == 403
```

```python
def test_cannot_withdraw_after_any_task_processed(client, applicant_header, processed_instance_id):
    headers = {**applicant_header, "Idempotency-Key": "withdraw-003"}
    resp = client.post(f"/api/instances/{processed_instance_id}/withdraw", headers=headers)
    assert resp.status_code == 400
```

- [ ] **Step 2: Run tests and confirm failure**

Run: `cd backend && pytest tests/test_instance_withdraw.py -v`  
Expected: FAIL with 404 route not found

- [ ] **Step 3: Add minimal endpoint + engine method**

```python
@router.post("/{instance_id}/withdraw", response_model=InstanceOut)
def withdraw_instance(instance_id: int, ...):
    ...
```

```python
def withdraw_instance(db: Session, inst: ApprovalInstance, actor_id: int):
    inst.status = InstanceStatus.withdrawn.value
```

- [ ] **Step 4: Run tests**

Run: `cd backend && pytest tests/test_instance_withdraw.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/instances.py backend/app/services/workflow_engine.py backend/tests/test_instance_withdraw.py
git commit -m "feat: add applicant-level withdraw flow"
```

---

### Task 3B: Enforce reject reason required

**Files:**
- Modify: `backend/app/schemas/instance.py`
- Modify: `backend/app/api/instances.py`
- Test: `backend/tests/test_instances_views.py`

- [ ] **Step 1: Write failing test**

```python
def test_reject_requires_comment(client, approver_header, task_id):
    payload = {"action": "reject", "comment": ""}
    resp = client.post(f"/api/tasks/{task_id}/actions", json=payload, headers=approver_header)
    assert resp.status_code == 400
```

- [ ] **Step 2: Run test and verify fail**

Run: `cd backend; pytest tests/test_instances_views.py::test_reject_requires_comment -v`  
Expected: FAIL with reject succeeds unexpectedly

- [ ] **Step 3: Implement validation**

```python
if payload.action == "reject" and not (payload.comment or "").strip():
    raise HTTPException(status_code=400, detail="驳回原因必填")
```

- [ ] **Step 4: Verify test pass**

Run: `cd backend; pytest tests/test_instances_views.py::test_reject_requires_comment -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/instance.py backend/app/api/instances.py backend/tests/test_instances_views.py
git commit -m "feat: enforce mandatory reject comment rule"
```

---

### Task 4: Add CC read receipt and audit action

**Files:**
- Modify: `backend/app/models/approval.py`
- Modify: `backend/app/api/instances.py`
- Modify: `backend/app/services/workflow_engine.py`
- Test: `backend/tests/test_cc_read_and_audit.py`

- [ ] **Step 1: Write failing test**

```python
def test_cc_read_writes_read_at_and_audit(client, cc_user_header, instance_id):
    resp = client.post(f"/api/instances/{instance_id}/cc-read", headers=cc_user_header)
    assert resp.status_code == 200
    data = resp.json()
    assert any(log["action"] == "cc_read" for log in data["logs"])
```

```python
def test_cc_node_writes_cc_notify_audit(client, applicant_header, instance_with_cc_node_id):
    detail = client.get(f"/api/instances/{instance_with_cc_node_id}", headers=applicant_header).json()
    assert any(log["action"] == "cc_notify" for log in detail["logs"])
```

- [ ] **Step 2: Run test to verify failure**

Run: `cd backend && pytest tests/test_cc_read_and_audit.py -v`  
Expected: FAIL with missing endpoint

- [ ] **Step 3: Minimal implementation**

```python
cc_row.read_at = datetime.utcnow()
db.add(ApprovalLog(instance_id=inst.id, actor_id=current.id, node_key=None, action="cc_read", comment=""))
```

```python
# workflow_engine.py
db.add(ApprovalLog(instance_id=instance.id, actor_id=actor_id, node_key=node_key, action="cc_notify", comment=""))
```

- [ ] **Step 4: Re-run test**

Run: `cd backend && pytest tests/test_cc_read_and_audit.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/approval.py backend/app/api/instances.py backend/tests/test_cc_read_and_audit.py
git commit -m "feat: support cc read receipt with audit trail"
```

---

### Task 5: Implement notify module and unread badge APIs

**Files:**
- Create: `backend/app/api/notifications.py`
- Modify: `backend/app/api/__init__.py`
- Modify: `backend/app/models/approval.py`
- Test: `backend/tests/test_notifications.py`

- [ ] **Step 1: Write failing tests**

```python
def test_get_unread_count(client, auth_header):
    resp = client.get("/api/notifications/unread-count", headers=auth_header)
    assert resp.status_code == 200
    assert "count" in resp.json()
```

- [ ] **Step 2: Run tests**

Run: `cd backend && pytest tests/test_notifications.py -v`  
Expected: FAIL with 404 for notification routes

- [ ] **Step 3: Create model + routes**

```python
class Notification(Base):
    __tablename__ = "notifications"
    ...
```

```python
@router.get("/unread-count")
def unread_count(...):
    return {"count": count}
```

- [ ] **Step 4: Verify tests pass**

Run: `cd backend && pytest tests/test_notifications.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/notifications.py backend/app/api/__init__.py backend/app/models/approval.py backend/tests/test_notifications.py
git commit -m "feat: add internal notification APIs for oa approvals"
```

---

### Task 6: Add idempotency guard for action endpoints

**Files:**
- Create: `backend/app/services/idempotency.py`
- Modify: `backend/app/api/instances.py`
- Test: `backend/tests/test_idempotency.py`

- [ ] **Step 1: Write failing test**

```python
def test_same_idempotency_key_returns_same_result(client, approver_header, task_id):
    headers = {**approver_header, "Idempotency-Key": "abc-001"}
    payload = {"action": "approve", "comment": "ok"}
    r1 = client.post(f"/api/tasks/{task_id}/actions", json=payload, headers=headers)
    r2 = client.post(f"/api/tasks/{task_id}/actions", json=payload, headers=headers)
    assert r1.status_code == 200 and r2.status_code == 200
```

```python
def test_withdraw_requires_idempotency_key(client, applicant_header, instance_id):
    resp = client.post(f"/api/instances/{instance_id}/withdraw", headers=applicant_header)
    assert resp.status_code == 400
```

- [ ] **Step 2: Run test**

Run: `cd backend && pytest tests/test_idempotency.py -v`  
Expected: FAIL due to duplicate processing behavior

- [ ] **Step 3: Implement minimal service and plug-in**

```python
def ensure_idempotent(db, actor_id, target_id, action_type, key):
    ...
```

- [ ] **Step 4: Re-run test**

Run: `cd backend && pytest tests/test_idempotency.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/idempotency.py backend/app/api/instances.py backend/tests/test_idempotency.py
git commit -m "feat: enforce idempotency for approval actions"
```

---

### Task 7: Align frontend API clients and list/detail behavior

**Files:**
- Modify: `frontend/src/api/instances.ts`
- Modify: `frontend/src/views/InstanceListView.vue`
- Modify: `frontend/src/views/InstanceDetailView.vue`
- Test: `frontend` smoke check via build

- [ ] **Step 1: Add failing unit-like check (if no test runner, use TS compile)**

Run: `cd frontend && npm run build`  
Expected: FAIL after introducing new API signatures and before adapting all call sites

- [ ] **Step 2: Implement minimal API alignments**

```ts
export function listInstances(view: "todo" | "done" | "created" | "cc") { ... }
export function withdrawInstance(id: number) { ... }
export function markCcRead(id: number) { ... }
export function actionTask(id: number, action: "approve" | "reject", comment: string) {
  return http.post(`/api/tasks/${id}/actions`, { action, comment }, { headers: { "Idempotency-Key": crypto.randomUUID() } })
}
```

- [ ] **Step 3: Wire list tabs and detail read receipt**

```ts
onMounted(() => {
  if (isCcView.value) markCcRead(instanceId.value)
})
```

- [ ] **Step 4: Verify build passes**

Run: `cd frontend && npm run build`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/api/instances.ts frontend/src/views/InstanceListView.vue frontend/src/views/InstanceDetailView.vue
git commit -m "feat: align frontend approval flows with spec contracts"
```

---

### Task 8: Add frontend notification store and layout badge

**Files:**
- Create: `frontend/src/api/notifications.ts`
- Create: `frontend/src/stores/notifications.ts`
- Create: `frontend/src/types/notifications.ts`
- Modify: `frontend/src/views/AppLayout.vue`
- Test: `frontend` build + manual smoke

- [ ] **Step 1: Add failing build expectation**

Run: `cd frontend && npm run build`  
Expected: FAIL while store and new imports are not implemented

- [ ] **Step 2: Implement notification API + store**

```ts
export const useNotificationStore = defineStore("notifications", {
  state: () => ({ unreadCount: 0 }),
})
```

- [ ] **Step 3: Add header badge polling**

```ts
setInterval(() => store.fetchUnreadCount(), 30000)
```

- [ ] **Step 4: Verify**

Run: `cd frontend && npm run build`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/src/api/notifications.ts frontend/src/stores/notifications.ts frontend/src/types/notifications.ts frontend/src/views/AppLayout.vue
git commit -m "feat: expose internal notification unread badge"
```

---

### Task 9: Close API contract gaps (auth/template/audit/notification)

**Files:**
- Modify: `backend/app/api/auth.py`
- Modify: `backend/app/api/templates.py`
- Modify: `backend/app/api/instances.py`
- Modify: `backend/app/api/notifications.py`
- Test: `backend/tests/test_api_contracts.py`

- [ ] **Step 1: Write failing contract tests**

```python
def test_auth_refresh_logout_contract(client, auth_header):
    assert client.post("/api/auth/refresh", headers=auth_header).status_code == 200
    assert client.post("/api/auth/logout", headers=auth_header).status_code == 200
```

```python
def test_audit_logs_role_boundary(client, employee_header):
    resp = client.get("/api/audit-logs?operator_id=999999", headers=employee_header)
    assert resp.status_code == 403
```

- [ ] **Step 2: Run tests to verify failures**

Run: `cd backend; pytest tests/test_api_contracts.py -v`  
Expected: FAIL for missing route/contract mismatch

- [ ] **Step 3: Implement minimal endpoints and boundaries**

```python
@router.get("/audit-logs")
def list_audit_logs(...):
    # admin sees all; employee sees only related records
    ...
```

```python
@router.get("")
def list_notifications(...):
    ...
```

```python
@router.post("/{notification_id}/read")
def mark_notification_read(...):
    ...
```

- [ ] **Step 4: Verify contract tests**

Run: `cd backend; pytest tests/test_api_contracts.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/auth.py backend/app/api/templates.py backend/app/api/instances.py backend/app/api/notifications.py backend/tests/test_api_contracts.py
git commit -m "feat: close mvp api contract gaps for auth audit and notifications"
```

---

### Task 10: End-to-end regression and acceptance checklist

**Files:**
- Modify: `docs/superpowers/specs/2026-03-30-oa-approval-mvp-design.md`（仅需记录实现偏差）
- Create: `docs/superpowers/plans/2026-03-30-oa-approval-mvp-acceptance.md`

**Precondition:** 本任务必须在 Task 11、Task 12、Task 13 完成后执行。

- [ ] **Step 1: Run backend tests**

Run: `cd backend && pytest -v`  
Expected: PASS

- [ ] **Step 2: Run frontend build**

Run: `cd frontend && npm run build`  
Expected: PASS

- [ ] **Step 3: Manual acceptance script**

Run checks:
- 登录后可查看四象限列表（todo/done/created/cc）
- 发起人可撤回未处理单据
- 抄送人打开详情触发 cc_read
- 通知红点与未读计数变化正确
- 审计检索权限符合管理员/员工边界
- 三个模板（请假/报销/采购）各至少跑通 1 条提交到完成链路

- [ ] **Step 4: Record evidence**

将验证结果写入 `docs/superpowers/plans/2026-03-30-oa-approval-mvp-acceptance.md`，记录命令输出摘要和失败修复说明。

- [ ] **Step 5: Commit**

```bash
git add docs/superpowers/plans/2026-03-30-oa-approval-mvp-acceptance.md docs/superpowers/specs/2026-03-30-oa-approval-mvp-design.md
git commit -m "chore: capture oa approval mvp acceptance evidence"
```

---

### Task 11: Implement audit minimum fields and response envelope

**Files:**
- Modify: `backend/app/models/approval.py`
- Modify: `backend/app/api/instances.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_api_contracts.py`

- [ ] **Step 1: Write failing tests**

```python
def test_audit_log_contains_required_fields(client, admin_header, instance_id):
    resp = client.get(f"/api/audit-logs?instance_id={instance_id}", headers=admin_header)
    row = resp.json()[0]
    for key in ["trace_id", "before_status", "after_status", "operator_role", "ip", "user_agent", "payload_snapshot"]:
        assert key in row
```

```python
def test_error_response_envelope(client):
    resp = client.get("/api/not-exist")
    body = resp.json()
    assert "code" in body and "message" in body and "request_id" in body
```

- [ ] **Step 2: Run tests to verify fail**

Run: `cd backend; pytest tests/test_api_contracts.py -v`  
Expected: FAIL with missing fields/envelope

- [ ] **Step 3: Implement minimal fields and envelope**

```python
# add middleware/exception handler to return: code, message, request_id
```

- [ ] **Step 4: Re-run tests**

Run: `cd backend; pytest tests/test_api_contracts.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/approval.py backend/app/api/instances.py backend/app/main.py backend/tests/test_api_contracts.py
git commit -m "feat: enforce audit minimum fields and unified error envelope"
```

---

### Task 12: Seed and verify three built-in templates

**Files:**
- Modify: `backend/app/seed.py`
- Test: `backend/tests/test_api_contracts.py`

- [ ] **Step 1: Write failing test**

```python
def test_builtin_templates_exist(client, auth_header):
    rows = client.get("/api/templates", headers=auth_header).json()
    names = {r["name"] for r in rows}
    assert {"请假", "报销", "采购"}.issubset(names)
```

- [ ] **Step 2: Run test and verify fail**

Run: `cd backend; pytest tests/test_api_contracts.py::test_builtin_templates_exist -v`  
Expected: FAIL if any template missing

- [ ] **Step 3: Implement seed updates**

```python
# ensure leave/reimbursement/purchase templates are always seeded
```

- [ ] **Step 4: Verify test pass**

Run: `cd backend; pytest tests/test_api_contracts.py::test_builtin_templates_exist -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/seed.py backend/tests/test_api_contracts.py
git commit -m "feat: seed three mandatory built-in templates"
```

---

### Task 13: Add frontend audit query page and route

**Files:**
- Create: `frontend/src/api/audit.ts`
- Create: `frontend/src/views/AuditLogView.vue`
- Modify: `frontend/src/router/index.ts`
- Test: `frontend` build

- [ ] **Step 1: Add failing build expectation**

Run: `cd frontend; npm run build`  
Expected: FAIL before new route/view implementation

- [ ] **Step 2: Implement minimal audit API + page**

```ts
export function listAuditLogs(params: { instanceId?: number; operatorId?: number; startAt?: string; endAt?: string; page?: number; pageSize?: number }) {
  return http.get("/api/audit-logs", { params })
}
```

```vue
<!-- AuditLogView.vue -->
<template><div>审计查询</div></template>
```

- [ ] **Step 3: Register route and verify build**

Run: `cd frontend; npm run build`  
Expected: PASS

- [ ] **Step 4: Manual check**

确认管理员可检索全量，员工仅检索本人相关日志。

- [ ] **Step 5: Commit**

```bash
git add frontend/src/api/audit.ts frontend/src/views/AuditLogView.vue frontend/src/router/index.ts
git commit -m "feat: add frontend audit query view for traceability"
```

## Notes for Execution

- 严格按 TDD 顺序执行：先写失败测试，再最小实现，再回归。
- 每个任务独立提交，失败时不跨任务扩散变更。
- 推荐执行顺序：Task 0 -> 1 -> 2 -> 3 -> 3B -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> 11 -> 12 -> 13 -> 10。
- 所有新增表字段（如 `notifications`、`read_at`、幂等记录）必须配套数据库迁移脚本。
- 审批动作接口以规格为准：`POST /api/tasks/{id}/actions`；若保留旧路由需在同任务内完成兼容与弃用说明。
- 若当前目录非 git 仓库，先初始化或在真实仓库路径执行本计划中的 commit 步骤。
