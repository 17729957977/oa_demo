from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import ApprovalCcRecord, ApprovalInstance, ApprovalLog, ApprovalTask, User
from app.schemas.audit import AuditLogRow
from app.schemas.auth import UserBrief

router = APIRouter()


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


@router.get("/audit-logs", response_model=List[AuditLogRow])
def list_audit_logs(
    instance_id: Optional[int] = None,
    operator_id: Optional[int] = Query(None, description="按操作人（actor）过滤"),
    applicant_id: Optional[int] = Query(None, description="按发起人过滤"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not user.is_admin:
        if operator_id is not None and operator_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权按他人操作人查询")
        if applicant_id is not None and applicant_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权按他人发起人查询")

    if instance_id is not None:
        inst = db.get(ApprovalInstance, instance_id)
        if inst is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="实例不存在")
        if not user.is_admin and not _user_can_view_instance(db, inst, user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权查看该实例审计")

    q = db.query(ApprovalLog).join(ApprovalInstance, ApprovalLog.instance_id == ApprovalInstance.id)

    if not user.is_admin:
        q = q.filter(
            or_(
                ApprovalInstance.applicant_id == user.id,
                ApprovalInstance.id.in_(
                    select(ApprovalTask.instance_id).where(ApprovalTask.assignee_id == user.id)
                ),
                ApprovalInstance.id.in_(
                    select(ApprovalCcRecord.instance_id).where(ApprovalCcRecord.user_id == user.id)
                ),
            )
        )

    if instance_id is not None:
        q = q.filter(ApprovalLog.instance_id == instance_id)
    if operator_id is not None:
        q = q.filter(ApprovalLog.actor_id == operator_id)
    if applicant_id is not None:
        q = q.filter(ApprovalInstance.applicant_id == applicant_id)

    q = q.order_by(ApprovalLog.id.desc())
    offset = (page - 1) * page_size
    rows = q.offset(offset).limit(page_size).all()

    cache: dict[int, Optional[UserBrief]] = {}
    out: List[AuditLogRow] = []
    for log in rows:
        if log.actor_id not in cache:
            cache[log.actor_id] = _user_brief(db, log.actor_id)
        out.append(
            AuditLogRow(
                id=log.id,
                instance_id=log.instance_id,
                actor_id=log.actor_id,
                node_key=log.node_key,
                action=log.action,
                comment=log.comment,
                created_at=log.created_at,
                trace_id=log.trace_id or "",
                before_status=log.before_status or "",
                after_status=log.after_status or "",
                operator_role=log.operator_role or "",
                ip=log.ip or "",
                user_agent=log.user_agent or "",
                payload_snapshot=log.payload_snapshot or "{}",
                actor=cache[log.actor_id],
            )
        )
    return out
