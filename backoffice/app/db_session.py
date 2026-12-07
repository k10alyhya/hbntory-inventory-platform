"""One database session per request, closed when the request ends."""
from flask import g

from app.db.database import SessionLocal


def get_db():
    """Return this request's session, opening it on first use."""
    if "db" not in g:
        g.db = SessionLocal()
    return g.db


def close_db(exception=None):
    """Close the session at the end of the request, if one was opened."""
    db = g.pop("db", None)
    if db is not None:
        db.close()
