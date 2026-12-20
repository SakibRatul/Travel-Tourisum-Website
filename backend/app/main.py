"""Travelista API – stores contact messages, tour bookings and newsletter
sign-ups from the website in a database.

Run locally:   uvicorn app.main:app --reload
"""
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db, init_db
from .models import Booking, ContactMessage, Subscriber
from .schemas import BookingIn, BookingOut, ContactIn, ContactOut, Ok, SubscribeIn
from .security import BodySizeLimit, SecurityHeaders, client_ip, hash_ip, rate_limit, require_admin

log = logging.getLogger("travelista")
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    for warning in settings.problems():
        log.warning("configuration: %s", warning)
    init_db()
    yield


app = FastAPI(
    title="Travelista API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
)

# Order matters: the outermost middleware is added last.
if settings.allowed_hosts:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)
app.add_middleware(SecurityHeaders)
app.add_middleware(BodySizeLimit)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,   # only the real website may call the API
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=False,
    max_age=600,
)


# ---- error handling: helpful for visitors, nothing internal leaks out -------
@app.exception_handler(RequestValidationError)
async def _validation_error(_request: Request, exc: RequestValidationError):
    problems = []
    for err in exc.errors():
        field = ".".join(str(p) for p in err.get("loc", [])[1:]) or "form"
        msg = str(err.get("msg", "invalid value")).replace("Value error, ", "")
        problems.append({"field": field, "message": msg})
    return JSONResponse({"detail": "Please check the form.", "errors": problems[:10]}, status_code=422)


@app.exception_handler(SQLAlchemyError)
async def _db_error(_request: Request, exc: SQLAlchemyError):
    log.exception("database error: %s", type(exc).__name__)  # details stay in the server log
    return JSONResponse({"detail": "Service temporarily unavailable."}, status_code=503)


@app.exception_handler(Exception)
async def _unexpected(_request: Request, exc: Exception):
    log.exception("unexpected error: %s", type(exc).__name__)
    return JSONResponse({"detail": "Something went wrong."}, status_code=500)


def _is_bot(payload) -> bool:
    return bool(payload.honey)


# ---- public endpoints --------------------------------------------------------
@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok"}


@app.post("/api/contact", response_model=Ok, status_code=201, dependencies=[Depends(rate_limit)])
def create_contact(data: ContactIn, request: Request, db: Session = Depends(get_db)):
    if _is_bot(data):
        return Ok(message="Thank you! Your message has been sent.")  # pretend success, store nothing
    db.add(ContactMessage(name=data.name, email=str(data.email).lower(), subject=data.subject,
                          message=data.message, ip_hash=hash_ip(client_ip(request))))
    db.commit()
    return Ok(message="Thank you! Your message has been sent.")


@app.post("/api/bookings", response_model=Ok, status_code=201, dependencies=[Depends(rate_limit)])
def create_booking(data: BookingIn, request: Request, db: Session = Depends(get_db)):
    if _is_bot(data):
        return Ok(message="Your booking request has been received.")
    db.add(Booking(name=data.name, email=str(data.email).lower(), phone=data.phone,
                   start_date=data.start_date, end_date=data.end_date, package=data.package,
                   people=data.people, comments=data.comments, ip_hash=hash_ip(client_ip(request))))
    db.commit()
    return Ok(message="Your booking request has been received.")


@app.post("/api/newsletter", response_model=Ok, status_code=201, dependencies=[Depends(rate_limit)])
def subscribe(data: SubscribeIn, request: Request, db: Session = Depends(get_db)):
    if _is_bot(data):
        return Ok(message="Thank you for subscribing!")
    try:
        db.add(Subscriber(email=str(data.email).lower(), ip_hash=hash_ip(client_ip(request))))
        db.commit()
    except IntegrityError:
        db.rollback()  # already subscribed – same answer, so emails can't be probed
    return Ok(message="Thank you for subscribing!")


# ---- admin (read-only, needs ADMIN_TOKEN) -------------------------------------
@app.get("/api/admin/bookings", response_model=list[BookingOut], dependencies=[Depends(require_admin)])
def list_bookings(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    rows = db.execute(select(Booking).order_by(Booking.created_at.desc()).limit(limit).offset(offset)).scalars()
    return list(rows)


@app.get("/api/admin/messages", response_model=list[ContactOut], dependencies=[Depends(require_admin)])
def list_messages(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    rows = db.execute(select(ContactMessage).order_by(ContactMessage.created_at.desc()).limit(limit).offset(offset)).scalars()
    return list(rows)


@app.get("/api/admin/subscribers", dependencies=[Depends(require_admin)])
def list_subscribers(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    rows = db.execute(select(Subscriber).order_by(Subscriber.created_at.desc()).limit(limit).offset(offset)).scalars()
    return [{"email": s.email, "created_at": s.created_at} for s in rows]
