# OA 审批 MVP — 端到端回归与验收证据（Task 10）

**日期：** 2026-03-30  
**环境：** Windows 10，PowerShell，项目路径 `D:\project\oa_system`  
**说明：** 本文档依据当次真实命令输出整理；未在浏览器中执行完整手工点击流，UI 行为以构建通过与代码对照为辅助证据。

---

## 1. 执行的命令与结果摘要

### 1.1 后端测试

**用户期望命令：** `cd backend && pytest -v`

**实际（PowerShell）：** 当前 shell 不支持 `&&` 链式写法，上述一行会报解析错误。改用分步或单条：

```powershell
Set-Location D:\project\oa_system\backend
$env:PYTHONPATH = "D:\project\oa_system\backend"
pytest -v
```

**若不设置 `PYTHONPATH`：** 直接 `pytest -v` 会在加载 `conftest.py` 时报错：`ModuleNotFoundError: No module named 'app'`。

**结果（设置 `PYTHONPATH` 后）：**

- **退出码：** 0  
- **收集用例：** 42  
- **通过：** 42  
- **失败：** 0  
- **耗时：** 约 8.84s（会话报告）  
- **警告：** 7 条 Pydantic V2 `class Config` 弃用提示（`app/schemas/*.py`），与功能无关。

### 1.2 前端构建

**命令：**

```powershell
Set-Location D:\project\oa_system\frontend
npm run build
```

**结果：**

- **退出码：** 0  
- **流程：** `vue-tsc -b && vite build` 成功  
- **产出：** `dist/` 下各 chunk 正常生成（含 `InstanceListView`、`InstanceDetailView`、`AppLayout`、`AuditLogView` 等）。

---

## 2. 最小验收清单与可验证证据

| 验收项 | 证据类型 | 说明 |
|--------|----------|------|
| **四象限列表 `view` 可查询** | 自动化测试 + 前端代码 | 后端：`test_list_instances_each_view_returns_200`（`todo`/`done`/`created`/`cc`）、`test_list_instances_invalid_view_returns_400` 等（`backend/tests/test_instances_views.py`）。前端：`InstanceListView.vue` 中 `view` 与 `api.listInstances({ view })` 对齐四象限。 |
| **发起人撤回规则** | 自动化测试 | `test_initiator_withdraw_success`、`test_non_initiator_withdraw_forbidden`、`test_withdraw_fails_after_task_processed`（`backend/tests/test_instance_withdraw.py`）。 |
| **抄送已读触发 + `cc_read` / `cc_notify`** | 自动化测试 | `test_cc_user_cc_read_success_and_log_contains_cc_read`、`test_instance_detail_logs_contain_cc_notify_after_cc_node` 等（`backend/tests/test_cc_read_and_audit.py`）。前端：从抄送入口进入详情时触发已读逻辑（`InstanceDetailView.vue` 中 `from === 'cc'` 与 `ccReadInFlight` 等）。 |
| **通知未读红点（接口 + store + layout）** | 自动化测试 + 前端代码 | 后端：`test_unread_count_returns_count_field` 等（`backend/tests/test_notifications.py`）。前端：`stores/notifications.ts` 调用 `GET /notifications/unread-count`；`AppLayout.vue` 挂载与 30s 轮询 `fetchUnreadCount`，`unreadCount > 0` 时显示 `.notify-dot`。 |
| **审计检索权限边界（管理员/员工）** | 自动化测试 | `test_audit_logs_role_boundary_employee_cross_operator_forbidden`：`employee_header` 请求 `operator_id=999999` 返回 403（`backend/tests/test_api_contracts.py`）。 |
| **三模板（请假 / 报销 / 采购）** | 自动化测试 | `test_template_list_matches_seed_builtin_templates`：断言名称集合包含 `请假`、`报销`、`采购`，且列表项含 `form_schema`、`flow_json`（`backend/tests/test_api_contracts.py`）。 |

---

## 3. 未覆盖项与风险

1. **未执行浏览器端到端手工回归**  
   未在本轮启动前后端联调并在真实浏览器中逐条点击验证；四象限 Tab、红点视觉、抄送入口与已读时序等依赖测试 + 静态代码对照，**存在 UI 集成层面未被本轮覆盖的盲区**。

2. **后端测试在 Windows 下的启动方式**  
   文档/CI 若只写 `cd backend && pytest -v` 而未配置 `PYTHONPATH` 或 `python -m pytest` 的工作目录约定，Windows 与部分环境会复现 `No module named 'app'`。**建议在 `backend/pytest.ini` 或文档中明确 `PYTHONPATH=backend` 或等价配置。**

3. **Shell 差异**  
   PowerShell 旧版对 `&&` 支持不一致；跨平台脚本宜使用 `;`、单独行或 `cmd /c` 等明确写法。

4. **Pydantic 弃用警告**  
   当前仅警告，未来大版本升级可能需改为 `ConfigDict`，否则存在技术债。

5. **通知红点**  
   后端单测覆盖未读计数与列表隔离；前端未做 E2E，**路由切换后即时刷新未读数**等行为未在本轮用自动化 UI 断言。

---

## 4. 结论

- **后端（在设置 `PYTHONPATH=D:\project\oa_system\backend` 前提下）：** 42/42 通过。  
- **前端：** `npm run build` 成功。  
- **Git：** 按任务要求未执行提交。

**本文档路径：** `docs/superpowers/plans/2026-03-30-oa-approval-mvp-acceptance.md`
  
**浏览器手工验收脚本（补齐未覆盖项）：** `docs/superpowers/plans/2026-03-30-oa-browser-manual-uat-script.md`  
**老板汇报版：** `docs/superpowers/plans/2026-03-30-oa-mvp-boss-report.md`
