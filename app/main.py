
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import engine, Base, get_db
from app import models, schemas
from app.qr import make_qr_png
from app.export import build_workbook
from app.auth import authenticate, create_token, require_admin

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded


app = FastAPI(title="Event Signup System")

# ---------- Rate limiting ----------
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

Base.metadata.create_all(bind=engine)


# ---------- Home ----------
@app.get("/")
def home():
    return FileResponse("static/index.html")


# ---------- Admin login ----------
@app.post("/login")
@limiter.limit("5/minute")
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends()
):
    if not authenticate(form.username, form.password):
        raise HTTPException(
            status_code=401,
            detail="Wrong username or password"
        )

    return {
        "access_token": create_token(form.username),
        "token_type": "bearer"
    }


# ---------- Events ----------
@app.post(
    "/events",
    response_model=schemas.EventOut,
    dependencies=[Depends(require_admin)]
)
def create_event(
    event: schemas.EventCreate,
    db: Session = Depends(get_db)
):
    new_event = models.Event(**event.model_dump())
    db.add(new_event)
    db.commit()
    db.refresh(new_event)

    return new_event


@app.get(
    "/events",
    response_model=List[schemas.EventOut],
    dependencies=[Depends(require_admin)]
)
def get_events(db: Session = Depends(get_db)):
    return db.query(models.Event).all()
# ---------- Update event ----------
@app.put(
    "/events/{event_id}",
    response_model=schemas.EventOut,
    dependencies=[Depends(require_admin)]
)
def update_event(
    event_id: int,
    event: schemas.EventCreate,
    db: Session = Depends(get_db)
):
    existing_event = db.get(models.Event, event_id)

    if not existing_event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    for field, value in event.model_dump().items():
        setattr(existing_event, field, value)

    db.commit()
    db.refresh(existing_event)

    return existing_event


# ---------- Delete event ----------
@app.delete(
    "/events/{event_id}",
    dependencies=[Depends(require_admin)]
)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.get(models.Event, event_id)

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    registrations = (
        db.query(models.Signup)
        .filter(models.Signup.event_id == event_id)
        .count()
    )

    if registrations > 0:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete an event with registrations."
        )

    try:
        db.delete(event)
        db.commit()

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Event could not be deleted."
        )

    return {"message": "Event deleted successfully"}

# ---------- Public signup page ----------
@app.get("/signup/{event_id}")
def signup_page(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.get(models.Event, event_id)

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return FileResponse("static/signup.html")


# ---------- Attendee registration ----------
@app.post("/signup/{event_id}")
@limiter.limit("60/minute")
def register_attendee(
    request: Request,
    event_id: int,
    signup: schemas.SignupCreate,
    db: Session = Depends(get_db)
):
    event = db.get(models.Event, event_id)

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    if not signup.consent:
        raise HTTPException(
            status_code=400,
            detail="Consent is required"
        )

    attendee = (
        db.query(models.Attendee)
        .filter(models.Attendee.email == str(signup.email).strip().lower())
        .first()
    )

    if attendee:
        existing_signup = (
            db.query(models.Signup)
            .filter(
                models.Signup.attendee_id == attendee.id,
                models.Signup.event_id == event_id
            )
            .first()
        )

        if existing_signup:
            raise HTTPException(
                status_code=400,
                detail="You are already registered for this event"
            )

    else:
        attendee = models.Attendee(
            name=signup.name,
            email=str(signup.email).strip().lower(),
            phone=signup.phone,
            consent=signup.consent
        )

        db.add(attendee)
        db.flush()

    new_signup = models.Signup(
        attendee_id=attendee.id,
        event_id=event_id
    )

    db.add(new_signup)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Registration already exists"
        )

    return {
        "message": "Registration successful!",
        "event_id": event_id
    }


# ---------- QR code ----------
@app.get("/events/{event_id}/qr")
def event_qr(
    event_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    event = db.get(models.Event, event_id)

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    base = str(request.base_url).rstrip("/")
    url = f"{base}/signup/{event_id}"

    return Response(
        content=make_qr_png(url),
        media_type="image/png",
        headers={
            "Content-Disposition":
                f'inline; filename="event-{event_id}-qr.png"'
        }
    )


# ---------- Excel export ----------
@app.get(
    "/export",
    dependencies=[Depends(require_admin)]
)
def export_excel(
    event_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = (
        db.query(
            models.Attendee.name,
            models.Attendee.email,
            models.Attendee.phone,
            models.Event.name,
            models.Signup.created_at
        )
        .join(
            models.Signup,
            models.Signup.attendee_id == models.Attendee.id
        )
        .join(
            models.Event,
            models.Event.id == models.Signup.event_id
        )
        .order_by(models.Signup.created_at.desc())
    )

    if event_id is not None:
        query = query.filter(
            models.Signup.event_id == event_id
        )

    rows = [
        (
            name,
            email,
            phone or "",
            event,
            created.strftime("%Y-%m-%d %H:%M")
        )
        for name, email, phone, event, created in query.all()
    ]

    filename = (
        f"signups-event-{event_id}.xlsx"
        if event_id is not None
        else "signups-all.xlsx"
    )

    return Response(
        content=build_workbook(rows),
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                f'attachment; filename="{filename}"'
        }
    )


# ---------- Admin dashboard ----------
@app.get("/admin")
def admin_page():
    return FileResponse("static/admin.html")


@app.get(
    "/admin/signups",
    dependencies=[Depends(require_admin)]
)
def admin_signups(
    event_id: Optional[int] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = (
        db.query(
            models.Attendee.name,
            models.Attendee.email,
            models.Attendee.phone,
            models.Event.name,
            models.Signup.created_at
        )
        .join(
            models.Signup,
            models.Signup.attendee_id == models.Attendee.id
        )
        .join(
            models.Event,
            models.Event.id == models.Signup.event_id
        )
        .order_by(models.Signup.created_at.desc())
    )

    if event_id is not None:
        query = query.filter(
            models.Signup.event_id == event_id
        )

    if q and q.strip():
        like = f"%{q.strip()}%"

        query = query.filter(
            or_(
                models.Attendee.name.ilike(like),
                models.Attendee.email.ilike(like),
                models.Attendee.phone.ilike(like)
            )
        )

    return [
        {
            "name": name,
            "email": email,
            "phone": phone or "",
            "event": event,
            "signed_up": created.strftime("%Y-%m-%d %H:%M")
        }
        for name, email, phone, event, created in query.all()
    ]


@app.get(
    "/admin/stats",
    dependencies=[Depends(require_admin)]
)
def admin_stats(db: Session = Depends(get_db)):
    total_people = db.query(
        func.count(models.Attendee.id)
    ).scalar()

    total_signups = db.query(
        func.count(models.Signup.id)
    ).scalar()

    per_event = (
        db.query(
            models.Event.id,
            models.Event.name,
            func.count(models.Signup.id)
        )
        .outerjoin(
            models.Signup,
            models.Signup.event_id == models.Event.id
        )
        .group_by(
            models.Event.id,
            models.Event.name
        )
        .all()
    )

    return {
        "total_people": total_people,
        "total_signups": total_signups,
        "per_event": [
            {"id": i, "name": n, "count": c}
            for i, n, c in per_event
        ]
    }

# ---------- Public event details ----------
@app.get("/events/{event_id}/details", response_model=schemas.EventOut)
def event_details(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.get(models.Event, event_id)

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return event
# ---------- Public demo ----------
@app.get("/demo")
def demo_page():
    return FileResponse("static/demo.html")


@app.get("/demo/qr/{event_id}")
@limiter.limit("60/minute")
def demo_qr(event_id: int, request: Request):
    base = str(request.base_url).rstrip("/")

    url = f"{base}/demo"

    if 1 <= event_id <= 4:
        url += f"?event={event_id}"

    return Response(
        content=make_qr_png(url),
        media_type="image/png"
    )