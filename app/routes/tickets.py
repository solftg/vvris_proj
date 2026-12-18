import csv
import io
import json

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_support
from app.models import Department, Ticket, User
from app.schemas import (
    BulkResponse,
    StatusUpdate,
    TicketCreate,
    TicketResponse,
    TicketUpdate,
)

router = APIRouter(prefix="/api/tickets", tags=["tickets"])


def serialize_ticket(ticket: Ticket) -> dict:
    return {
        "id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "status": ticket.status,
        "author_username": ticket.author.username,
        "department_name": ticket.department_name,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
        "comments": [
            {
                "id": comment.id,
                "content": comment.content,
                "author_username": comment.author.username,
                "created_at": comment.created_at,
            }
            for comment in ticket.comments
        ],
    }


def validate_department(db: Session, department_name: str) -> Department:
    department = db.query(Department).filter_by(name=department_name).first()
    if not department:
        raise HTTPException(status_code=400, detail="Неизвестный отдел")
    return department


@router.get("", response_model=list[TicketResponse])
def list_tickets(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    query = db.query(Ticket)
    if user.role == "employee":
        query = query.filter_by(author_id=user.id)
    return [serialize_ticket(ticket) for ticket in query.order_by(Ticket.id.desc()).all()]


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validate_department(db, payload.department_name)
    ticket = Ticket(
        title=payload.title,
        description=payload.description,
        department_name=payload.department_name,
        author_id=user.id,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return serialize_ticket(ticket)


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter_by(id=ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if user.role == "employee" and ticket.author_id != user.id:
        raise HTTPException(status_code=403)
    return serialize_ticket(ticket)


@router.put("/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter_by(id=ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if user.role == "employee" and ticket.author_id != user.id:
        raise HTTPException(status_code=403)
    if payload.department_name:
        validate_department(db, payload.department_name)
    for field in ("title", "description", "department_name"):
        value = getattr(payload, field)
        if value is not None:
            setattr(ticket, field, value)
    db.commit()
    db.refresh(ticket)
    return serialize_ticket(ticket)


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(
    ticket_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter_by(id=ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if user.role == "employee" and ticket.author_id != user.id:
        raise HTTPException(status_code=403)
    db.delete(ticket)
    db.commit()


@router.patch("/{ticket_id}/status", response_model=TicketResponse)
def change_status(
    ticket_id: int,
    payload: StatusUpdate,
    user: User = Depends(require_support),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter_by(id=ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    ticket.status = payload.status
    db.commit()
    db.refresh(ticket)
    return serialize_ticket(ticket)


@router.post("/bulk", response_model=BulkResponse)
async def bulk_create(
    file: UploadFile,
    user: User = Depends(require_support),
    db: Session = Depends(get_db),
):
    content = (await file.read()).decode("utf-8-sig")
    rows: list[dict] = []
    errors: list[str] = []

    try:
        if file.filename and file.filename.lower().endswith(".json"):
            parsed = json.loads(content)
            if isinstance(parsed, list):
                rows = parsed
            elif isinstance(parsed, dict):
                rows = parsed.get("tickets", [])
            else:
                raise HTTPException(
                    status_code=400, detail="JSON должен содержать список заявок"
                )
        elif file.filename and file.filename.lower().endswith(".csv"):
            rows = list(csv.DictReader(io.StringIO(content)))
        else:
            raise HTTPException(status_code=400, detail="Нужен файл .json или .csv")
    except (json.JSONDecodeError, csv.Error) as exc:
        raise HTTPException(status_code=400, detail=f"Ошибка файла: {exc}")

    created = 0
    for index, row in enumerate(rows, start=1):
        try:
            title = str(row.get("title", "")).strip()
            description = str(row.get("description", "")).strip()
            department_name = str(row.get("department_name", "")).strip()
            if not title or not description or not department_name:
                raise ValueError("title, description и department_name обязательны")
            validate_department(db, department_name)
            ticket = Ticket(
                title=title,
                description=description,
                department_name=department_name,
                author_id=user.id,
            )
            db.add(ticket)
            db.commit()
            created += 1
        except (ValueError, HTTPException, SQLAlchemyError) as exc:
            db.rollback()
            errors.append(f"Строка {index}: {exc}")

    return BulkResponse(created=created, rejected=len(errors), errors=errors)

