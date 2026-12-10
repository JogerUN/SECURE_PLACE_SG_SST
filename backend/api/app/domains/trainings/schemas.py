from datetime import datetime

from pydantic import (
    BaseModel,
    Field,
)

from app.core.schemas import ORMModel
from app.core.timestamps import EventTime


class TrainingCreate(BaseModel):
    requires_confirmation: bool = False
    title: str = Field(min_length=2, max_length=180)
    topic: str = Field(min_length=2, max_length=500)
    instructor: str = Field(min_length=2, max_length=180)
    starts_at: EventTime
    ends_at: EventTime
    participant_ids: list[int] = Field(min_length=1)


class TrainingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=180)
    topic: str | None = Field(default=None, min_length=2, max_length=500)
    instructor: str | None = Field(default=None, min_length=2, max_length=180)
    starts_at: EventTime | None = None
    ends_at: EventTime | None = None
    participant_ids: list[int] | None = None


class TrainingResponse(ORMModel):
    requires_confirmation: bool = False
    id: int
    title: str
    topic: str
    instructor: str
    starts_at: datetime
    ends_at: datetime
    status: str
    attendance_open: bool


class TrainingAttendeeResponse(BaseModel):
    employee_id: int
    full_name: str
    attended: bool | None
    recorded_at: datetime | None


class TrainingAttendanceUpdate(BaseModel):
    attended: bool


class TrainingReminderResponse(BaseModel):
    training_id: int
    title: str
    topic: str
    starts_at: datetime
    instructor: str


class AttendanceCreate(BaseModel):
    attended: bool
