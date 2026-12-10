from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.schemas import ORMModel, StrictInputModel


class InspectionCreate(StrictInputModel):
    title: str = Field(min_length=2, max_length=180)
    scheduled_on: date


class InspectionResponse(ORMModel):
    id: int
    title: str
    scheduled_on: date
    status: str


class CalendarEvent(BaseModel):
    requires_confirmation: bool = False
    id: int
    category: Literal["copasst", "capacitacion", "inspeccion"]
    title: str
    starts_at: datetime
    ends_at: datetime
    all_day: bool
    status: str


class PriorityDistribution(BaseModel):
    priority: int
    non_priority: int
    unassessed: int


class DashboardMetrics(BaseModel):
    approved_leave_days_this_month: int
    registered_employees: int
    active_employees: int
    arl_affiliated: int
    arl_affiliation_percent: float | None
    arl_sura_affiliated: int
    arl_sura_percent: float | None
    approved_minutes: int
    quorum_verified: int
    quorum_failed: int
    quorum_unrecorded: int
    quorum_verified_percent: float | None
    upcoming_meetings: int
    upcoming_trainings: int
    trainings_this_week: int
    trainings_this_month: int
    open_reports: int
    open_reports_by_priority: PriorityDistribution


class MonthlyReport(BaseModel):
    year: int
    month: int
    approved_sick_leaves: int
    employees_with_approved_leave: int
    granted_days_for_leaves_starting_in_month: int
    safety_cases_by_type: dict[str, int]
