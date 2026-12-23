
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

def now():
    return datetime.now(timezone.utc)

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    date = Column(DateTime)
    location = Column(String)

    signups = relationship("Signup", back_populates="event")

class Attendee(Base):
    __tablename__ = "attendees"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    phone = Column(String)
    consent = Column(Boolean, nullable=False)
    created_at = Column(DateTime, default=now)

    signups = relationship("Signup", back_populates="attendee")

class Signup(Base):
    __tablename__ = "signups"

    id = Column(Integer, primary_key=True)
    attendee_id = Column(Integer, ForeignKey("attendees.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    created_at = Column(DateTime, default=now)

    attendee = relationship("Attendee", back_populates="signups")
    event = relationship("Event", back_populates="signups")

    __table_args__ = (UniqueConstraint("attendee_id", "event_id"),)
