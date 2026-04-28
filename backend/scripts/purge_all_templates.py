"""清空数据库中全部流程模板及关联申请单。

在 backend 目录执行：
  python scripts/purge_all_templates.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.models import ApprovalTemplate
from app.seed import delete_templates_cascade


def main() -> None:
    db = SessionLocal()
    try:
        tpl_ids = [r[0] for r in db.query(ApprovalTemplate.id).all()]
        if not tpl_ids:
            print("当前没有流程模板，无需删除。")
            return
        n = delete_templates_cascade(db, tpl_ids)
        db.commit()
        print(f"已删除 {n} 个流程模板及其关联数据。")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
