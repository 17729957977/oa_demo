from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_admin, get_current_user
from app.models import ApprovalTemplate, FlowCategory, User
from app.schemas.flow_category import FlowCategoryCreate, FlowCategoryOut, FlowCategoryPatch

router = APIRouter()


@router.get("", response_model=List[FlowCategoryOut])
def list_flow_categories(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(FlowCategory).order_by(FlowCategory.sort_order, FlowCategory.id).all()


@router.post("", response_model=FlowCategoryOut, status_code=status.HTTP_201_CREATED)
def create_flow_category(
    body: FlowCategoryCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    code = body.code.strip()
    if not code:
        raise HTTPException(status_code=400, detail="分类代码不能为空")
    if db.query(FlowCategory).filter(FlowCategory.code == code).first():
        raise HTTPException(status_code=400, detail="分类代码已存在")
    row = FlowCategory(code=code, label=body.label.strip()[:64], sort_order=body.sort_order)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch("/{category_id}", response_model=FlowCategoryOut)
def patch_flow_category(
    category_id: int,
    body: FlowCategoryPatch,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    row = db.get(FlowCategory, category_id)
    if row is None:
        raise HTTPException(status_code=404, detail="分类不存在")
    if body.label is not None:
        row.label = body.label.strip()[:64]
    if body.sort_order is not None:
        row.sort_order = body.sort_order
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flow_category(
    category_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    row = db.get(FlowCategory, category_id)
    if row is None:
        raise HTTPException(status_code=404, detail="分类不存在")
    in_use = (
        db.query(ApprovalTemplate)
        .filter(ApprovalTemplate.category_code == row.code)
        .first()
    )
    if in_use is not None:
        raise HTTPException(status_code=400, detail="仍有流程模板使用该分类，无法删除")
    db.delete(row)
    db.commit()
    return None
