from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Ticket, User

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
def home(request: Request, user: User = Depends(get_current_user)):
    return tickets_page(request, user)


@router.get("/tickets", response_class=HTMLResponse)
def tickets_page(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Ticket)
    if user.role == "employee":
        query = query.filter_by(author_id=user.id)
    tickets = query.order_by(Ticket.created_at.desc()).all()
    return templates.TemplateResponse(
        request=request,
        name="tickets.html",
        context={"tickets": tickets, "user": user},
    )


@router.get("/tickets/{ticket_id}", response_class=HTMLResponse)
def ticket_page(
    ticket_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter_by(id=ticket_id).first()
    if not ticket:
        return templates.TemplateResponse(
            request=request, name="404.html", status_code=404
        )
    if user.role == "employee" and ticket.author_id != user.id:
        return templates.TemplateResponse(
            request=request, name="403.html", status_code=403
        )
    return templates.TemplateResponse(
        request=request,
        name="ticket.html",
        context={"ticket": ticket, "user": user},
    )

