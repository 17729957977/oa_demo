from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LogoutResponse(BaseModel):
    ok: bool = True


class UserBrief(BaseModel):
    id: int
    username: str
    email: str
    name: str
    department_name: str
    employee_no: str
    is_admin: bool = False

    class Config:
        from_attributes = True
