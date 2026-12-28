from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict
from .common import PageBase
from app.enums import PaymentStatus

PaymentStatusValue = Literal[tuple(s.value for s in PaymentStatus)]


class PaymentCheckoutRequest(BaseModel):
    registration_id: int | None = None
    event_id: int | None = None
    reservation_id: int | None = None
    amount: float | None = None
    currency: str = "EUR"


class PaymentResponse(BaseModel):
    id: int
    registration_id: int | None = None
    event_id: int | None = None
    reservation_id: int | None = None
    amount: float
    currency: str
    provider: str
    status: PaymentStatusValue
    provider_ref: str | None = None
    checkout_url: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentPage(PageBase):
    items: list[PaymentResponse]


class WebhookResponse(BaseModel):
    received: bool
    status: str
