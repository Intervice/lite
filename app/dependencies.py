from fastapi import Cookie, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.security import decode_token

def get_current_user(
    access_token: str | None = Cookie(None),
    db: Session = Depends(get_db)):
    if not access_token:
        raise HTTPException(status_code=401, detail="Не авторизовано")

    user_id = decode_token(access_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Недійсний або прострочений токен")

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Користувача не знайдено")

    return user

def master_require(current_user: User = Depends(get_current_user)):
    if not current_user.is_support:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden for this page"
        )
    return current_user

# def role_require(*allowed_roles):
#     def role_checker(current_user: Session = Depends(get_current_user)):
#         if current_user.
#         return
#     return role_checker
