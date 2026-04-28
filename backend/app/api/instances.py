import json
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user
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
from app.schemas.auth import UserBrief
from app.schemas.instance import (
    AddSignBody,
    ApproveBody,
    CcOut,
    InstanceCreate,
    InstanceOut,
    InstancePatchBody,
    LogOut,
    RejectBody,
    TaskOut,
    TransferBody,
)
from app.services.workflow_engine import add_sign_task as engine_add_sign
from app.services.workflow_engine import approve_task as engine_approve_task
from app.services.workflow_engine import reject_task as engine_reject_task
from app.services.workflow_engine import submit_instance as engine_submit_instance
from app.services.workflow_engine import transfer_task as engine_transfer_task
from app.services.workflow_engine import withdraw_instance as engine_withdraw_instance
from app.services.idempotency import require_idempotency_key, run_with_idempotency
from app.services.template_visibility import user_can_see_template

router = APIRouter()

_SCOPE_TO_VIEW = {
    "my_created": "created",
    "my_pending": "todo",
    "my_done": "done",
    "cc_my": "cc",
}

_ALLOWED_VIEWS = frozenset({"created", "todo", "done", "cc"})


def _has_open_pending_task(db: Session, instance_id: int) -> bool:
    return (
        db.query(ApprovalTask)
        .filter(
            ApprovalTask.instance_id == instance_id,
            ApprovalTask.status == TaskStatus.pending.value,
        )
        .first()
        is not None
    )


def _user_can_view_instance(db: Session, inst: ApprovalInstance, user_id: int) -> bool:
    if inst.applicant_id == user_id:
        return True
    if (
        db.query(ApprovalTask)
        .filter(ApprovalTask.instance_id == inst.id, ApprovalTask.assignee_id == user_id)
        .first()
    ):
        return True
    if (
        db.query(ApprovalCcRecord)
        .filter(ApprovalCcRecord.instance_id == inst.id, ApprovalCcRecord.user_id == user_id)
        .first()
    ):
        return True
    return False


def _user_brief(db: Session, uid: int) -> Optional[UserBrief]:
    u = db.get(User, uid)
    return UserBrief.model_validate(u) if u else None


def _user_brief_cached(db: Session, uid: int, cache: Dict[int, Optional[UserBrief]]) -> Optional[UserBrief]:
    if uid not in cache:
        cache[uid] = _user_brief(db, uid)
    return cache[uid]


def _resolve_user_brief(
    db: Session,
    uid: int,
    user_cache: Optional[Dict[int, Optional[UserBrief]]],
) -> Optional[UserBrief]:
    if user_cache is None:
        return _user_brief(db, uid)
    return _user_brief_cached(db, uid, user_cache)


def _instance_to_out(
    db: Session,
    inst: ApprovalInstance,
    *,
    user_cache: Optional[Dict[int, Optional[UserBrief]]] = None,
    cc_rows: Optional[List[ApprovalCcRecord]] = None,
) -> InstanceOut:
    tasks: List[TaskOut] = []
    for t in sorted(inst.tasks, key=lambda x: x.id):
        tasks.append(
            TaskOut(
                id=t.id,
                assignee_id=t.assignee_id,
                node_key=t.node_key,
                task_kind=getattr(t, "task_kind", None) or "normal",
                status=t.status,
                result=t.result,
                created_at=t.created_at,
                finished_at=t.finished_at,
                assignee=_resolve_user_brief(db, t.assignee_id, user_cache),
            )
        )

    logs: List[LogOut] = []
    for log in sorted(inst.logs, key=lambda x: x.id):
        logs.append(
            LogOut(
                id=log.id,
                actor_id=log.actor_id,
                node_key=log.node_key,
                action=log.action,
                comment=log.comment,
                created_at=log.created_at,
                actor=_resolve_user_brief(db, log.actor_id, user_cache),
            )
        )

    if cc_rows is None:
        cc_rows = (
            db.query(ApprovalCcRecord)
            .filter(ApprovalCcRecord.instance_id == inst.id)
            .order_by(ApprovalCcRecord.id.asc())
            .all()
        )
    cc_out: List[CcOut] = []
    for c in cc_rows:
        cc_out.append(
            CcOut(
                id=c.id,
                user_id=c.user_id,
                node_key=c.node_key,
                created_at=c.created_at,
                read_at=c.read_at,
                user=_resolve_user_brief(db, c.user_id, user_cache),
            )
        )

    tpl_name = ""
    rel = getattr(inst, "template", None)
    if rel is not None:
        tpl_name = (rel.name or "").strip()
    else:
        tpl_row = db.get(ApprovalTemplate, inst.template_id)
        tpl_name = (tpl_row.name or "").strip() if tpl_row else ""

    sn = (getattr(inst, "instance_sn", None) or "").strip()
    if not sn and inst.id:
        from app.services.instance_sn import format_instance_sn

        sn = format_instance_sn(inst)

    return InstanceOut(
        id=inst.id,
        template_id=inst.template_id,
        template_name=tpl_name,
        instance_sn=sn,
        applicant_id=inst.applicant_id,
        title=inst.title,
        form_data=json.loads(inst.form_data) if inst.form_data else {},
        status=inst.status,
        current_node_key=inst.current_node_key,
        created_at=inst.created_at,
        updated_at=inst.updated_at,
        applicant=_resolve_user_brief(db, inst.applicant_id, user_cache),
        tasks=tasks,
        logs=logs,
        cc_records=cc_out,
    )


def _load_instance(db: Session, instance_id: int) -> Optional[ApprovalInstance]:
    return (
        db.query(ApprovalInstance)
        .options(joinedload(ApprovalInstance.tasks), joinedload(ApprovalInstance.logs), joinedload(ApprovalInstance.template))
        .filter(ApprovalInstance.id == instance_id)
        .first()
    )


def _fresh_instance_out(db: Session, instance_id: int) -> InstanceOut:
    """在单事务内写完引擎变更后生成详情；避免 identity map 未带上本次 flush 的日志/任务。"""
    db.flush()
    db.expire_all()
    loaded = _load_instance(db, instance_id)
    return _instance_to_out(db, loaded)


@router.get("", response_model=List[InstanceOut])
def list_instances(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    view: Optional[str] = Query(None, description="created | todo | done | cc"),
    scope: Optional[str] = Query(
        None,
        description="兼容：my_created | my_pending | my_done | cc_my",
    ),
    page: int = Query(1, ge=1),
    page_size: int = Query(200, ge=1, le=200),
    sort: str = Query("updated_at_desc", description="一期仅支持 updated_at_desc"),
):
    if sort != "updated_at_desc":
        raise HTTPException(status_code=400, detail="不支持的 sort")

    effective_view: str
    if view is not None:
        effective_view = view
    elif scope is not None:
        mapped = _SCOPE_TO_VIEW.get(scope)
        if mapped is None:
            raise HTTPException(status_code=400, detail="不支持的 scope")
        effective_view = mapped
    else:
        effective_view = "created"

    if effective_view not in _ALLOWED_VIEWS:
        raise HTTPException(status_code=400, detail="不支持的 view")

    q = db.query(ApprovalInstance).options(
        joinedload(ApprovalInstance.tasks),
        joinedload(ApprovalInstance.logs),
        joinedload(ApprovalInstance.template),
    )
    if effective_view == "created":
        q = q.filter(ApprovalInstance.applicant_id == current.id)
    elif effective_view == "todo":
        todo_instance_ids = select(ApprovalTask.instance_id).where(
            ApprovalTask.assignee_id == current.id,
            ApprovalTask.status == TaskStatus.pending.value,
        )
        q = q.filter(ApprovalInstance.id.in_(todo_instance_ids))
    elif effective_view == "done":
        done_instance_ids = select(ApprovalTask.instance_id).where(
            ApprovalTask.assignee_id == current.id,
            ApprovalTask.status.in_((TaskStatus.approved.value, TaskStatus.rejected.value)),
        )
        q = q.filter(ApprovalInstance.id.in_(done_instance_ids))
    else:
        cc_instance_ids = select(ApprovalCcRecord.instance_id).where(ApprovalCcRecord.user_id == current.id)
        q = q.filter(ApprovalInstance.id.in_(cc_instance_ids))

    offset = (page - 1) * page_size
    rows = q.order_by(ApprovalInstance.updated_at.desc()).offset(offset).limit(page_size).all()
    if not rows:
        return []

    instance_ids = [r.id for r in rows]
    cc_all = (
        db.query(ApprovalCcRecord)
        .filter(ApprovalCcRecord.instance_id.in_(instance_ids))
        .order_by(ApprovalCcRecord.id.asc())
        .all()
    )
    cc_by_instance: Dict[int, List[ApprovalCcRecord]] = {}
    for c in cc_all:
        cc_by_instance.setdefault(c.instance_id, []).append(c)

    user_cache: Dict[int, Optional[UserBrief]] = {}
    return [
        _instance_to_out(
            db,
            r,
            user_cache=user_cache,
            cc_rows=cc_by_instance.get(r.id, []),
        )
        for r in rows
    ]


@router.post("", response_model=InstanceOut)
def create_instance(body: InstanceCreate, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    tpl = db.get(ApprovalTemplate, body.template_id)
    if tpl is None or not tpl.is_published:
        raise HTTPException(status_code=404, detail="模板不存在")
    if not user_can_see_template(tpl, current):
        raise HTTPException(status_code=404, detail="模板不存在")

    inst = ApprovalInstance(
        template_id=tpl.id,
        applicant_id=current.id,
        title=body.title.strip() or tpl.name,
        form_data=json.dumps(body.form_data, ensure_ascii=False),
        status=InstanceStatus.in_progress.value,
    )
    db.add(inst)
    db.flush()
    from app.services.instance_sn import ensure_instance_sn

    ensure_instance_sn(inst)
    db.flush()
    db.add(ApprovalLog(instance_id=inst.id, actor_id=current.id, node_key=None, action="create", comment=""))

    if body.submit:
        try:
            engine_submit_instance(db, inst, current.id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    db.commit()
    loaded = _load_instance(db, inst.id)
    return _instance_to_out(db, loaded)


@router.patch("/{instance_id}", response_model=InstanceOut)
def patch_instance(
    instance_id: int,
    body: InstancePatchBody,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    inst = _load_instance(db, instance_id)
    if inst is None:
        raise HTTPException(status_code=404, detail="单据不存在")
    if inst.applicant_id != current.id:
        raise HTTPException(status_code=403, detail="无权修改")
    if inst.status in (
        InstanceStatus.approved.value,
        InstanceStatus.rejected.value,
        InstanceStatus.withdrawn.value,
    ):
        raise HTTPException(status_code=400, detail="当前状态不可编辑")
    if _has_open_pending_task(db, inst.id):
        raise HTTPException(status_code=400, detail="当前状态不可编辑")

    if body.title is not None:
        inst.title = body.title.strip() or inst.title
    if body.form_data is not None:
        inst.form_data = json.dumps(body.form_data, ensure_ascii=False)
    inst.updated_at = datetime.utcnow()
    db.commit()
    loaded = _load_instance(db, instance_id)
    return _instance_to_out(db, loaded)


@router.get("/{instance_id}", response_model=InstanceOut)
def get_instance(instance_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    inst = _load_instance(db, instance_id)
    if inst is None:
        raise HTTPException(status_code=404, detail="单据不存在")
    if not _user_can_view_instance(db, inst, current.id):
        raise HTTPException(status_code=403, detail="无权查看")
    return _instance_to_out(db, inst)


@router.post("/{instance_id}/cc-read", response_model=InstanceOut)
def mark_cc_read(instance_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    inst = _load_instance(db, instance_id)
    if inst is None:
        raise HTTPException(status_code=404, detail="单据不存在")
    rows = (
        db.query(ApprovalCcRecord)
        .filter(ApprovalCcRecord.instance_id == instance_id, ApprovalCcRecord.user_id == current.id)
        .all()
    )
    if not rows:
        raise HTTPException(status_code=403, detail="无权标记抄送已读")
    if all(r.read_at is not None for r in rows):
        return _instance_to_out(db, inst)

    now = datetime.utcnow()
    for r in rows:
        r.read_at = now
    inst.updated_at = now
    db.add(
        ApprovalLog(
            instance_id=instance_id,
            actor_id=current.id,
            node_key=None,
            action="cc_read",
            comment="",
        )
    )
    db.commit()
    loaded = _load_instance(db, instance_id)
    return _instance_to_out(db, loaded)


@router.post("/{instance_id}/submit", response_model=InstanceOut)
def submit_draft(instance_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    inst = _load_instance(db, instance_id)
    if inst is None:
        raise HTTPException(status_code=404, detail="单据不存在")
    if inst.applicant_id != current.id:
        raise HTTPException(status_code=403, detail="无权操作")
    if inst.status != InstanceStatus.in_progress.value:
        raise HTTPException(status_code=400, detail="当前状态不可提交")
    if _has_open_pending_task(db, inst.id):
        raise HTTPException(status_code=400, detail="当前状态不可提交")

    try:
        engine_submit_instance(db, inst, current.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    db.commit()
    loaded = _load_instance(db, inst.id)
    return _instance_to_out(db, loaded)


@router.post("/{instance_id}/withdraw", response_model=InstanceOut)
def withdraw_instance_route(
    instance_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
):
    key = require_idempotency_key(idempotency_key)
    inst = _load_instance(db, instance_id)
    if inst is None:
        raise HTTPException(status_code=404, detail="单据不存在")
    if inst.applicant_id != current.id:
        raise HTTPException(status_code=403, detail="无权撤回")

    def _do() -> InstanceOut:
        try:
            engine_withdraw_instance(db, inst, current.id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _fresh_instance_out(db, instance_id)

    return run_with_idempotency(
        db,
        user_id=current.id,
        resource_type="instance",
        resource_id=instance_id,
        action="withdraw",
        idempotency_key=key,
        fn=_do,
    )


@router.post("/tasks/{task_id}/approve", response_model=InstanceOut)
def approve_task(
    task_id: int,
    body: ApproveBody,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
):
    key = require_idempotency_key(idempotency_key)
    task = db.get(ApprovalTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.assignee_id != current.id:
        raise HTTPException(status_code=403, detail="无权审批")

    def _do() -> InstanceOut:
        try:
            engine_approve_task(db, task, current.id, body.comment)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _fresh_instance_out(db, task.instance_id)

    return run_with_idempotency(
        db,
        user_id=current.id,
        resource_type="task",
        resource_id=task_id,
        action="approve",
        idempotency_key=key,
        fn=_do,
    )


@router.post("/tasks/{task_id}/reject", response_model=InstanceOut)
def reject_task(
    task_id: int,
    body: RejectBody,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
):
    key = require_idempotency_key(idempotency_key)
    task = db.get(ApprovalTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.assignee_id != current.id:
        raise HTTPException(status_code=403, detail="无权审批")

    def _do() -> InstanceOut:
        if not (body.comment or "").strip():
            raise HTTPException(status_code=400, detail="驳回原因必填")
        try:
            engine_reject_task(
                db,
                task,
                current.id,
                body.comment,
                target=body.target,
                target_node_key=body.node_key,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _fresh_instance_out(db, task.instance_id)

    return run_with_idempotency(
        db,
        user_id=current.id,
        resource_type="task",
        resource_id=task_id,
        action="reject",
        idempotency_key=key,
        fn=_do,
    )


@router.post("/tasks/{task_id}/transfer", response_model=InstanceOut)
def transfer_task(
    task_id: int,
    body: TransferBody,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
):
    key = require_idempotency_key(idempotency_key)
    task = db.get(ApprovalTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.assignee_id != current.id:
        raise HTTPException(status_code=403, detail="无权转交")

    def _do() -> InstanceOut:
        try:
            engine_transfer_task(db, task, current.id, body.to_user_id, body.comment)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _fresh_instance_out(db, task.instance_id)

    return run_with_idempotency(
        db,
        user_id=current.id,
        resource_type="task",
        resource_id=task_id,
        action="transfer",
        idempotency_key=key,
        fn=_do,
    )


@router.post("/tasks/{task_id}/add-sign", response_model=InstanceOut)
def add_sign(
    task_id: int,
    body: AddSignBody,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
):
    key = require_idempotency_key(idempotency_key)
    task = db.get(ApprovalTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.assignee_id != current.id:
        raise HTTPException(status_code=403, detail="无权加签")

    def _do() -> InstanceOut:
        try:
            engine_add_sign(db, task, current.id, body.to_user_id, body.position, body.comment)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _fresh_instance_out(db, task.instance_id)

    return run_with_idempotency(
        db,
        user_id=current.id,
        resource_type="task",
        resource_id=task_id,
        action="add_sign",
        idempotency_key=key,
        fn=_do,
    )
