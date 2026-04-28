from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.auth import LoginRequest, LogoutResponse, TokenResponse, UserBrief
from app.security import create_access_token, verify_password

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserBrief)
def me(current: User = Depends(get_current_user)):
    return UserBrief.model_validate(current)


@router.post("/refresh", response_model=TokenResponse)
def refresh(current: User = Depends(get_current_user)):
    """无状态 JWT：用当前有效 access token 换取新 access token（延长会话）。"""
    return TokenResponse(access_token=create_access_token(str(current.id)))


@router.post("/logout", response_model=LogoutResponse)
def logout(current: User = Depends(get_current_user)):
    """无状态 JWT：服务端仅确认鉴权成功；客户端丢弃令牌即可。"""
    return LogoutResponse()
