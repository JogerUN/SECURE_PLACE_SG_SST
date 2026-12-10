from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.schemas import ORMModel, StrictInputModel
from app.core.timestamps import EventTime


class MeetingCreate(BaseModel):
    requires_confirmation: bool = False
    title: str = Field(min_length=2, max_length=180)
    meeting_type: Literal["ordinary", "extraordinary"] | None = None
    modality: str | None = Field(default=None, min_length=1, max_length=80)
    starts_at: EventTime
    ends_at: EventTime
    topic: str = Field(min_length=2, max_length=500)
    agenda: str = Field(min_length=2, max_length=10000)
    location: str = Field(min_length=2, max_length=255)


class MeetingResponse(ORMModel):
    requires_confirmation: bool = False
    id: int
    title: str
    meeting_type: str | None
    modality: str | None
    starts_at: datetime
    ends_at: datetime
    topic: str
    agenda: str
    location: str
    status: str


class MeetingUpdate(StrictInputModel):
    title: str | None = Field(default=None, min_length=2, max_length=180)
    meeting_type: Literal["ordinary", "extraordinary"] | None = None
    modality: str | None = Field(default=None, min_length=1, max_length=80)
    starts_at: EventTime | None = None
    ends_at: EventTime | None = None
    topic: str | None = Field(default=None, min_length=2, max_length=500)
    agenda: str | None = Field(default=None, min_length=2, max_length=10000)
    location: str | None = Field(default=None, min_length=2, max_length=255)
    status: Literal["scheduled", "held"] | None = None


class MeetingAttendeeResponse(ORMModel):
    attendee_id: int
    full_name: str
    role: str
    attended: bool | None
    invited_at: datetime
    recorded_at: datetime | None


class MeetingQuorumResponse(BaseModel):
    member_count: int
    recorded_count: int
    present_count: int
    required_count: int
    verified: bool
    checked_at: datetime
    verification_phase: Literal["before_30_minutes", "after_30_minutes"]


class MeetingDetailResponse(MeetingResponse):
    attendees: list[MeetingAttendeeResponse]
    quorum: MeetingQuorumResponse


class MeetingAttendanceUpdate(BaseModel):
    attended: bool


class MeetingTranscriptUpdate(BaseModel):
    content: str = Field(min_length=1)


class MeetingTranscriptResponse(BaseModel):
    id: int
    meeting_id: int
    recording_id: int
    status: Literal["pending", "processing", "in_review", "approved", "failed"]
    content: str | None
    generated_at: datetime | None
    reviewer_id: int | None
    approved_at: datetime | None
    updated_at: datetime


class MeetingNotificationResponse(ORMModel):
    id: int
    meeting_id: int
    title: str
    message: str
    created_at: datetime


class MinutesCreate(BaseModel):
    meeting_id: int
    content: str = Field(default="", max_length=50000)


class MinutesUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=50000)
    status: str = "in_review"


class MinutesResponse(ORMModel):
    id: int
    meeting_id: int
    content: str
    status: str
    reviewer_id: int | None
    approved_at: datetime | None
    created_at: datetime


class SummaryGeneration(StrictInputModel):
    transcript_id: int = Field(gt=0)


class SummaryUpdate(StrictInputModel):
    content: str = Field(min_length=1, max_length=50000)
    status: Literal["draft", "in_review"] = "draft"


class SummaryResponse(ORMModel):
    id: int
    meeting_id: int
    transcript_id: int
    content: str
    status: Literal["draft", "in_review", "approved"]
    reviewer_id: int | None
    approved_at: datetime | None


class MeetingRevisionResponse(ORMModel):
    id: int
    summary_id: int
    minutes_id: int | None
    actor_id: int
    action: str
    status: str
    content: str
    model: str | None
    created_at: datetime


class MinutesTaskResponse(ORMModel):
    id: int
    minutes_id: int
    description: str
    completed: bool


class TaskUpdate(StrictInputModel):
    completed: bool


class MinutesSuggestionInput(StrictInputModel):
    content: str = Field(min_length=1, max_length=4000, pattern=r"\S")


class MinutesSuggestionResponse(ORMModel):
    id: int
    minutes_id: int
    author_id: int
    content: str
    created_at: EventTime
