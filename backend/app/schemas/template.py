from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TemplateOut(BaseModel):
    id: int
    name: str
    description: str
    form_schema: list = Field(default_factory=list)
    flow_json: dict = Field(default_factory=dict)
    category_code: Optional[str] = None
    category_label: Optional[str] = None
    visible_departments: List[str] = Field(default_factory=list)
    is_published: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TemplateCreate(BaseModel):
    """管理员新建模板；流程设计页「新建流程」入口。"""

    name: str = Field(..., min_length=1, max_length=128)
    description: str = ""
    form_schema: Optional[List[Dict[str, Any]]] = None
    flow_json: Optional[Dict[str, Any]] = None
    category_code: Optional[str] = None
    visible_departments: Optional[List[str]] = None
    is_published: bool = False


class TemplateUpdate(BaseModel):
    """管理员更新模板；请求体中未出现的字段不修改；显式传入的字段（含 null）会按值更新。"""

    name: Optional[str] = None
    description: Optional[str] = None
    form_schema: Optional[List[Dict[str, Any]]] = None
    flow_json: Optional[Dict[str, Any]] = None
    category_code: Optional[str] = None
    visible_departments: Optional[List[str]] = None
    is_published: Optional[bool] = None
