import hashlib
import uuid

from sqlalchemy.orm import Session

from app.models import Session as SessionModel, User


def hash_password(password: str) -> str:
    salt = "ticket-system"
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 100_000
    ).hex()


def verify_password(password: str, password_hash: str) -> bool:
    return hash_password(password) == password_hash


def create_session(db: Session, user: User) -> str:
    session_id = str(uuid.uuid4())
    db.add(SessionModel(id=session_id, user_id=user.id))
    db.commit()
    return session_id


def delete_session(db: Session, session_id: str) -> None:
    db.query(SessionModel).filter_by(id=session_id).delete()
    db.commit()

