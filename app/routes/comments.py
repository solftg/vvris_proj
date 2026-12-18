from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_support
from app.models import Comment, Ticket, User
from app.schemas import CommentCreate

router = APIRouter(prefix="/api/tickets", tags=["comments"])


@router.post("/{ticket_id}/comments")
def add_comment(
    ticket_id: int,
    payload: CommentCreate,
    user: User = Depends(require_support),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter_by(id=ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    comment = Comment(ticket_id=ticket.id, author_id=user.id, content=payload.content)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {
        "id": comment.id,
        "content": comment.content,
        "author_username": comment.author.username,
        "created_at": comment.created_at,
    }

