import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, Branch, Stock, User


@pytest.fixture
def session(tmp_path):
    # قاعدة SQLite مؤقتة وجديدة لكل اختبار
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")

    @event.listens_for(engine, "connect")
    def enable_fk(dbapi_conn, _record):
        # تفعيل المفاتيح الأجنبية (بدونها ما يرفض الفرع غير الموجود)
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as s:
        yield s
    engine.dispose()


# test_rejects_missing_branch: مخزون لفرع غير موجود
def test_rejects_missing_branch(session):
    session.add(Stock(branch_id=999, product_sku="HB-1", quantity=5))
    with pytest.raises(IntegrityError):
        session.commit()


# test_rejects_negative_stock: كمية أقل من صفر
def test_rejects_negative_stock(session):
    branch = Branch(name="Hasa")
    session.add(branch)
    session.commit()
    stock = Stock(branch_id=branch.id, product_sku="HB-1", quantity=-1)
    session.add(stock)
    with pytest.raises(IntegrityError):
        session.commit()


# test_rejects_second_admin: يسمح بأدمن واحد فقط
def test_rejects_second_admin(session):
    # الأدمن الأول ينحفظ
    user = User(username="admin", password_hash="x", role="admin")
    session.add(user)
    session.commit()
    # الأدمن الثاني (باسم مختلف) لازم ينرفض
    user2 = User(username="admin2", password_hash="xx", role="admin")
    session.add(user2)
    with pytest.raises(IntegrityError):
        session.commit()


# test_rejects_duplicate_sku_in_branch: نفس الـ SKU مرتين في نفس الفرع
def test_rejects_duplicate_sku_in_branch(session):
    branch = Branch(name="Hasa")
    session.add(branch)
    session.commit()
    # الصف الأول ينحفظ
    session.add(Stock(branch_id=branch.id, product_sku="HB-1", quantity=5))
    session.commit()
    # نفس الفرع ونفس الـ SKU لازم ينرفض
    session.add(Stock(branch_id=branch.id, product_sku="HB-1", quantity=8))
    with pytest.raises(IntegrityError):
        session.commit()


# test_allows_same_sku_in_other_branch: نفس الـ SKU في فرعين مسموح
def test_allows_same_sku_in_other_branch(session):
    branch = Branch(name="HSA")
    branch2 = Branch(name="DMM")
    session.add(branch)
    session.add(branch2)
    session.commit()
    # نفس الـ SKU في فرع مختلف: ما لازم يصير خطأ
    session.add(Stock(branch_id=branch.id, product_sku="HB-1", quantity=5))
    session.add(Stock(branch_id=branch2.id, product_sku="HB-1", quantity=8))
    session.commit()
    # لازم الصفين موجودين
    count = session.query(Stock).filter_by(product_sku="HB-1").count()
    assert count == 2
