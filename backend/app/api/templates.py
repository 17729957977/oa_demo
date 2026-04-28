from __future__ import annotations

import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_admin, get_current_user
from app.models import ApprovalTemplate, FlowCategory, User
from app.schemas.template import TemplateCreate, TemplateOut, TemplateUpdate
from app.seed import delete_templates_cascade
from app.services.template_flow_validate import validate_flow_dict
from app.services.template_visibility import user_can_see_template, visible_departments_list

router = APIRouter()


def _safe_list(raw: str) -> list:
    if not raw or not str(raw).strip():
        return []
    try:
        v = json.loads(raw)
        return v if isinstance(v, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def _safe_dict(raw: str) -> dict:
    if not raw or not str(raw).strip():
        return {}
    try:
        v = json.loads(raw)
        return v if isinstance(v, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _category_label(db: Session, code: str | None) -> str | None:
    if not code:
        return None
    c = db.query(FlowCategory).filter(FlowCategory.code == code).first()
    return c.label if c else code


def _category_label_map(db: Session, codes: set) -> dict[str, str]:
    clean = {c for c in codes if c}
    if not clean:
        return {}
    rows = db.query(FlowCategory).filter(FlowCategory.code.in_(clean)).all()
    return {r.code: r.label for r in rows}


def _to_out(
    db: Session,
    t: ApprovalTemplate,
    *,
    label_map: dict[str, str] | None = None,
) -> TemplateOut:
    code = getattr(t, "category_code", None)
    if code and label_map is not None:
        category_label = label_map.get(code) or code
    else:
        category_label = _category_label(db, code)
    return TemplateOut(
        id=t.id,
        name=t.name,
        description=t.description,
        form_schema=_safe_list(t.form_schema or ""),
        flow_json=_safe_dict(t.flow_json or ""),
        category_code=code,
        category_label=category_label,
        visible_departments=visible_departments_list(getattr(t, "visible_departments", None)),
        is_published=t.is_published,
        created_at=t.created_at,
    )


def _default_flow_json(db: Session) -> dict:
    u = (
        db.query(User)
        .filter(User.is_admin.is_(False))
        .order_by(User.id)
        .first()
    )
    if u is None:
        u = db.query(User).order_by(User.id).first()
    uid = int(u.id) if u else 1
    return {
        "nodes": [
            {
                "key": "step_1",
                "type": "approval",
                "name": "审批",
                "approval_mode": "or",
                "approver_type": "fixed",
                "approver_user_ids": [uid],
                "reject_policy": {"default": "applicant"},
            }
        ],
        "edges": [],
    }


@router.post("", response_model=TemplateOut, status_code=status.HTTP_201_CREATED)
def create_template(
    body: TemplateCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="模板名称不能为空")

    form_list = body.form_schema if body.form_schema is not None else []
    flow = body.flow_json if body.flow_json is not None else _default_flow_json(db)
    validate_flow_dict(flow)

    code: str | None = None
    if body.category_code is not None:
        code = (body.category_code or "").strip() or None
        if code:
            c = db.query(FlowCategory).filter(FlowCategory.code == code).first()
            if c is None:
                raise HTTPException(status_code=400, detail="无效的流程分类，请先在分类管理中维护")

    vis = json.dumps(list(body.visible_departments or []), ensure_ascii=False)

    if body.is_published:
        validate_flow_dict(flow)

    t = ApprovalTemplate(
        name=name[:128],
        description=(body.description or "")[:512],
        form_schema=json.dumps(form_list, ensure_ascii=False),
        flow_json=json.dumps(flow, ensure_ascii=False),
        category_code=code,
        visible_departments=vis,
        is_published=body.is_published,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return _to_out(db, t)


@router.get("", response_model=List[TemplateOut])
def list_templates(
    all_templates: bool = Query(False, description="管理员为 True 时返回含未发布的全部模板"),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    q = db.query(ApprovalTemplate)
    if not all_templates or not current.is_admin:
        q = q.filter(ApprovalTemplate.is_published.is_(True))
    rows = q.order_by(ApprovalTemplate.category_code.nulls_last(), ApprovalTemplate.id).all()
    visible_rows: List[ApprovalTemplate] = []
    for t in rows:
        if current.is_admin and all_templates:
            visible_rows.append(t)
            continue
        if not user_can_see_template(t, current):
            continue
        visible_rows.append(t)
    codes = {getattr(t, "category_code", None) for t in visible_rows}
    lb = _category_label_map(db, codes)
    return [_to_out(db, t, label_map=lb) for t in visible_rows]


@router.get("/{template_id}", response_model=TemplateOut)
def get_template(
    template_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    t = db.get(ApprovalTemplate, template_id)
    if t is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    if not t.is_published and not current.is_admin:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    if t.is_published and not current.is_admin and not user_can_see_template(t, current):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    return _to_out(db, t)


@router.patch("/{template_id}", response_model=TemplateOut)
def patch_template(
    template_id: int,
    body: TemplateUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    t = db.get(ApprovalTemplate, template_id)
    if t is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")

    data = body.model_dump(exclude_unset=True)

    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="模板名称不能为空")
        t.name = name[:128]

    if "description" in data:
        t.description = (data["description"] or "")[:512]

    if "form_schema" in data:
        t.form_schema = json.dumps(data["form_schema"], ensure_ascii=False)

    if "flow_json" in data:
        validate_flow_dict(data["flow_json"])
        t.flow_json = json.dumps(data["flow_json"], ensure_ascii=False)

    if "category_code" in data:
        raw = data["category_code"]
        if raw is None:
            code = None
        else:
            code = (raw or "").strip() or None
        if code:
            c = db.query(FlowCategory).filter(FlowCategory.code == code).first()
            if c is None:
                raise HTTPException(status_code=400, detail="无效的流程分类，请先在分类管理中维护")
        t.category_code = code

    if "visible_departments" in data:
        t.visible_departments = json.dumps(list(data["visible_departments"] or []), ensure_ascii=False)

    if "is_published" in data:
        if data["is_published"]:
            merged_flow = _safe_dict(t.flow_json or "")
            validate_flow_dict(merged_flow)
        t.is_published = data["is_published"]

    db.add(t)
    db.commit()
    db.refresh(t)
    return _to_out(db, t)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_template(
    template_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """删除模板及其关联申请单、任务、日志等（级联）。"""
    t = db.get(ApprovalTemplate, template_id)
    if t is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    delete_templates_cascade(db, [template_id])
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{template_id}/publish", response_model=TemplateOut)
def publish_template(
    template_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    """将当前库中已保存的流程发布（可见于发起列表）；发布前再次校验 flow_json。"""
    t = db.get(ApprovalTemplate, template_id)
    if t is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    flow = _safe_dict(t.flow_json or "")
    validate_flow_dict(flow)
    t.is_published = True
    db.add(t)
    db.commit()
    db.refresh(t)
    return _to_out(db, t)
