"""
Database wiring.

engine        -> manages the pool of connections to PostgreSQL
SessionLocal  -> factory that creates a Session (one unit of work / request)
Base          -> parent class for all ORM models
get_db()      -> FastAPI dependency: open session, hand it to the route, always close it
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

# pool_pre_ping=True: before reusing a pooled connection, SQLAlchemy sends a tiny
# "are you alive?" query. Prevents errors when the DB restarted or the connection timed out.
engine = create_engine(settings.database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Yield a DB session for one request, then close it no matter what happened."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
