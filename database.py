from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from pathlib import Path

# SQLite database path
DB_PATH = Path(__file__).resolve().parent / "pee.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

# Create engine with sqlite
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """Get database session for dependency injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables."""
    from models import Base
    Base.metadata.create_all(bind=engine)
