from fastapi import APIRouter, Depends, Form, Request, Query, Path
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from urllib.parse import urlencode, quote

from app.database import get_db
from app.models.user import User, UserRole 
from app.models.ticket import Ticket, TicketStatus
from app.security import (ACCESS_TOKEN_EXPIRE, hash_password, check_password, 
                          create_token, decode_token)
from app.routers import templates
from app.dependencies import (get_current_user, user_require, admin_require, 
                              master_require, guest_require)

router = APIRouter(prefix="/user", tags=["user"])

@router.get("/register")
async def register_get(
    request: Request,
    error: str | None = Query(None),
    notification: str | None = Query(None),
    current_user: User = Depends(guest_require),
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
    params = urlencode({"notification": "Account created. Log in"})
    response = RedirectResponse(f"/user/login?{params}", status_code=303)
    # /user/login
    # /user/login?notification=Account created. Log in
    # key=value&key2=value2
    return response

@router.get("/login")
async def login_get(
    request: Request,
    error: str | None = Query(None),
    notification: str | None = Query(None),
    current_user: User = Depends(guest_require),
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
    response = RedirectResponse(url=f"/user/profile?{params}", status_code=303)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=int(ACCESS_TOKEN_EXPIRE.total_seconds()),
    )
    return response

@router.post("/logout")
async def logout_user(
    current_user: User = Depends(get_current_user),
    ):
    params = urlencode({"notification": "Successfully logged out"})
    response = RedirectResponse(f"/user/login?{params}", status_code=303)
    response.delete_cookie(key="access_token")
    return response

@router.get("/control")
async def user_admin_panel(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_require)
    ):
    users = db.scalars(select(User).where(User.role != UserRole.ADMIN)).all()
    return templates.TemplateResponse(
        request=request,
        name="user_control_panel.html",
        context={
            "users": users,
            "current_user": current_user
        }
    )

@router.post("/control/{user_id}")
async def user_admin_panel_change(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_require),
    user_id: int = Path(...),
    user_role: UserRole = Form(...)
    ):
    if current_user.id == user_id:
        params = urlencode({"error": "Cant change admin role"})
        return RedirectResponse(url=f"/user/control?{params}", status_code=303)
    
    user = db.get(User, user_id)
    if not user:
        params = urlencode({"error": "User not found"})
    else:
        user.role = user_role
        db.commit()
        params = urlencode({"notification": "Changes saved"})
    
    return RedirectResponse(url=f"/user/control?{params}", status_code=303)

@router.get("/profile/")
async def user_profile_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    error: str | None = Query(None),
    notification: str | None = Query(None),
):
    active_tickets = db.scalars(
        select(Ticket)
        .where(
            Ticket.author_id == current_user.id,
            Ticket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS])
        )
        .order_by(Ticket.id.desc())
    ).all()

    finished_tickets = db.scalars(
        select(Ticket)
        .where(
            Ticket.author_id == current_user.id,
            Ticket.status == TicketStatus.CLOSED
        )
        .order_by(Ticket.id.desc())
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="user_profile.html",
        context={
            "current_user": current_user,
            "active_tickets": active_tickets,
            "finished_tickets": finished_tickets,
            "error": error,
            "notification": notification
        }
    )
