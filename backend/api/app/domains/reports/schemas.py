from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.core.schemas import ORMModel, StrictInputModel


class ReportCreate(BaseModel):
    report_type: str
    classification: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=255)
    occurred_at: datetime
    description: str = Field(min_length=5, max_length=10000)
    days_granted: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def validate_incapacity_days(self):
        if self.report_type == "sick_leave" and self.days_granted is None:
            raise ValueError("days_granted is required for sick leave reports")
        if self.report_type != "sick_leave" and self.days_granted is not None:
            raise ValueError("days_granted only applies to sick leave reports")
        return self


class ReportDecision(StrictInputModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    status: str
    reason: str = Field(min_length=5, max_length=2000)


class ReportPriority(StrictInputModel):
    is_priority: bool


class ReportResponse(ORMModel):
    is_priority: bool | None
    id: int
    reference: str
    reporter_id: int
    report_type: str
    classification: str
    location: str
    occurred_at: datetime
    description: str
    days_granted: int | None
    status: str
    decision_reason: str | None
    created_at: datetime


class RiskAlertRecipients(StrictInputModel):
    recipient_ids: list[int] = Field(min_length=1)
