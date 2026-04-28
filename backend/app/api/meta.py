from pydantic import BaseModel

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.data.address_book import CANONICAL_DEPARTMENTS, MEMBERS_BY_DEPARTMENT
from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.address_book import AddressBookDepartmentOut, AddressBookMemberOut, AddressBookOut


class DepartmentsOut(BaseModel):
    departments: list[str]


router = APIRouter()


@router.get("/departments", response_model=DepartmentsOut)
def list_departments(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """优先返回通讯录标准部门顺序；并并入库中其它部门名。"""
    seen: set[str] = set()
    ordered: list[str] = []
    for d in CANONICAL_DEPARTMENTS:
        if d not in seen:
            seen.add(d)
            ordered.append(d)
    rows = db.query(User.department_name).filter(User.department_name.isnot(None)).all()
    extra: list[str] = []
    for (name,) in rows:
        n = (name or "").strip()
        if n and n not in seen:
            seen.add(n)
            extra.append(n)
    extra.sort()
    return DepartmentsOut(departments=ordered + extra)


@router.get("/address-book", response_model=AddressBookOut)
def get_address_book(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """按部门分组的通讯录；人员与库中用户按「部门+姓名」匹配。"""
    departments: list[AddressBookDepartmentOut] = []
    for dept in CANONICAL_DEPARTMENTS:
        members_out: list[AddressBookMemberOut] = []
        for name in MEMBERS_BY_DEPARTMENT.get(dept, []):
            u = (
                db.query(User)
                .filter(User.department_name == dept, User.name == name)
                .first()
            )
            if u is None:
                continue
            members_out.append(
                AddressBookMemberOut(
                    id=u.id,
                    name=u.name,
                    username=u.username,
                    department_name=u.department_name or dept,
                    employee_no=u.employee_no or "",
                )
            )
        departments.append(AddressBookDepartmentOut(name=dept, members=members_out))
    return AddressBookOut(departments=departments)
