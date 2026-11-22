from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User 

router = APIRouter(prefix="/user", tags=["user"])
templates = Jinja2Templates(directory="templates")

@router.get("/register")
async def register_get(
    request: Request
    ):
    return templates.TemplateResponse(
        request=request,
        name="register.html"
    )
    
@router.post("/register")
async def register_user(
    username: str = Form(..., max_length=50),
    password: str = Form(..., max_length=50),
    db: Session = Depends(get_db)    
    ):
    username_taken = db.scalar(select(User).where(User.username == username))
    if username_taken:
        return RedirectResponse("/user/register", status_code=303)
    new_user = User(username=username)
    db.add(new_user)
    db.commit()
    return RedirectResponse("/user/login", status_code=303)
