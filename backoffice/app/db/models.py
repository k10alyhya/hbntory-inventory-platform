"""موديلات قاعدة بيانات HBntory (SQLite + SQLAlchemy).

الجداول:
    branches -> فروع الشركة
    users    -> الأدمن وموظفو الفروع
    stock    -> كمية كل منتج (SKU) في كل فرع

ملاحظة: تفاصيل المنتج (الاسم، السعر...) ما تنخزن هنا،
تجي من Product API الخارجي.
"""

from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, text
from sqlalchemy.dialects.sqlite import DATETIME
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# التعريفات الثابتة
ROLE_ADMIN = "admin"
ROLE_COMMON = "common"

# المنطقة الزمنية السعودية
KSA_TIMEZONE = ZoneInfo("Asia/Riyadh")

# صيغة حفظ التاريخ بدون أجزاء الثانية
DateTimeSec = DATETIME(
    storage_format=(
        "%(year)04d-%(month)02d-%(day)02d "
        "%(hour)02d:%(minute)02d:%(second)02d"
    )
)


def now_ksa() -> datetime:
    """ترجع الوقت بتوقيت السعودية بدون أجزاء الثانية."""
    now = datetime.now(KSA_TIMEZONE)
    return now.replace(tzinfo=None, microsecond=0)


class Base(DeclarativeBase):
    """الكلاس الأب لكل الجداول."""
    pass


# الجداول
class Branch(Base):
    """جدول الفروع."""
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTimeSec, default=now_ksa)

    # علاقات الفرع مع الموظفين والمخزون
    users: Mapped[list["User"]] = relationship(back_populates="branch")
    stock: Mapped[list["Stock"]] = relationship(back_populates="branch")


class User(Base):
    """جدول المستخدمين (الأدمن والموظفين)."""
    __tablename__ = "users"
    __table_args__ = (
        # الأدمن بدون فرع، والموظف لازم له فرع
        CheckConstraint(
            f"(role = '{ROLE_ADMIN}' AND branch_id IS NULL) OR "
            f"(role = '{ROLE_COMMON}' AND branch_id IS NOT NULL)",
            name="ck_role_branch",
        ),
        # أدمن واحد فقط
        Index(
            "uq_single_admin",
            "role",
            unique=True,
            sqlite_where=text(f"role = '{ROLE_ADMIN}'"),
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
    # فاضي = شغال، فيه تاريخ = محذوف
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTimeSec)

    branch: Mapped[Optional[Branch]] = relationship(back_populates="users")

    @property
    def is_active(self) -> bool:
        """خاصية محسوبة تتأكد إن الحساب شغال."""
        return self.deleted_at is None


class Stock(Base):
    """جدول المخزون لكل فرع."""
    __tablename__ = "stock"
    __table_args__ = (
        # الكمية رقم صحيح وما تنزل عن صفر
        CheckConstraint(
            "quantity >= 0 AND typeof(quantity) = 'integer'",
            name="ck_quantity_not_negative",
        ),
    )

    # مفتاح مركب يمنع تكرار المنتج في نفس الفرع
    branch_id: Mapped[int] = mapped_column(
        ForeignKey("branches.id"), primary_key=True
    )
    product_sku: Mapped[str] = mapped_column(String(50), primary_key=True)
    quantity: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTimeSec, default=now_ksa)
    updated_at: Mapped[datetime] = mapped_column(
        DateTimeSec, default=now_ksa, onupdate=now_ksa
    )

    branch: Mapped[Branch] = relationship(back_populates="stock")
