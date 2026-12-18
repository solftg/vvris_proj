from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Session as SessionModel, User


def get_current_user(
    request: Request, db: Session = Depends(get_db)
) -> User:
    session_id = request.cookies.get("session_id")
    if not session_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    session = db.query(SessionModel).filter_by(id=session_id).first()
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return session.user


def require_support(user: User = Depends(get_current_user)) -> User:
    if user.role != "support":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return user

