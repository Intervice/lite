from fastapi import (APIRouter, Depends, HTTPException, status, Request, Form, 
                     Header, Path)
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import List
from app.database import get_db
from app.models.ticket import Ticket, TicketStatus
from schemas.ticket import TicketCreate, TicketResponse, TicketUpdate, ValidationError

router = APIRouter(prefix="/tickets", tags=["ticket"])
templates = Jinja2Templates(directory="templates")

@router.get("/health")
async def ticket_health_check():
    return {"message": "ticket router"}

@router.get("/")
async def tickets(request: Request, db: Session = Depends(get_db)):
    all_tickets = db.scalars(select(Ticket).where(Ticket.status == TicketStatus.OPEN)).all()
    return templates.TemplateResponse(
        request=request,
        name="tickets.html",
        context={
            "title": "Open tickets",
            "tickets": all_tickets
        }
    )
@router.get("/create")
async def create_ticket(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="create_ticket.html"
        )

@router.post("/create")
async def create_ticket(
    request: Request, db: Session = Depends(get_db),
    subject: str = Form(...),
    description: str = Form(...),
    author_id: str = Form(...)
    ):
    try:
        ticket_schema = TicketCreate(subject=subject, description=description, author_id=author_id)
    except ValidationError as e:
        return templates.TemplateResponse(
            request=request,
            name="create_ticket.html",
            context={"error": "Wrong data for new ticket"},
            status_code=422
        )
    new_ticket = Ticket(**ticket_schema.model_dump())
    db.add(new_ticket)
    db.commit()
    
    return RedirectResponse(url="/tickets/", status_code=303)

@router.get("/{ticket_id}")
async def ticket_detail(
    request: Request, 
    db: Session = Depends(get_db),
    ticket_id: int = Path(...)
    ):
    ticket = db.get(Ticket, ticket_id)
    return templates.TemplateResponse(
        request=request,
        name="ticket_detail.html",
        context={"ticket": ticket}
    )
    
# @router.post("/ticket/{ticket_id}/assign")
# @router.post("/ticket/{ticket_id}/close")
