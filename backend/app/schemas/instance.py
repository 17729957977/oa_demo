from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.auth import UserBrief


class InstanceCreate(BaseModel):
    template_id: int
    title: str
    form_data: dict = Field(default_factory=dict)
    submit: bool = False


class TaskOut(BaseModel):
    id: int
    assignee_id: int
    node_key: str
    task_kind: str = "normal"
    status: str
    result: Optional[str]
    created_at: datetime
    finished_at: Optional[datetime]
    assignee: Optional[UserBrief] = None

    class Config:
        from_attributes = True


class LogOut(BaseModel):
    id: int
    actor_id: int
    node_key: Optional[str]
    action: str
    comment: str
    created_at: datetime
    actor: Optional[UserBrief] = None

    class Config:
        from_attributes = True


class CcOut(BaseModel):
    id: int
    user_id: int
    node_key: str
    created_at: datetime
    read_at: Optional[datetime] = None
    user: Optional[UserBrief] = None

    class Config:
        from_attributes = True


class InstanceOut(BaseModel):
    id: int
    template_id: int
    template_name: str = Field(default="", description="关联模板名称，列表等展示「姓名-流程名」")
    instance_sn: str = Field(default="", description="审批编号，每条申请唯一")
    applicant_id: int
    title: str
    form_data: dict
    status: str
    current_node_key: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    applicant: Optional[UserBrief] = None
    tasks: List[TaskOut] = Field(default_factory=list)
    logs: List[LogOut] = Field(default_factory=list)
    cc_records: List[CcOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


class ApproveBody(BaseModel):
    comment: str = ""


class RejectBody(BaseModel):
    comment: str = ""
    target: Optional[Literal["end", "applicant", "previous", "node"]] = None
    node_key: Optional[str] = None


class TransferBody(BaseModel):
    to_user_id: int
    comment: str = ""


class AddSignBody(BaseModel):
    to_user_id: int
    position: Literal["before", "after"] = "before"
    comment: str = ""


class InstancePatchBody(BaseModel):
    title: Optional[str] = None
    form_data: Optional[dict] = None
