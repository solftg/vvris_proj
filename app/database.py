import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/tickets",
)

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app.models import Department, User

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

        if not db.query(User).filter_by(username="employee").first():
            db.add(
                User(
                    username="employee",
                    password_hash=hash_password("employee"),
                    role="employee",
                    department_name="ИТ",
                )
            )
        if not db.query(User).filter_by(username="support").first():
            db.add(
                User(
                    username="support",
                    password_hash=hash_password("support"),
                    role="support",
                    department_name="ИТ",
                )
            )
        db.commit()
    finally:
        db.close()


def hash_password(password: str) -> str:
    import hashlib

    salt = "ticket-system"
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 100_000
    ).hex()

