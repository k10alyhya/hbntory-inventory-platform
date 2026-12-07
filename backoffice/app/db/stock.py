"""دوال المخزون: اضافة وسحب"""

from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.db.models import Branch, Stock, now_utc


class InvalidQuantity(ValueError):
    """الكمية مو رقم صحيح موجب"""


class BranchNotFound(LookupError):
    """الفرع غير موجود"""


def check_quantity(quantity):
    # True و False يعتبرون int في بايثون، فنرفضهم
    if (
        isinstance(quantity, bool)
        or not isinstance(quantity, int)
        or quantity <= 0
    ):
        raise InvalidQuantity("Quantity must be a positive integer")


def add_stock(
    session: Session, branch_id: int, product_sku: str, quantity: int
) -> int:
    """يضيف كمية لمنتج في فرع، ويرجع الكمية الجديدة"""
    check_quantity(quantity)

    if session.get(Branch, branch_id) is None:
        raise BranchNotFound(f"Branch {branch_id} not found")

    # لو السطر موجود نزيد عليه، ولو مو موجود ننشئه (في أمر واحد)
    stmt = insert(Stock).values(
        branch_id=branch_id, product_sku=product_sku, quantity=quantity
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=[Stock.branch_id, Stock.product_sku],
        set_={"quantity": Stock.quantity + quantity, "updated_at": now_utc()},
    )
    session.execute(stmt)
    session.commit()

    return session.scalar(
        select(Stock.quantity).where(
            Stock.branch_id == branch_id, Stock.product_sku == product_sku
        )
    )


class InsufficientStock(Exception):
    """المخزون ما يكفي (او المنتج مو موجود في الفرع)"""


def remove_stock(
    session: Session, branch_id: int, product_sku: str, quantity: int
) -> int:
    """يسحب كمية من منتج في فرع، ويرجع الكمية الجديدة"""
    check_quantity(quantity)

    if session.get(Branch, branch_id) is None:
        raise BranchNotFound(f"Branch {branch_id} not found")

    # التحقق والخصم في أمر واحد: ما ينخصم الا لو الكمية تكفي
    stmt = (
        update(Stock)
        .where(
            Stock.branch_id == branch_id,
            Stock.product_sku == product_sku,
            Stock.quantity >= quantity,
        )
        .values(quantity=Stock.quantity - quantity, updated_at=now_utc())
    )
    result = session.execute(stmt)

    if result.rowcount == 0:
        session.rollback()
        raise InsufficientStock("Not enough stock")

    session.commit()

    return session.scalar(
        select(Stock.quantity).where(
            Stock.branch_id == branch_id, Stock.product_sku == product_sku
        )
    )
