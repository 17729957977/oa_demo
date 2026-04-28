"""发布/保存模板时校验 flow_json，与 workflow_engine 期望结构一致。"""

from typing import Any, Dict, List

from fastapi import HTTPException, status


def validate_flow_dict(flow: Dict[str, Any]) -> None:
    nodes = flow.get("nodes")
    if not isinstance(nodes, list) or len(nodes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="流程至少包含一个节点",
        )
    keys: List[str] = []
    for n in nodes:
        if not isinstance(n, dict):
            raise HTTPException(status_code=400, detail="流程节点格式无效")
        key = n.get("key")
        if not key or not isinstance(key, str):
            raise HTTPException(status_code=400, detail="每个节点必须有字符串 key")
        if key in keys:
            raise HTTPException(status_code=400, detail=f"节点 key 重复: {key}")
        keys.append(key)
        t = (n.get("type") or "approval").lower()
        if t in ("cc", "end", "start"):
            continue
        ids = n.get("approver_user_ids") or []
        if not isinstance(ids, list) or len(ids) == 0:
            name = n.get("name") or key
            raise HTTPException(
                status_code=400,
                detail=f"审批节点「{name}」须至少指定一名审批人",
            )
