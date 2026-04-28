from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.auth import UserBrief


class AuditLogRow(BaseModel):
    id: int
    instance_id: int
    actor_id: int
    node_key: Optional[str]
    action: str
    comment: str
    created_at: datetime
    trace_id: str = ""
    before_status: str = ""
    after_status: str = ""
    operator_role: str = ""
    ip: str = ""
    user_agent: str = ""
    payload_snapshot: str = "{}"
    actor: Optional[UserBrief] = None

    class Config:
        from_attributes = True
