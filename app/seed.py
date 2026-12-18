from sqlalchemy.orm import Session

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Department, User


def seed_db() -> None:
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        departments = {
            "ИТ": "Информационные технологии",
            "АХО": "Административно-хозяйственный отдел",
            "Бухгалтерия": "Бухгалтерия",
        }
        for name, description in departments.items():
            if not db.query(Department).filter_by(name=name).first():
                db.add(Department(name=name, description=description))

        _add_user(db, "employee", "employee", "employee")
        _add_user(db, "support", "support", "support")
        db.commit()
    finally:
        db.close()


def _add_user(db: Session, username: str, password: str, role: str) -> None:
    if db.query(User).filter_by(username=username).first():
        return

    db.add(
        User(
            username=username,
            password_hash=hash_password(password),
            role=role,
            department_name="ИТ",
        )
    )
