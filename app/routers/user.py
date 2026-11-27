from fastapi import APIRouter, Depends, Form, Request, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from urllib.parse import urlencode, quote

from app.database import get_db
from app.models.user import User 
from app.security import hash_password, check_password, create_token, decode_token
from app.routers import templates

router = APIRouter(prefix="/user", tags=["user"])

@router.get("/register")
async def register_get(
    request: Request,
    error: str | None = Query(None),
    notification: str | None = Query(None),
    ):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={
            "error": error,
            "notification": notification
        }
    )
    
@router.post("/register")
async def register_user(
    request: Request,
    db: Session = Depends(get_db),
    username: str = Form(..., max_length=50),
    password: str = Form(..., max_length=50),
    ):
    username_taken = db.scalar(select(User).where(User.username == username))
    if username_taken:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Username is taken"}
        )
    new_user = User(username=username, hashed_password=hash_password(password))
    db.add(new_user)
    db.commit()
    return RedirectResponse("/user/login", status_code=303)

@router.get("/login")
async def login_get(
    request: Request,
    error: str | None = Query(None),
    notification: str | None = Query(None),
    ):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "error": error,
            "notification": notification
        }
    )

@router.post("/login")
async def login_user(
    request: Request,
    db: Session = Depends(get_db),
    username: str = Form(..., max_length=50),
    password: str = Form(..., max_length=50),
    ):
    user = db.scalar(select(User).where(User.username == username))
    if not user or not check_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Wrong username or password"}
        )
    
    token = create_token(user.id)
    params = urlencode({"notification": "Successfully logged in"})
    response = RedirectResponse(url=f"/tickets?{params}", status_code=303)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=60 * 5
    )
    return response

@router.post("/logout")
async def logout_user():
    params = urlencode({"notification": "Successfully logged out"})
    response = RedirectResponse(f"/user/login?{params}", status_code=303)
    response.delete_cookie(key="access_token")
    return response

