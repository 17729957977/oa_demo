from typing import Optional

from pydantic import BaseModel, Field


class FlowCategoryOut(BaseModel):
    id: int
    code: str
    label: str
    sort_order: int

    class Config:
        from_attributes = True


class FlowCategoryCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=32)
    label: str = Field(..., min_length=1, max_length=64)
    sort_order: int = 0


class FlowCategoryPatch(BaseModel):
    label: Optional[str] = Field(None, min_length=1, max_length=64)
    sort_order: Optional[int] = None
