import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import (
    ApprovalCcRecord,
    ApprovalInstance,
    ApprovalLog,
    ApprovalTask,
    ApprovalTemplate,
    InstanceStatus,
    TaskStatus,
    User,
)

# 发起申请时，可编辑节点的人员覆盖（与前端约定）；值为 { node_key: [user_id, ...] }
OA_NODE_ASSIGNEES_KEY = "__oa_node_assignees"


def _active_node_tasks(node_tasks: List[ApprovalTask]) -> List[ApprovalTask]:
    """排除加签等场景下被置为 withdrawn 的任务，避免干扰会签/串签完成判定。"""
    return [t for t in node_tasks if t.status != TaskStatus.withdrawn.value]


def parse_flow(raw_flow: str) -> Dict[str, Any]:
    data = json.loads(raw_flow) if raw_flow else {}
    if "nodes" in data:
        return data

    approver_id = data.get("approver_user_id")
    if approver_id is None:
        raise ValueError("flow not configured (missing approver_user_id)")
    return {
        "nodes": [
            {
                "key": "approve_1",
                "type": "approval",
                "name": "approval",
                "approval_mode": "or",
                "approver_type": "fixed",
                "approver_user_ids": [int(approver_id)],
            }
        ],
        "edges": [],
    }


def submit_instance(db: Session, inst: ApprovalInstance, actor_id: int) -> None:
    tpl = db.get(ApprovalTemplate, inst.template_id)
    if tpl is None or not tpl.is_published:
        raise ValueError("template not found")

    if inst.status != InstanceStatus.in_progress.value:
        raise ValueError("invalid status for submit")

    open_pending = (
        db.query(ApprovalTask)
        .filter(
            ApprovalTask.instance_id == inst.id,
            ApprovalTask.status == TaskStatus.pending.value,
        )
        .first()
    )
    if open_pending:
        raise ValueError("invalid status for submit")

    db.query(ApprovalTask).filter(ApprovalTask.instance_id == inst.id).delete()

    flow = parse_flow(tpl.flow_json)
    start_key = _get_start_node_key(flow)
    if not start_key:
        raise ValueError("flow has no nodes")

    inst.current_node_key = start_key
    inst.updated_at = datetime.utcnow()
    db.add(ApprovalLog(instance_id=inst.id, actor_id=actor_id, node_key=start_key, action="submit", comment=""))
    _activate_node(db, inst, flow, start_key)


def approve_task(db: Session, task: ApprovalTask, actor_id: int, comment: str) -> None:
    if task.status != TaskStatus.pending.value:
        raise ValueError("task already done")

    inst = db.get(ApprovalInstance, task.instance_id)
    if inst is None or inst.status != InstanceStatus.in_progress.value:
        raise ValueError("invalid instance status")

    tpl = db.get(ApprovalTemplate, inst.template_id)
    flow = parse_flow(tpl.flow_json)
    node = _get_node(flow, task.node_key)
    if node is None:
        raise ValueError("node not found")

    mode = (node.get("approval_mode") or "or").lower()
    node_tasks = _get_node_tasks(db, inst.id, task.node_key)
    if mode == "serial":
        for t in _active_node_tasks(node_tasks):
            if t.task_order < task.task_order and t.status != TaskStatus.approved.value:
                raise ValueError("not your turn")

    task.status = TaskStatus.approved.value
    task.result = "approve"
    task.finished_at = datetime.utcnow()
    db.add(ApprovalLog(instance_id=inst.id, actor_id=actor_id, node_key=task.node_key, action="approve", comment=comment or ""))

    active = _active_node_tasks(node_tasks)

    if mode == "serial":
        if any(t.status == TaskStatus.pending.value for t in active):
            return
        if any(t.status != TaskStatus.approved.value or t.result != "approve" for t in active):
            return
        _move_to_next(db, inst, flow, task.node_key)
        return

    if mode == "and":
        if any(t.status == TaskStatus.pending.value for t in active):
            return
        if any(t.status != TaskStatus.approved.value or t.result != "approve" for t in active):
            return
        _move_to_next(db, inst, flow, task.node_key)
        return

    for t in node_tasks:
        if t.id != task.id and t.status == TaskStatus.pending.value:
            t.status = TaskStatus.approved.value
            t.result = "skipped"
            t.finished_at = datetime.utcnow()
    _move_to_next(db, inst, flow, task.node_key)


def reject_task(
    db: Session,
    task: ApprovalTask,
    actor_id: int,
    comment: str,
    *,
    target: Optional[str] = None,
    target_node_key: Optional[str] = None,
) -> None:
    if task.status != TaskStatus.pending.value:
        raise ValueError("task already done")

    inst = db.get(ApprovalInstance, task.instance_id)
    if inst is None or inst.status != InstanceStatus.in_progress.value:
        raise ValueError("invalid instance status")

    tpl = db.get(ApprovalTemplate, inst.template_id)
    flow = parse_flow(tpl.flow_json)
    node = _get_node(flow, task.node_key)
    if node is None:
        raise ValueError("node not found")

    rp = node.get("reject_policy") or {}
    eff = target or rp.get("default", "end")
    if eff == "node" and not target_node_key:
        target_node_key = rp.get("node_key")

    node_tasks = _get_node_tasks(db, inst.id, task.node_key)
    for t in node_tasks:
        if t.status == TaskStatus.pending.value:
            if t.id == task.id:
                t.status = TaskStatus.rejected.value
                t.result = "reject"
            else:
                t.status = TaskStatus.approved.value
                t.result = "skipped"
            t.finished_at = datetime.utcnow()

    inst.updated_at = datetime.utcnow()
    db.add(
        ApprovalLog(
            instance_id=inst.id,
            actor_id=actor_id,
            node_key=task.node_key,
            action="reject",
            comment=comment or "",
        )
    )

    if eff == "end":
        inst.status = InstanceStatus.rejected.value
        inst.current_node_key = None
        inst.updated_at = datetime.utcnow()
        return

    if eff == "applicant":
        db.query(ApprovalTask).filter(ApprovalTask.instance_id == inst.id).delete()
        inst.status = InstanceStatus.in_progress.value
        inst.current_node_key = None
        inst.updated_at = datetime.utcnow()
        db.add(ApprovalLog(instance_id=inst.id, actor_id=actor_id, node_key=None, action="reject_to_applicant", comment=comment or ""))
        return

    if eff == "previous":
        prev = _get_previous_node_key(flow, task.node_key)
        if not prev:
            db.query(ApprovalTask).filter(ApprovalTask.instance_id == inst.id).delete()
            inst.status = InstanceStatus.in_progress.value
            inst.current_node_key = None
            inst.updated_at = datetime.utcnow()
            db.add(ApprovalLog(instance_id=inst.id, actor_id=actor_id, node_key=None, action="reject_to_applicant", comment="no previous node"))
            return
        _goto_node(db, inst, flow, prev)
        return

    if eff == "node":
        if not target_node_key:
            raise ValueError("target node_key required")
        _goto_node(db, inst, flow, target_node_key)
        return

    raise ValueError("invalid reject target")


def transfer_task(db: Session, task: ApprovalTask, actor_id: int, to_user_id: int, comment: str) -> None:
    if task.status != TaskStatus.pending.value:
        raise ValueError("task already done")

    inst = db.get(ApprovalInstance, task.instance_id)
    if inst is None or inst.status != InstanceStatus.in_progress.value:
        raise ValueError("invalid instance status")

    u = db.get(User, to_user_id)
    if u is None or not u.is_active:
        raise ValueError("target user not found")

    old = task.assignee_id
    task.assignee_id = to_user_id
    inst.updated_at = datetime.utcnow()
    db.add(
        ApprovalLog(
            instance_id=inst.id,
            actor_id=actor_id,
            node_key=task.node_key,
            action="transfer",
            comment=f"{comment or ''} [{old}->{to_user_id}]",
        )
    )


def withdraw_instance(db: Session, inst: ApprovalInstance, actor_id: int) -> None:
    """发起人撤回：仅当当前节点存在 pending 且该节点尚无已处理任务（approved/rejected）。"""
    if inst.status != InstanceStatus.in_progress.value:
        raise ValueError("当前状态不可撤回")

    node_key = inst.current_node_key
    if not node_key:
        raise ValueError("当前状态不可撤回")

    node_tasks = _get_node_tasks(db, inst.id, node_key)
    pending_here = [t for t in node_tasks if t.status == TaskStatus.pending.value]
    processed_here = [
        t for t in node_tasks if t.status in (TaskStatus.approved.value, TaskStatus.rejected.value)
    ]
    if not pending_here:
        raise ValueError("当前状态不可撤回")
    if processed_here:
        raise ValueError("当前节点已开始处理，不可撤回")

    now = datetime.utcnow()
    for t in (
        db.query(ApprovalTask)
        .filter(
            ApprovalTask.instance_id == inst.id,
            ApprovalTask.status == TaskStatus.pending.value,
        )
        .all()
    ):
        t.status = TaskStatus.withdrawn.value
        t.result = "withdraw"
        t.finished_at = now

    inst.status = InstanceStatus.withdrawn.value
    inst.current_node_key = None
    inst.updated_at = now
    db.add(
        ApprovalLog(
            instance_id=inst.id,
            actor_id=actor_id,
            node_key=node_key,
            action="withdraw",
            comment="",
        )
    )


def add_sign_task(db: Session, task: ApprovalTask, actor_id: int, to_user_id: int, position: str, comment: str) -> None:
    if task.status != TaskStatus.pending.value:
        raise ValueError("task already done")

    inst = db.get(ApprovalInstance, task.instance_id)
    if inst is None or inst.status != InstanceStatus.in_progress.value:
        raise ValueError("invalid instance status")

    u = db.get(User, to_user_id)
    if u is None or not u.is_active:
        raise ValueError("target user not found")

    tpl = db.get(ApprovalTemplate, inst.template_id)
    flow = parse_flow(tpl.flow_json)
    node = _get_node(flow, task.node_key)
    if node is None:
        raise ValueError("node not found")

    pos = (position or "before").lower()
    if pos not in ("before", "after"):
        raise ValueError("position must be before or after")

    node_tasks = _get_node_tasks(db, inst.id, task.node_key)
    co = task.task_order

    if pos == "before":
        for t in node_tasks:
            if t.task_order >= co:
                t.task_order += 1
        new_order = co
    else:
        for t in node_tasks:
            if t.task_order > co:
                t.task_order += 1
        new_order = co + 1

    task.status = TaskStatus.withdrawn.value
    task.result = "add_sign"
    task.finished_at = datetime.utcnow()
    db.add(
        ApprovalTask(
            instance_id=inst.id,
            assignee_id=to_user_id,
            node_key=task.node_key,
            task_kind="add_sign",
            task_order=new_order,
            status=TaskStatus.pending.value,
        )
    )
    inst.updated_at = datetime.utcnow()
    db.add(
        ApprovalLog(
            instance_id=inst.id,
            actor_id=actor_id,
            node_key=task.node_key,
            action="add_sign",
            comment=f"{comment or ''} [{pos}]",
        )
    )


def _goto_node(db: Session, inst: ApprovalInstance, flow: Dict[str, Any], node_key: str) -> None:
    db.query(ApprovalTask).filter(ApprovalTask.instance_id == inst.id).delete()
    inst.status = InstanceStatus.in_progress.value
    inst.current_node_key = node_key
    inst.updated_at = datetime.utcnow()
    _activate_node(db, inst, flow, node_key)


def _form_data_dict(inst: ApprovalInstance) -> Dict[str, Any]:
    try:
        return json.loads(inst.form_data) if inst.form_data else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _parse_assignee_override(form_data: Dict[str, Any], node_key: str) -> Optional[List[int]]:
    raw_o = form_data.get(OA_NODE_ASSIGNEES_KEY)
    if not isinstance(raw_o, dict):
        return None
    raw_list = raw_o.get(node_key)
    if not isinstance(raw_list, list) or len(raw_list) == 0:
        return None
    ids: List[int] = []
    for x in raw_list:
        try:
            if isinstance(x, bool):
                continue
            if isinstance(x, int):
                ids.append(x)
            elif isinstance(x, float):
                ids.append(int(x))
            elif isinstance(x, str) and x.strip().lstrip("-").isdigit():
                ids.append(int(x.strip()))
        except (ValueError, TypeError):
            continue
    return ids or None


def _filter_existing_user_ids(db: Session, ids: List[int]) -> List[int]:
    if not ids:
        return []
    existing = {u.id for u in db.query(User).filter(User.id.in_(ids)).all()}
    return [uid for uid in ids if uid in existing]


def _effective_cc_user_ids(db: Session, inst: ApprovalInstance, node: Dict[str, Any]) -> List[int]:
    form_data = _form_data_dict(inst)
    nk = node.get("key")
    if node.get("assignee_editable") is True and nk:
        override = _parse_assignee_override(form_data, str(nk))
        if override:
            filtered = _filter_existing_user_ids(db, override)
            if filtered:
                return filtered
    out: List[int] = []
    for uid in node.get("cc_user_ids") or []:
        try:
            out.append(int(uid))
        except (ValueError, TypeError):
            continue
    return out


def _activate_node(db: Session, inst: ApprovalInstance, flow: Dict[str, Any], node_key: str) -> None:
    node = _get_node(flow, node_key)
    if node is None:
        raise ValueError("node not found")

    node_type = (node.get("type") or "approval").lower()
    if node_type == "cc":
        for uid in _effective_cc_user_ids(db, inst, node):
            u = db.get(User, int(uid))
            if u is not None:
                db.add(ApprovalCcRecord(instance_id=inst.id, user_id=int(uid), node_key=node_key))
        db.add(
            ApprovalLog(
                instance_id=inst.id,
                actor_id=inst.applicant_id,
                node_key=node_key,
                action="cc_notify",
                comment=node.get("name", "") or "",
            )
        )
        _move_to_next(db, inst, flow, node_key)
        return

    approver_ids = _resolve_approvers(db, inst, node)
    if not approver_ids:
        raise ValueError("no approvers for node")

    for idx, uid in enumerate(approver_ids):
        db.add(
            ApprovalTask(
                instance_id=inst.id,
                assignee_id=uid,
                node_key=node_key,
                task_kind="normal",
                task_order=idx,
                status=TaskStatus.pending.value,
            )
        )

    db.add(ApprovalLog(instance_id=inst.id, actor_id=inst.applicant_id, node_key=node_key, action="node_enter", comment=node.get("name", "")))


def _move_to_next(db: Session, inst: ApprovalInstance, flow: Dict[str, Any], current_node_key: str) -> None:
    form_data = json.loads(inst.form_data) if inst.form_data else {}
    next_key = _get_next_node_key(flow, current_node_key, form_data)
    if not next_key:
        inst.status = InstanceStatus.approved.value
        inst.current_node_key = None
        inst.updated_at = datetime.utcnow()
        db.add(ApprovalLog(instance_id=inst.id, actor_id=inst.applicant_id, node_key=None, action="finish", comment="approved"))
        return

    inst.current_node_key = next_key
    inst.updated_at = datetime.utcnow()
    _activate_node(db, inst, flow, next_key)


def _resolve_approvers(db: Session, inst: ApprovalInstance, node: Dict[str, Any]) -> List[int]:
    form_data = _form_data_dict(inst)
    nk = node.get("key")
    if node.get("assignee_editable") is True and nk:
        override = _parse_assignee_override(form_data, str(nk))
        if override:
            filtered = _filter_existing_user_ids(db, override)
            if filtered:
                return filtered

    approver_type = (node.get("approver_type") or "fixed").lower()
    if approver_type == "fixed":
        ids = [int(x) for x in node.get("approver_user_ids", [])]
        existing = {u.id for u in db.query(User).filter(User.id.in_(ids)).all()}
        return [uid for uid in ids if uid in existing]

    if approver_type == "applicant_manager":
        candidate = (
            db.query(User)
            .filter(User.id != inst.applicant_id)
            .order_by(User.id.asc())
            .first()
        )
        return [candidate.id] if candidate else []

    if approver_type == "field_user":
        field_key = node.get("approver_field")
        form_data = json.loads(inst.form_data) if inst.form_data else {}
        v = form_data.get(field_key)
        if isinstance(v, int):
            return [v]
        if isinstance(v, list):
            return [int(x) for x in v if isinstance(x, int)]
        return []

    return []


def _get_node(flow: Dict[str, Any], node_key: str) -> Optional[Dict[str, Any]]:
    for n in flow.get("nodes", []):
        if n.get("key") == node_key:
            return n
    return None


def _get_start_node_key(flow: Dict[str, Any]) -> Optional[str]:
    nodes = flow.get("nodes", [])
    if not nodes:
        return None
    return nodes[0].get("key")


def _get_previous_node_key(flow: Dict[str, Any], current_key: str) -> Optional[str]:
    keys = [n.get("key") for n in flow.get("nodes", [])]
    if current_key not in keys:
        return None
    idx = keys.index(current_key)
    if idx <= 0:
        return None
    return keys[idx - 1]


def _get_next_node_key(flow: Dict[str, Any], from_key: str, form_data: Dict[str, Any]) -> Optional[str]:
    edges = flow.get("edges", [])
    matched = []
    outgoing = []
    for edge in edges:
        if edge.get("from") != from_key:
            continue
        outgoing.append(edge)
        conditions = edge.get("conditions") or []
        if _match_conditions(form_data, conditions):
            matched.append(edge)

    if matched:
        matched.sort(key=lambda e: int(e.get("priority", 1000)))
        return matched[0].get("to")

    if outgoing:
        return None

    nodes = flow.get("nodes", [])
    keys = [n.get("key") for n in nodes]
    if from_key in keys:
        idx = keys.index(from_key)
        if idx + 1 < len(keys):
            return keys[idx + 1]
    return None


def _match_conditions(form_data: Dict[str, Any], conditions: List[Dict[str, Any]]) -> bool:
    if not conditions:
        return True
    for cond in conditions:
        field = cond.get("field")
        op = (cond.get("op") or "==").lower()
        expected = cond.get("value")
        actual = form_data.get(field)
        if not _compare(actual, op, expected):
            return False
    return True


def _compare(actual: Any, op: str, expected: Any) -> bool:
    if op == "==":
        return actual == expected
    if op == "!=":
        return actual != expected
    if op == ">":
        return _to_float(actual) > _to_float(expected)
    if op == ">=":
        return _to_float(actual) >= _to_float(expected)
    if op == "<":
        return _to_float(actual) < _to_float(expected)
    if op == "<=":
        return _to_float(actual) <= _to_float(expected)
    if op == "in":
        return actual in (expected or [])
    if op == "not_in":
        return actual not in (expected or [])
    if op == "contains":
        return isinstance(actual, (list, str)) and expected in actual
    return False


def _to_float(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _get_node_tasks(db: Session, instance_id: int, node_key: str) -> List[ApprovalTask]:
    return (
        db.query(ApprovalTask)
        .filter(ApprovalTask.instance_id == instance_id, ApprovalTask.node_key == node_key)
        .order_by(ApprovalTask.task_order.asc(), ApprovalTask.id.asc())
        .all()
    )

