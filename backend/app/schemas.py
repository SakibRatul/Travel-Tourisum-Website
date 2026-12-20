"""Input validation. Every request is checked here before it can reach the
database: unknown fields are rejected, text is trimmed and length-limited,
control characters are refused, and choices come from fixed lists."""
import re
from datetime import date, datetime, timedelta
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator, model_validator

PACKAGES = (
    "Sajek Valley", "Nafakhum", "Cox's Bazar", "Sikkim", "Sylhet",
    "Darjeeling", "Bandarban", "Tanguare Haor", "Saint Martin",
)

# Letters (any language), spaces and a few name characters – no symbols like < > ; { }
NAME_RE = re.compile(r"^[^\W\d_]+(?:[ .'\-][^\W\d_]+)*\.?$", re.UNICODE)
PHONE_RE = re.compile(r"^\+?[0-9][0-9 \-]{6,13}[0-9]$")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class _Strict(BaseModel):
    # Unknown fields = error (stops attackers sneaking extra columns in)
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    # Honeypot: real visitors never fill this hidden field.
    honey: str = Field(default="", alias="_honey", max_length=200)

    @field_validator("*", mode="after")
    @classmethod
    def _no_control_chars(cls, v):
        if isinstance(v, str) and CONTROL_RE.search(v):
            raise ValueError("contains invalid characters")
        return v


def _check_name(v: str) -> str:
    if not NAME_RE.match(v):
        raise ValueError("please use letters only")
    return v


class ContactIn(_Strict):
    name: Name
    email: EmailStr = Field(max_length=120)
    subject: ShortText
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=2000)]

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        return _check_name(v)


class BookingIn(_Strict):
    name: Name
    email: EmailStr = Field(max_length=120)
    phone: Annotated[str, StringConstraints(strip_whitespace=True, max_length=15)]
    start_date: date
    end_date: date
    package: str
    people: int = Field(ge=1, le=50)
    comments: LongText = ""

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        return _check_name(v)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        if not PHONE_RE.match(v):
            raise ValueError("invalid phone number")
        return v

    @field_validator("package")
    @classmethod
    def _package(cls, v: str) -> str:
        if v not in PACKAGES:
            raise ValueError("unknown package")
        return v

    @model_validator(mode="after")
    def _dates(self):
        today = date.today()
        if self.start_date <= today:
            raise ValueError("the tour must start after today")
        if self.end_date < self.start_date:
            raise ValueError("the finish date must be after the start date")
        if self.start_date > today + timedelta(days=730):
            raise ValueError("bookings open at most two years ahead")
        if (self.end_date - self.start_date).days > 60:
            raise ValueError("a tour can last at most 60 days")
        return self


class SubscribeIn(_Strict):
    email: EmailStr = Field(max_length=120)


class Ok(BaseModel):
    ok: bool = True
    message: str


# ---- admin read models -------------------------------------------------------
class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    phone: str
    start_date: date
    end_date: date
    package: str
    people: int
    comments: str
    status: str
    created_at: datetime


class ContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    subject: str
    message: str
    created_at: datetime
