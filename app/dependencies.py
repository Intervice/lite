from fastapi import Cookie, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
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

def get_any_user(
    access_token: str | None = Cookie(None),
    db: Session = Depends(get_db),
) -> User | None:
    try:
        return get_current_user(access_token=access_token, db=db)
    except HTTPException:
        return None

def master_require(current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.MASTER:
        return current_user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access forbidden for this page"
    )

def user_require(current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.CLIENT:
        return current_user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access forbidden for this page"
    )
    
def admin_require(current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.ADMIN:
        return current_user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access forbidden for this page"
    )
    
def guest_require(
    access_token: str | None = Cookie(None),
    db: Session = Depends(get_db)):
    if not access_token:
        return 
        
    user_id = decode_token(access_token)
    if not user_id:
        return
    
    user = db.get(User, user_id)
    if user:
        raise HTTPException(status_code=303, headers={"Location": "/user/profile/"})

