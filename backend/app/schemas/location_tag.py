"""Esquemas de LocationTag — etiquetas propuestas por usuarios para localizaciones."""

from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Literal

from app.enums import TagStatus

TagStatusValue = Literal[tuple(s.value for s in TagStatus)]


class LocationTagCreate(BaseModel):
    tag: str


class LocationTagResponse(BaseModel):
    id: int
    location_id: int
    tag: str
    proposed_by: int
    status: TagStatusValue
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
