from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, Text, create_engine
)
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import DATABASE_URL

Base = declarative_base()


class Medicine(Base):
    """
    Represents a medicine entry stored by the user.
    """
    __tablename__ = "medicines"

    id            = Column(Integer, primary_key=True, index=True)
    name          = Column(String(255), nullable=False)
    batch_number  = Column(String(100), nullable=True)
    expiry_str    = Column(String(50), nullable=True)   # Raw OCR string e.g. "JAN 2026"
    expiry_date   = Column(DateTime, nullable=True)      # Parsed datetime
    status        = Column(String(20), default="SAFE")   # SAFE / NEAR_EXPIRY / EXPIRED
    image_path    = Column(String(500), nullable=True)
    user_phone    = Column(String(20), nullable=False)   # Twilio sends SMS here
    notes         = Column(Text, nullable=True)
    added_at      = Column(DateTime, default=datetime.utcnow)
    last_notified = Column(DateTime, nullable=True)      # Tracks last SMS sent (rate-limiting)

    def __repr__(self):
        return f"<Medicine(name={self.name!r}, expiry={self.expiry_str!r}, status={self.status!r})>"


# ── DB Engine & Session ──────────────────────────────────────────────────────

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def create_tables():
    """Create all tables if they don't exist yet."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency: yields a DB session and closes it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
