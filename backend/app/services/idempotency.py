"""写操作幂等：依赖 Idempotency-Key 与持久化记录，重复请求回放首次结果。"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Callable, Optional

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.error_envelope import error_envelope
from app.models.approval import ApprovalIdempotencyRecord
from app.schemas.instance import InstanceOut

_PENDING_HTTP_STATUS = 0

# 仅回放最近 24 小时内的记录；过期行删除后可重新执行业务并写入新记录
_IDEMPOTENCY_TTL = timedelta(hours=24)


def _replay_cutoff_utc() -> datetime:
    return datetime.utcnow() - _IDEMPOTENCY_TTL


def _idempotency_scope_filters(
    user_id: int,
    resource_type: str,
    resource_id: int,
    action: str,
    idempotency_key: str,
):
    return (
        ApprovalIdempotencyRecord.user_id == user_id,
        ApprovalIdempotencyRecord.resource_type == resource_type,
        ApprovalIdempotencyRecord.resource_id == resource_id,
        ApprovalIdempotencyRecord.action == action,
        ApprovalIdempotencyRecord.idempotency_key == idempotency_key,
    )


def _delete_expired_idempotency(
    db: Session,
    *,
    user_id: int,
    resource_type: str,
    resource_id: int,
    action: str,
    idempotency_key: str,
    cutoff: datetime,
) -> None:
    flt = _idempotency_scope_filters(user_id, resource_type, resource_id, action, idempotency_key)
    db.query(ApprovalIdempotencyRecord).filter(
        *flt,
        ApprovalIdempotencyRecord.created_at < cutoff,
    ).delete(synchronize_session=False)


def require_idempotency_key(header_value: Optional[str]) -> str:
    if header_value is None or not str(header_value).strip():
        raise HTTPException(status_code=400, detail="缺少 Idempotency-Key 请求头")
    key = header_value.strip()
    if len(key) > 128:
        raise HTTPException(status_code=400, detail="Idempotency-Key 过长")
    return key


def run_with_idempotency(
    db: Session,
    *,
    user_id: int,
    resource_type: str,
    resource_id: int,
    action: str,
    idempotency_key: str,
    fn: Callable[[], InstanceOut],
) -> JSONResponse:
    cutoff = _replay_cutoff_utc()
    flt = _idempotency_scope_filters(user_id, resource_type, resource_id, action, idempotency_key)
    existing = (
        db.query(ApprovalIdempotencyRecord)
        .filter(
            *flt,
            ApprovalIdempotencyRecord.created_at >= cutoff,
        )
        .first()
    )
    if existing is not None:
        if existing.http_status == _PENDING_HTTP_STATUS:
            raise HTTPException(status_code=409, detail="相同幂等请求正在处理中")
        return JSONResponse(
            status_code=existing.http_status,
            content=json.loads(existing.response_body),
        )

    _delete_expired_idempotency(
        db,
        user_id=user_id,
        resource_type=resource_type,
        resource_id=resource_id,
        action=action,
        idempotency_key=idempotency_key,
        cutoff=cutoff,
    )

    row = ApprovalIdempotencyRecord(
        user_id=user_id,
        resource_type=resource_type,
        resource_id=resource_id,
        action=action,
        idempotency_key=idempotency_key,
        http_status=_PENDING_HTTP_STATUS,
        response_body="{}",
    )
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        _delete_expired_idempotency(
            db,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            idempotency_key=idempotency_key,
            cutoff=cutoff,
        )
        row2 = (
            db.query(ApprovalIdempotencyRecord)
            .filter(
                *flt,
                ApprovalIdempotencyRecord.created_at >= cutoff,
            )
            .first()
        )
        if row2 is None:
            raise
        if row2.http_status == _PENDING_HTTP_STATUS:
            raise HTTPException(status_code=409, detail="相同幂等请求正在处理中")
        return JSONResponse(
            status_code=row2.http_status,
            content=json.loads(row2.response_body),
        )

    try:
        out = fn()
    except HTTPException as e:
        payload = jsonable_encoder(error_envelope(e.status_code, e.detail))
        row.http_status = e.status_code
        row.response_body = json.dumps(payload, ensure_ascii=False)
        db.commit()
        return JSONResponse(status_code=e.status_code, content=payload)
    except ValueError as e:
        payload = jsonable_encoder(error_envelope(400, str(e)))
        row.http_status = 400
        row.response_body = json.dumps(payload, ensure_ascii=False)
        db.commit()
        return JSONResponse(status_code=400, content=payload)

    payload = out.model_dump(mode="json")
    row.http_status = 200
    row.response_body = json.dumps(payload, ensure_ascii=False)
    db.commit()
    return JSONResponse(status_code=200, content=payload)
