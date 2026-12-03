from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, text
from sqlalchemy.dialects.sqlite import DATETIME
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# Store dates as YYYY-MM-DD HH:MM:SS (no microseconds)
DateTimeSec = DATETIME(
    storage_format=(
        "%(year)04d-%(month)02d-%(day)02d "
        "%(hour)02d:%(minute)02d:%(second)02d"
    )
)


def now_ksa():
    """Current time in Saudi Arabia (Asia/Riyadh)."""
    now = datetime.now(ZoneInfo("Asia/Riyadh"))
    return now.replace(tzinfo=None, microsecond=0)


class Base(DeclarativeBase):
    pass


class Branch(Base):
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTimeSec, default=now_ksa)

    users: Mapped[list["User"]] = relationship(back_populates="branch")
    stock: Mapped[list["Stock"]] = relationship(back_populates="branch")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        # admin has no branch, common user must have one (also limits roles)
        CheckConstraint(
            "(role = 'admin' AND branch_id IS NULL) OR "
            "(role = 'common' AND branch_id IS NOT NULL)",
            name="ck_role_branch",
        ),
        # only one admin in the whole system
        Index(
            "uq_single_admin",
            "role",
            unique=True,
            sqlite_where=text("role = 'admin'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10))
    branch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("branches.id"))
    created_at: Mapped[datetime] = mapped_column(DateTimeSec, default=now_ksa)
    updated_at: Mapped[datetime] = mapped_column(
        DateTimeSec, default=now_ksa, onupdate=now_ksa
    )
    # NULL means the user is active
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTimeSec)

    branch: Mapped[Optional[Branch]] = relationship(back_populates="users")


class Stock(Base):
    __tablename__ = "stock"
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="ck_quantity_not_negative"),
    )

    branch_id: Mapped[int] = mapped_column(
        ForeignKey("branches.id"), primary_key=True
    )
    # Comes from the external Product API; no product details are stored
    product_sku: Mapped[str] = mapped_column(String(50), primary_key=True)
    quantity: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTimeSec, default=now_ksa)
    updated_at: Mapped[datetime] = mapped_column(
        DateTimeSec, default=now_ksa, onupdate=now_ksa
    )

    branch: Mapped[Branch] = relationship(back_populates="stock")
