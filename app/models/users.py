from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    department_name: Mapped[str] = mapped_column(
        ForeignKey("departments.name"), nullable=False
    )

    department: Mapped["Department"] = relationship(back_populates="users")
    tickets: Mapped[list["Ticket"]] = relationship(back_populates="author")
    comments: Mapped[list["Comment"]] = relationship(back_populates="author")
    sessions: Mapped[list["Session"]] = relationship(back_populates="user")

