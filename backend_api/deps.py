from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User

from .security import decode_token


@dataclass
class CurrentUser:
    id: int
    role: str
    branch_id: int | None


def _parse_auth_header(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Thiếu Authorization header")
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authorization header không hợp lệ")
    return parts[1]


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> CurrentUser:
    token = _parse_auth_header(authorization)
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Loại token không hợp lệ")
    user_id = int(payload.get("sub", "0"))
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Người dùng không tồn tại hoặc đã khóa")
    return CurrentUser(id=user.id, role=user.role, branch_id=user.branch_id)


def require_roles(roles: list[str]):
    def _inner(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền truy cập")
        return user

    return _inner


def enforce_branch_scope(user: CurrentUser, branch_id: int) -> None:
    if user.role == "ADMIN":
        return
    if user.branch_id is None or int(user.branch_id) != int(branch_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền với chi nhánh này")
