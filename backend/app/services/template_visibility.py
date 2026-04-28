import json
from typing import Any, List

from app.models import ApprovalTemplate, User


def visible_departments_list(raw: Any) -> List[str]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    try:
        v = json.loads(raw) if isinstance(raw, str) else []
        if not isinstance(v, list):
            return []
        return [str(x).strip() for x in v if str(x).strip()]
    except (json.JSONDecodeError, TypeError):
        return []


def user_can_see_template(tpl: ApprovalTemplate, user: User) -> bool:
    """管理员不受限；visible 为空表示全员可见；否则仅列表内部门可见。"""
    if user.is_admin:
        return True
    deps = visible_departments_list(getattr(tpl, "visible_departments", None))
    if not deps:
        return True
    ud = (user.department_name or "").strip()
    return ud in deps
