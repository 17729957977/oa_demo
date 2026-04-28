from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.user import User


class InstanceStatus(str, enum.Enum):
    """一期与方案文档 5.6 对齐；无 draft，发起后为 in_progress。"""

    in_progress = "in_progress"
    approved = "approved"
    rejected = "rejected"
    withdrawn = "withdrawn"


class TaskStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    withdrawn = "withdrawn"


class ApprovalTemplate(Base):
    __tablename__ = "approval_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(String(512), default="")
    form_schema: Mapped[str] = mapped_column(Text)
    flow_json: Mapped[str] = mapped_column(Text)
    category_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, index=True)
    visible_departments: Mapped[str] = mapped_column(Text, default="[]")
    is_published: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    instances: Mapped[list["ApprovalInstance"]] = relationship("ApprovalInstance", back_populates="template")


class ApprovalInstance(Base):
    __tablename__ = "approval_instances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("approval_templates.id"), index=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    # 对外审批编号，全局唯一（含日期与库内 id）
    instance_sn: Mapped[str] = mapped_column(String(32), default="", index=True)
    form_data: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), index=True, default=InstanceStatus.in_progress.value)
    current_node_key: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    template: Mapped["ApprovalTemplate"] = relationship("ApprovalTemplate", back_populates="instances")
    applicant: Mapped["User"] = relationship("User", foreign_keys=[applicant_id])
    tasks: Mapped[list["ApprovalTask"]] = relationship("ApprovalTask", back_populates="instance")
    logs: Mapped[list["ApprovalLog"]] = relationship("ApprovalLog", back_populates="instance")


class ApprovalTask(Base):
    __tablename__ = "approval_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instance_id: Mapped[int] = mapped_column(ForeignKey("approval_instances.id"), index=True)
    assignee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    node_key: Mapped[str] = mapped_column(String(64), index=True)
    task_kind: Mapped[str] = mapped_column(String(32), default="normal")  # normal | add_sign
    task_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default=TaskStatus.pending.value)
    result: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    instance: Mapped["ApprovalInstance"] = relationship("ApprovalInstance", back_populates="tasks")
    assignee: Mapped["User"] = relationship("User", foreign_keys=[assignee_id])


class ApprovalLog(Base):
    __tablename__ = "approval_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instance_id: Mapped[int] = mapped_column(ForeignKey("approval_instances.id"), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    node_key: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    action: Mapped[str] = mapped_column(String(64))
    comment: Mapped[str] = mapped_column(String(2000), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    trace_id: Mapped[str] = mapped_column(String(64), default="")
    before_status: Mapped[str] = mapped_column(String(32), default="")
    after_status: Mapped[str] = mapped_column(String(32), default="")
    operator_role: Mapped[str] = mapped_column(String(32), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    user_agent: Mapped[str] = mapped_column(String(512), default="")
    payload_snapshot: Mapped[str] = mapped_column(Text, default="{}")

    instance: Mapped["ApprovalInstance"] = relationship("ApprovalInstance", back_populates="logs")


class ApprovalCcRecord(Base):
    __tablename__ = "approval_cc_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instance_id: Mapped[int] = mapped_column(ForeignKey("approval_instances.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    node_key: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class ApprovalIdempotencyRecord(Base):
    """同一用户、资源、动作与 Idempotency-Key 仅处理一次；重复请求回放首次 HTTP 状态与 body。"""

    __tablename__ = "approval_idempotency_records"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "resource_type",
            "resource_id",
            "action",
            "idempotency_key",
            name="uq_approval_idempotency_scope",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    resource_type: Mapped[str] = mapped_column(String(16), index=True)
    resource_id: Mapped[int] = mapped_column(Integer, index=True)
    action: Mapped[str] = mapped_column(String(32), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(128))
    http_status: Mapped[int] = mapped_column(Integer)
    response_body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    type: Mapped[str] = mapped_column(String(64), index=True)
    instance_id: Mapped[Optional[int]] = mapped_column(ForeignKey("approval_instances.id"), nullable=True, index=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
