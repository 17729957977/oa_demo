from typing import List

from pydantic import BaseModel


class AddressBookMemberOut(BaseModel):
    id: int
    name: str
    username: str
    department_name: str
    employee_no: str


class AddressBookDepartmentOut(BaseModel):
    name: str
    members: List[AddressBookMemberOut]


class AddressBookOut(BaseModel):
    departments: List[AddressBookDepartmentOut]
