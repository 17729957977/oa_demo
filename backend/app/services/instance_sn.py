"""申请单对外展示编号：每条提交唯一，格式 SP{YYYYMMDD}-{id:06d}。"""

from __future__ import annotations

from datetime import datetime

from app.models import ApprovalInstance


def format_instance_sn(inst: ApprovalInstance) -> str:
    created = inst.created_at or datetime.utcnow()
    d = created.strftime("%Y%m%d")
    return f"SP{d}-{inst.id:06d}"


def ensure_instance_sn(inst: ApprovalInstance) -> None:
    if inst.id and (not getattr(inst, "instance_sn", None) or not str(inst.instance_sn).strip()):
        inst.instance_sn = format_instance_sn(inst)
