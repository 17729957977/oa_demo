# OA 审批系统（方案B）设计文档

**日期**: 2026-03-30  
**作者**: 策划与产品协作（AI辅助整理）  
**目标阶段**: 一期（1个月内上线）  
**目标优先级**: 可追溯、留痕、责任清晰（优先于体验还原）

---

## 1. 背景与约束

本设计用于公司内部 OA 审批系统一期建设，聚焦审批流程数字化。项目约束如下：

- 一期范围：仅审批 OA，不扩展 IM、考勤等协同系统
- 上线周期：1 个月内
- 团队配置：产品/策划 1 人 + 前端 1 人 + 后端 1 人（其中开发编制为前端+后端共 2 人）
- 成功标准优先级：管理可追溯（审计、留痕、责任清晰）

为满足周期和团队规模，采用“单体应用 + 清晰模块边界 + 严格范围控制”的策略。

---

## 2. 方案选择与结论

在讨论过三种路径后，最终确认采用方案 B：现有后端与前端自建轻审批引擎。

### 候选方案摘要

- 方案 A：Odoo 流程能力 + 轻定制（上线快，但体验受限）
- 方案 B：现有后端+前端自建轻审批引擎（可控且可扩展）
- 方案 C：Odoo 承载流程 + 自研前台审批中心（集成复杂度高）

### 最终选择

- 选型：**方案 B**
- 选择原因：
  - 审批中心体验可以逐步贴近企业微信
  - 数据模型与审计策略可按公司治理要求定制
  - 在控制范围前提下，1 个月内可完成 MVP

---

## 3. 总体架构与模块边界

### 3.1 架构形态

采用单体部署（前后端分离开发，单体后端服务）：

- 前端：Vue Web 应用
- 后端：Python 服务（REST API）
- 数据库：PostgreSQL（与现有环境一致，减少部署与迁移风险）

不在一期引入微服务与复杂中间件，优先保证交付速度与可追溯质量。

### 3.2 前端模块

- 审批中心：
  - 待我审批
  - 我已审批
  - 我发起的
  - 抄送我的
- 发起页：按模板渲染动态表单
- 模板管理：管理员查看模板与流程配置（一期变更走 JSON 配置发版）

### 3.3 后端模块

- `auth`：登录鉴权、角色控制（管理员/员工）
- `org_mock`：模拟组织与人员（Faker + seed）
- `template`：模板、字段、流程节点定义
- `instance`：审批实例与状态机流转
- `action`：同意、驳回、撤回等动作处理
- `audit`：全量操作日志、审批轨迹、变更快照
- `notify`：站内通知（一期不对接外部 IM）

### 3.4 核心数据实体

- `users`
- `departments`
- `templates`
- `template_nodes`
- `instances`
- `tasks`
- `actions`
- `audit_logs`

`instances` 与 `templates` 为多对一关系，`tasks` 与 `instances` 为一对多关系，
`actions` 与 `tasks` 为一对多关系。`audit_logs` 记录对 `instances/tasks/actions` 的关键变更快照。

### 3.5 一期模板策略（冻结）

一期由研发内置 3 个模板（请假、报销、采购）并入库。管理员可查看模板配置，
但一期不提供可视化模板编辑器；模板结构调整采用配置文件变更+发版方式。

### 3.6 抄送、组织数据与任务生成规则（一期约束）

抄送数据模型：

- 新增 `instance_cc_receivers` 表，记录 `instance_id`、`user_id`、`source_node_id`、`created_at`、`read_at`
- `抄送我的` 列表以 `instance_cc_receivers` 为准，不与 `tasks` 混用
- 抄送动作写入 `audit_logs`（`action_type=cc_notify`），保证可追溯

组织数据策略：

- 一期开发与试点统一使用 `org_mock`（Faker + seed）账号体系，避免中途切换带来权限与分配漂移
- 若业务要求真实账号接入，作为 P1 独立事项评审，不纳入一期交付范围

单线多节点任务生成规则：

- 模板可包含多个顺序节点（`template_nodes`）
- `approve` 节点必须定义受理人规则（一期仅支持 `assignee_type=fixed_user` + `assignee_id`）
- 审批单提交时仅生成第 1 个 `pending task`
- 当前 `pending task` 完成后，再生成下一个节点 `pending task`
- 任一时刻仅允许 1 个 `pending task`
- 若流程终止（驳回/撤回），剩余节点不再生成任务

`tasks` 一期必备字段：`instance_id`、`node_id`、`assignee_id`、`status`、`created_at`、`processed_at`

`notify` 一期最小落地规则：

- 存储：新增 `notifications` 表（`user_id`、`type`、`instance_id`、`is_read`、`created_at`、`read_at`）
- 触达：前端通过轮询 `GET /api/notifications/unread-count` 展示红点
- 消息范围：仅待办到达、抄送到达、审批结果通知三类

抄送节点规则（一期简化）：

- `template_nodes.node_type` 支持 `approve` 与 `cc`
- 当流程推进到 `cc` 节点时，批量写入 `instance_cc_receivers`
- `cc` 节点不生成 `task`，写入后自动推进到下一审批节点或结束
- 抄送人打开审批详情后，调用已读接口写入 `read_at`，并记录 `audit_logs.action_type=cc_read`

---

## 4. 一期范围与非范围

### 4.1 一期范围（必须交付）

- 三个模板打通：请假、报销、采购
- 单线审批流 + 抄送能力
- 发起、待办、已办、我发起、抄送列表
- 审批详情时间轴
- 同意/驳回（驳回原因必填）
- 发起人撤回（仅当前节点未被处理时允许撤回）
- 全流程审计留痕（可查询）
- 站内通知（仅审批相关提醒，不做独立通知中心）

### 4.2 非范围（延期到 P1）

- 会签/或签/节点内多人依次审批
- 条件分支
- 加签/转交复杂规则
- 外部消息通道（企业微信推送等）
- 可视化表单设计器

---

## 5. 数据流与审计留痕策略

### 5.1 审批主流程（事件化记录）

1. 发起人提交审批单，生成 `instance` 和首个 `task`
2. 审批人执行动作（同意/驳回）或发起人执行撤回，写入 `actions`
3. 状态机推进到下一节点或终态
4. 每次动作同步追加一条 `audit_logs`

### 5.2 审计字段最小集合（一期强制）

- `trace_id`（审批全链路 ID）
- `instance_id`
- `task_id`
- `operator_id`
- `operator_role`
- `action_type`（submit/approve/reject/withdraw/cc_notify/cc_read）
- `before_status`
- `after_status`
- `comment`
- `occurred_at`
- `ip`
- `user_agent`
- `payload_snapshot`（关键业务字段快照 JSON）

### 5.3 可追溯查询能力（一期必须）

- 横向查询（按审批单）：完整流程轨迹时间轴
- 纵向查询（按人员）：指定时间段内处理动作与结果

### 5.4 防抵赖原则（一期简化版）

- 审计日志只追加，不允许更新或删除
- 普通管理员无权限修改历史动作
- 驳回必须填写原因，避免责任边界不清

### 5.5 审计验收指标（建议纳入 KPI）

- 任意审批单 30 秒内可拉出完整轨迹
- 任意审批动作可回溯操作人、时间、意见、前后状态
- 抽检 100 单，审计信息完整率 >= 99%

### 5.6 状态机定义（一期）

`instance` 状态：

- `in_progress`：审批中
- `approved`：已通过（终态）
- `rejected`：已驳回（终态）
- `withdrawn`：已撤回（终态）

`task` 状态：

- `pending`：待处理
- `approved`：已同意（终态）
- `rejected`：已驳回（终态）
- `withdrawn`：因单据撤回而关闭（终态）

合法迁移（一期）：

- `instance`: `in_progress -> approved | rejected | withdrawn`
- `task`: `pending -> approved | rejected | withdrawn`

所有迁移必须同步写入 `audit_logs.before_status` 与 `audit_logs.after_status`，并校验迁移合法性。
说明：一期不支持保存草稿，发起后直接进入 `in_progress`。

### 5.7 接口与错误约定（一期）

认证方式：JWT（Web 登录后携带 Bearer Token）。

核心接口（最小集）：

- `POST /api/auth/login`：登录并签发 JWT
- `POST /api/auth/refresh`：刷新 JWT
- `POST /api/auth/logout`：注销当前会话
- `GET /api/templates`：模板列表（仅一期 3 个内置模板）
- `GET /api/templates/{id}`：模板详情（含动态表单 schema 与节点配置）
- `POST /api/instances`：提交审批单
- `GET /api/instances`：审批单列表（待办/已办/我发起/抄送）
  - 查询参数：`view={todo|done|created|cc}`、`page`、`page_size`、`sort=updated_at_desc`
- `GET /api/instances/{id}`：审批单详情与时间轴
- `POST /api/instances/{id}/cc-read`：抄送已读回执
- `POST /api/tasks/{id}/actions`：审批动作（approve/reject）
- `POST /api/instances/{id}/withdraw`：发起人撤回
- `GET /api/audit-logs`：审计检索（按单据/人员/时间）
  - 查询参数：`instance_id`、`operator_id`、`start_at`、`end_at`、`page`、`page_size`
- `GET /api/notifications/unread-count`：未读站内通知数量
- `GET /api/notifications`：站内通知列表
- `POST /api/notifications/{id}/read`：站内通知已读

错误返回格式：

- `code`：业务错误码
- `message`：错误描述
- `request_id`：请求追踪 ID

幂等约定（一期）：

- 对 `POST /api/tasks/{id}/actions` 与 `POST /api/instances/{id}/withdraw` 强制要求 `Idempotency-Key` 请求头
- 幂等作用域：`operator_id + target_id(task_id 或 instance_id) + action_type + Idempotency-Key`
- 服务端幂等记录保留 24 小时，命中后返回首次处理结果

业务错误码（一期示例）：

- `AUTH_401`：未登录或 token 无效
- `PERM_403`：无操作权限
- `TASK_NOT_ASSIGNEE`：非当前节点处理人
- `STATE_TRANSITION_INVALID`：非法状态迁移
- `INSTANCE_NOT_FOUND`：审批单不存在
- `TASK_ALREADY_DONE`：任务已处理，不可重复操作
- `INSTANCE_WITHDRAW_FORBIDDEN`：当前状态不允许撤回
- `AUDIT_ACCESS_DENIED`：无权查询目标审计记录

审计检索权限边界（一期）：

- 管理员可查询全量审计记录
- 普通用户仅可查询本人发起、本人处理、本人抄送相关记录
- 跨人查询在普通用户角色下返回 `AUDIT_ACCESS_DENIED`

### 5.8 测试与发布前检查（一期）

测试责任：

- 后端负责单元测试与接口测试
- 前端负责关键页面交互与列表筛选回归
- 产品/策划负责业务验收与审计抽检

发布前最小测试清单：

- 三个模板各跑通 1 条“提交 -> 审批 -> 结束”链路
- 驳回场景（驳回原因必填）通过
- 撤回场景（仅未处理可撤回）通过
- 越权场景返回 `PERM_403`
- 审计检索可按单据和审批人查到完整记录
- 重复点击审批动作不会造成重复落库（幂等）

---

## 6. 1 个月落地排期

### 第 1 周：标准冻结与骨架打通

- 冻结字段规范、状态机定义、审计字段字典
- 输出 3 个模板初版（请假/报销/采购）
- 完成鉴权与基础表结构
- 验收：可提交审批单并生成待办

### 第 2 周：核心审批链路

- 完成待办/已办/我发起/抄送列表
- 完成详情页时间轴
- 完成同意/驳回及流转
- 完成动作写审计日志
- 验收：提交 -> 审批 -> 结束/驳回全链路打通

### 第 3 周：可追溯强化与稳定性

- 驳回原因必填
- 撤回规则（仅未处理节点可撤回）
- 审计检索页（按单据、人员、时间）
- 前后端联调、异常处理、权限校验、分页性能
- 验收：抽检可完整回放审批轨迹

### 第 4 周：试点与上线

- 试点部门灰度上线
- 培训与 SOP 发放
- 上线与问题快修机制
- 每日复盘，滚动修复
- 验收：试点审批线上化覆盖率 >= 70%、审计完整率 >= 99%、审批动作接口 P95 响应 < 1s

---

## 7. 团队职责分工

- 产品/策划：
  - 规则定义、范围控制、验收口径、跨部门推动
- 后端：
  - 状态机、动作处理、审计日志、权限逻辑
- 前端：
  - 审批中心、发起页、详情轨迹、检索筛选

---

## 8. 风险与预案

- 范围膨胀风险：
  - 预案：锁定 3 模板，新增需求进入 P1
- 审计字段遗漏风险：
  - 预案：第 1 周冻结审计字段字典，变更走评审
- 推广阻力风险：
  - 预案：试点先行 + 快速培训 + FAQ 标准化
- 并发与幂等风险（同一任务被重复提交）：
  - 预案：动作接口增加幂等键与任务状态二次校验
- 数据增长风险（审计日志体量增长）：
  - 预案：按月分区或冷热分层，设置日志归档策略
- 集成边界失控风险（临时要求接入外部 IM）：
  - 预案：一期明确不接外部通道，新增集成需求进入 P1 评审

---

## 9. 设计结论

本设计在“1 个月上线 + 2 开发 + 可追溯优先”的约束下可执行，核心成功关键是：

1. 严格范围控制（先做 3 模板）
2. 审计链路先于体验优化（先可追溯后精致化）
3. 每周可验收里程碑（避免末周集中爆雷）

在该设计通过后，下一阶段应输出详细实施计划（任务拆解、测试策略、发布计划）。
