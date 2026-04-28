from pathlib import Path
from typing import List

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.data.address_book import flat_address_book_entries
from app.database import Base, SessionLocal, engine
from app.models import (
    ApprovalCcRecord,
    ApprovalIdempotencyRecord,
    ApprovalInstance,
    ApprovalLog,
    ApprovalTask,
    ApprovalTemplate,
    FlowCategory,
    Notification,
    User,
)
from app.security import hash_password

# 历史种子写入的演示模板；启动时删除，避免「发起申请」出现示例流程。
LEGACY_DEMO_TEMPLATE_NAMES = (
    "宝中 技术Aj流程",
    "宝中 技术Bj流程",
    "宝中 技术Cj流程",
    "宝中 技术Dj流程",
)

# pytest 与开发共用同一 SQLite 时，接口测试会留下同名模板；启动时按名称清理。
PYTEST_TEMPLATE_NAMES = (
    "测试用已发布模板",
    "抄送审计测模板",
    "串签撤回测模板",
)


def _needs_reset() -> bool:
    inspector = inspect(engine)
    if "approval_instances" not in inspector.get_table_names():
        return False
    columns = {c["name"] for c in inspector.get_columns("approval_instances")}
    if "current_node_key" not in columns:
        return True
    if "approval_tasks" in inspector.get_table_names():
        tc = {c["name"] for c in inspector.get_columns("approval_tasks")}
        if "task_kind" not in tc:
            return True
    if "approval_cc_records" not in inspector.get_table_names():
        return True
    cc_cols = {c["name"] for c in inspector.get_columns("approval_cc_records")}
    if "read_at" not in cc_cols:
        return True
    if "users" in inspector.get_table_names():
        uc = {c["name"] for c in inspector.get_columns("users")}
        if "is_admin" not in uc:
            return True
    if "approval_logs" in inspector.get_table_names():
        lc = {c["name"] for c in inspector.get_columns("approval_logs")}
        if "trace_id" not in lc:
            return True
    return False


def _ensure_instance_sn_column() -> None:
    """SQLite 无 Alembic 时幂等补列并回填旧数据。"""
    inspector = inspect(engine)
    if "approval_instances" not in inspector.get_table_names():
        return
    cols = {c["name"] for c in inspector.get_columns("approval_instances")}
    with engine.begin() as conn:
        if "instance_sn" not in cols:
            conn.execute(text("ALTER TABLE approval_instances ADD COLUMN instance_sn VARCHAR(32) DEFAULT ''"))
    from app.services.instance_sn import format_instance_sn

    db = SessionLocal()
    try:
        for inst in db.query(ApprovalInstance).all():
            if getattr(inst, "instance_sn", None) and str(inst.instance_sn).strip():
                continue
            if inst.id:
                inst.instance_sn = format_instance_sn(inst)
        db.commit()
    finally:
        db.close()


def _ensure_approval_template_extra_columns() -> None:
    """SQLite 无 Alembic 时幂等补列。"""
    inspector = inspect(engine)
    if "approval_templates" not in inspector.get_table_names():
        return
    cols = {c["name"] for c in inspector.get_columns("approval_templates")}
    with engine.begin() as conn:
        if "category_code" not in cols:
            conn.execute(text("ALTER TABLE approval_templates ADD COLUMN category_code VARCHAR(32)"))
        if "visible_departments" not in cols:
            conn.execute(text("ALTER TABLE approval_templates ADD COLUMN visible_departments TEXT DEFAULT '[]'"))


def _ensure_flow_categories(db) -> None:
    defaults = [
        ("A", "A类", 10),
        ("B", "B类", 20),
        ("C", "C类", 30),
        ("D", "D类", 40),
    ]
    for code, label, sort in defaults:
        if db.query(FlowCategory).filter(FlowCategory.code == code).first() is None:
            db.add(FlowCategory(code=code, label=label, sort_order=sort))


def delete_templates_cascade(db: Session, tpl_ids: List[int]) -> int:
    """删除指定模板及其关联实例、任务、日志等；返回删除的模板数量。"""
    if not tpl_ids:
        return 0
    inst_ids = [r[0] for r in db.query(ApprovalInstance.id).filter(ApprovalInstance.template_id.in_(tpl_ids)).all()]
    if inst_ids:
        task_ids = [r[0] for r in db.query(ApprovalTask.id).filter(ApprovalTask.instance_id.in_(inst_ids)).all()]
        if task_ids:
            db.query(ApprovalIdempotencyRecord).filter(
                ApprovalIdempotencyRecord.resource_type == "task",
                ApprovalIdempotencyRecord.resource_id.in_(task_ids),
            ).delete(synchronize_session=False)
        db.query(ApprovalIdempotencyRecord).filter(
            ApprovalIdempotencyRecord.resource_type == "instance",
            ApprovalIdempotencyRecord.resource_id.in_(inst_ids),
        ).delete(synchronize_session=False)
        db.query(ApprovalTask).filter(ApprovalTask.instance_id.in_(inst_ids)).delete(synchronize_session=False)
        db.query(ApprovalLog).filter(ApprovalLog.instance_id.in_(inst_ids)).delete(synchronize_session=False)
        db.query(ApprovalCcRecord).filter(ApprovalCcRecord.instance_id.in_(inst_ids)).delete(synchronize_session=False)
        db.query(Notification).filter(Notification.instance_id.in_(inst_ids)).delete(synchronize_session=False)
        db.query(ApprovalInstance).filter(ApprovalInstance.id.in_(inst_ids)).delete(synchronize_session=False)
    db.query(ApprovalTemplate).filter(ApprovalTemplate.id.in_(tpl_ids)).delete(synchronize_session=False)
    return len(tpl_ids)


def _purge_legacy_demo_templates(db) -> None:
    """移除历史演示模板及其单据，使「发起申请」仅出现管理员在流程设计中发布的内容。"""
    tpl_ids = [
        r[0]
        for r in db.query(ApprovalTemplate.id)
        .filter(ApprovalTemplate.name.in_(LEGACY_DEMO_TEMPLATE_NAMES))
        .all()
    ]
    delete_templates_cascade(db, tpl_ids)


def _ensure_demo_admin_profile(db: Session) -> None:
    """演示账号登录名仍为 demo，展示姓名与公司（部门）与产品约定一致。"""
    u = db.query(User).filter(User.username == "demo").first()
    if u is None:
        return
    u.name = "章魏康"
    u.department_name = "东金创投"


def _purge_pytest_residual_templates(db: Session) -> None:
    """删除 pytest 在共享库中创建的模板（名称与 tests/conftest 等一致）。"""
    tpl_ids = [
        r[0]
        for r in db.query(ApprovalTemplate.id).filter(ApprovalTemplate.name.in_(PYTEST_TEMPLATE_NAMES)).all()
    ]
    delete_templates_cascade(db, tpl_ids)


def _sync_address_book_users(db: Session) -> None:
    """将非管理员用户与通讯录对齐（顺序与 id：管理员后为通讯录扁平顺序）。"""
    entries = flat_address_book_entries()
    admin = db.query(User).filter(User.is_admin.is_(True)).order_by(User.id).first()
    demo_hash = admin.password_hash if admin else hash_password("demo123")
    workers: List[User] = db.query(User).filter(User.is_admin.is_(False)).order_by(User.id).all()

    for i, (dept, name) in enumerate(entries):
        username = f"abook_{i + 1:03d}"
        if i < len(workers):
            w = workers[i]
            w.username = username
            w.email = f"{username}@oa.local"
            w.name = name
            w.department_name = dept
            w.employee_no = f"AB{i + 1:04d}"
        else:
            db.add(
                User(
                    username=username,
                    email=f"{username}@oa.local",
                    name=name,
                    department_name=dept,
                    employee_no=f"AB{i + 1:04d}",
                    password_hash=demo_hash,
                )
            )
    db.flush()


def run_seed() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    if _needs_reset():
        Base.metadata.drop_all(bind=engine)

    Base.metadata.create_all(bind=engine)
    _ensure_approval_template_extra_columns()
    _ensure_instance_sn_column()

    db = SessionLocal()
    try:
        _ensure_flow_categories(db)
        if db.query(User).count() > 0:
            _sync_address_book_users(db)
            _purge_legacy_demo_templates(db)
            _purge_pytest_residual_templates(db)
            _ensure_demo_admin_profile(db)
            db.commit()
            return

        demo_hash = hash_password("demo123")
        entries = flat_address_book_entries()

        admin = User(
            username="demo",
            email="demo@example.com",
            name="章魏康",
            department_name="东金创投",
            employee_no="E0",
            password_hash=demo_hash,
            is_admin=True,
        )
        db.add(admin)
        db.flush()

        for i, (dept, name) in enumerate(entries):
            username = f"abook_{i + 1:03d}"
            db.add(
                User(
                    username=username,
                    email=f"{username}@oa.local",
                    name=name,
                    department_name=dept,
                    employee_no=f"AB{i + 1:04d}",
                    password_hash=demo_hash,
                )
            )

        _purge_legacy_demo_templates(db)
        _purge_pytest_residual_templates(db)
        db.commit()
    finally:
        db.close()
