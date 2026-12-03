from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# The database file is created next to this file
DB_PATH = Path(__file__).resolve().with_name("hbntory.db")

engine = create_engine(f"sqlite:///{DB_PATH}")


@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    """SQLite ignores foreign keys unless we turn them on."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine)
