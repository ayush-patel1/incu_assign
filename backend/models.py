from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class Event(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    venue: str = Field(min_length=1, max_length=180)
    category: str = Field(min_length=1, max_length=48)
    starts_at: AwareDatetime
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats: int = Field(strict=True, ge=0, le=1000000)


class Tickets(BaseModel):
    tickets: int = Field(strict=True, gt=0, le=1000000)


class Seats(BaseModel):
    seats: int = Field(strict=True, gt=0, le=1000000)


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8, max_length=72)
