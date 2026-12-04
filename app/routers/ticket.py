from fastapi import (APIRouter, Depends, HTTPException, status, Request, Form, 
                     Header, Path, BackgroundTasks)
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import List
from urllib.parse import urlencode

from app.database import get_db
from app.dependencies import get_current_user, master_require, user_require
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User, UserRole
from app.models.resolution import Resolution
from app.schemas.ticket import TicketCreate, TicketResponse, TicketUpdate, ValidationError
from app.routers import templates
from app.tg_service.telegram_notify import nofity_ticket_status_changes

router = APIRouter(prefix="/tickets", tags=["ticket"])

@router.get("/health")
async def ticket_health_check():
    return {"message": "ticket router"}

@router.get("/")
async def tickets(request: Request, 
                  db: Session = Depends(get_db),
                  current_user: User = Depends(master_require)):
    all_tickets = db.scalars(select(Ticket).where(Ticket.status == TicketStatus.OPEN)).all()
    return templates.TemplateResponse(
        request=request,
        name="tickets.html",
        context={
            "current_user": current_user,
            "tickets": all_tickets
        }
    )
@router.get("/create")
async def create_ticket(
    request: Request,
    current_user: User = Depends(user_require),
    ):
    return templates.TemplateResponse(
        request=request,
        name="create_ticket.html",
        context={
            "current_user": current_user
        }
        )

@router.post("/create")
async def create_ticket(
    request: Request, 
    db: Session = Depends(get_db),
    current_user: User = Depends(user_require),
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
    
    return RedirectResponse(url="/user/profile/", status_code=303)

@router.get("/in_progress")
async def master_tickets(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(master_require)
):
    tickets = db.scalars(select(Ticket).where(
        Ticket.support_id == current_user.id,
        Ticket.status == TicketStatus.IN_PROGRESS
        )).all()
    tickets_finished = db.scalars(select(Ticket).where(
            Ticket.support_id == current_user.id,
            Ticket.status == TicketStatus.CLOSED
            )).all()
    return templates.TemplateResponse(
        request=request,
        name="tickets.html",
        context={
            "tickets": tickets,
            "tickets_finished": tickets_finished,
            "current_user": current_user
        }
    )

@router.get("/{ticket_id}")
async def ticket_detail(
    request: Request, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ticket_id: int = Path(...)
    ):
    ticket = db.get(Ticket, ticket_id)
    if (
        ticket
        and current_user.role != UserRole.MASTER
        and ticket.author_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden for this ticket"
        )

    return templates.TemplateResponse(
        request=request,
        name="ticket_detail.html",
        context={
            "ticket": ticket, 
            "current_user": current_user
            }
    )
    
@router.post("/{ticket_id}/assign")
async def ticket_assign(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(master_require),
    ticket_id: int = Path(...)
):
    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        params = urlencode({"error": "Wrong ticket id"})
        return RedirectResponse(url=f"/tickets/?{params}", status_code=303)
    if ticket.status != TicketStatus.OPEN:
        params = urlencode({"error": "Ticket already has master"})
        return RedirectResponse(url=f"/tickets/?{params}", status_code=303)
    ticket.support_id = current_user.id
    old_status = ticket.status.value
    ticket.status = TicketStatus.IN_PROGRESS
    db.commit()
    db.refresh(ticket)
    if ticket.author.telegram_id:
        background_tasks.add_task(
            nofity_ticket_status_changes,
            telegram_id=ticket.author.telegram_id,
            ticket_id=ticket.id,
            subject=ticket.subject,
            old_status=old_status,
            new_status=ticket.status.value,
    )
    
    return RedirectResponse(url="/tickets/in_progress", status_code=303)

@router.post("/{ticket_id}/close")
async def finish_ticket(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(master_require),
    solution_text: str = Form(...),
    ticket_id: int = Path(...)
):
    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        params = urlencode({"error": "Something went wrong..."})
        return RedirectResponse(url=f"/tickets/in_progress?{params}", status_code=303)
    resolution = Resolution(solution_text=solution_text, ticket_id=ticket_id)
    db.add(resolution)
    old_status = ticket.status.value
    ticket.status = TicketStatus.CLOSED
    db.commit()
    db.refresh(ticket)
    
    if ticket.author.telegram_id:
        background_tasks.add_task(
            nofity_ticket_status_changes,
            telegram_id=ticket.author.telegram_id,
            ticket_id=ticket.id,
            subject=ticket.subject,
            old_status=old_status,
            new_status=ticket.status.value,
        )
    
    params = urlencode({"notification": "Ticket finished!"})
    return RedirectResponse(url=f"/tickets/in_progress?{params}", status_code=303)
