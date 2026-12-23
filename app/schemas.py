
import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator

class EventCreate(BaseModel):
    name: str
    date: Optional[datetime] = None
    location: Optional[str] = None

class EventOut(EventCreate):
    id: int
    model_config = {"from_attributes": True}

class SignupCreate(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    consent: bool

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v):
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Name is too short")
        return v

    @field_validator("phone")
    @classmethod
    def phone_format(cls, v):
        if v is None or v.strip() == "":
            return None
        v = v.strip()
        if not re.match(r"^[0-9+\-() ]{7,15}$", v):
            raise ValueError("Invalid phone number")
        return v

    @field_validator("consent")
    @classmethod
    def consent_required(cls, v):
        if not v:
            raise ValueError("Consent is required")
        return v
