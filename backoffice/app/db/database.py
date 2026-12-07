from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# مسار ملف القاعدة بجانب هذا الملف
DB_PATH = Path(__file__).resolve().with_name("hbntory.db")

# هذا المحرك اللي يشغل القاعدة ويحدد نوعها (SQLite)
engine = create_engine(f"sqlite:///{DB_PATH}")


@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    """يفعّل التحقق من المفاتيح الأجنبية مع كل اتصال جديد في SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# منشئ الجلسات عشان نفتح جلسة جاهزة وقت الحاجة بدون تكرار الإعدادات
SessionLocal = sessionmaker(bind=engine)
