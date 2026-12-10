from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import String, cast, func, select
from sqlalchemy.orm import Session

from app.models import (
    AuditEvent,
    EmployeeProfile,
    Meeting,
    MeetingMinutes,
    SafetyReport,
    Training,
    User,
)

BOGOTA = ZoneInfo("America/Bogota")


def utc_midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, BOGOTA).astimezone(timezone.utc)


def month_dates(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = (start + timedelta(days=32)).replace(day=1)
    return start, end


def percent(part: int, total: int) -> float | None:
    return round(100 * part / total, 2) if total else None


def dashboard_metrics(db: Session, now: datetime) -> dict:
    day = now.astimezone(BOGOTA).date()
    monday = day - timedelta(days=day.weekday())
    month, next_month = month_dates(day.year, day.month)
    start = Training.starts_at
    upcoming, week_total, month_total = db.execute(
        select(
            func.count().filter(start >= now),
            func.count().filter(
                start >= utc_midnight(monday), start < utc_midnight(monday + timedelta(days=7))
            ),
            func.count().filter(start >= utc_midnight(month), start < utc_midnight(next_month)),
        ).where(Training.status == "scheduled")
    ).one()

    total = active = affiliated = sura = 0
    profiles = select(EmployeeProfile.arl_info, User.is_active).join(User, User.id == EmployeeProfile.user_id)
    for arl, enabled in db.execute(profiles.execution_options(yield_per=500)):
        entity = ((arl or {}).get("entidad_arl") or "").strip().lower()
        total += 1
        active += int(enabled)
        affiliated += bool(entity)
        sura += entity in ("sura", "arl sura", "seguros sura", "arl seguros sura")

    # Phase 2 recorded the result and the rule in force at the instant of verification.
    latest_check = (
        select(AuditEvent.details)
        .where(
            AuditEvent.action == "meeting.quorum_verified",
            AuditEvent.entity_type == "meeting",
            AuditEvent.entity_id == cast(MeetingMinutes.meeting_id, String),
            AuditEvent.occurred_at <= MeetingMinutes.approved_at,
        )
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
        .limit(1)
        .correlate(MeetingMinutes)
        .scalar_subquery()
    )
    minutes = (
        select(latest_check.label("result"))
        .select_from(MeetingMinutes)
        .join(
            Meeting,
            Meeting.id == MeetingMinutes.meeting_id,
        )
        .where(MeetingMinutes.status == "approved", Meeting.status != "cancelled")
        .subquery()
    )
    approved, passed, failed = db.execute(
        select(
            func.count(),
            func.count().filter(minutes.c.result.endswith(";verified=True")),
            func.count().filter(minutes.c.result.endswith(";verified=False")),
        ).select_from(minutes)
    ).one()

    opened, priority, ordinary = db.execute(
        select(
            func.count(),
            func.count().filter(SafetyReport.is_priority.is_(True)),
            func.count().filter(SafetyReport.is_priority.is_(False)),
        ).where(SafetyReport.status.not_in(("closed", "approved", "rejected")))
    ).one()
    meetings = db.scalar(
        select(func.count())
        .select_from(Meeting)
        .where(Meeting.status == "scheduled", Meeting.starts_at >= now)
    )
    return {
        "approved_leave_days_this_month": monthly_report(db, day.year, day.month)[
            "granted_days_for_leaves_starting_in_month"
        ],
        "registered_employees": total,
        "active_employees": active,
        "arl_affiliated": affiliated,
        "arl_affiliation_percent": percent(affiliated, total),
        "arl_sura_affiliated": sura,
        "arl_sura_percent": percent(sura, total),
        "approved_minutes": approved,
        "quorum_verified": passed,
        "quorum_failed": failed,
        "quorum_unrecorded": approved - passed - failed,
        "quorum_verified_percent": percent(passed, approved),
        "upcoming_meetings": meetings,
        "upcoming_trainings": upcoming,
        "trainings_this_week": week_total,
        "trainings_this_month": month_total,
        "open_reports": opened,
        "open_reports_by_priority": {
            "priority": priority,
            "non_priority": ordinary,
            "unassessed": opened - priority - ordinary,
        },
    }


def monthly_report(db: Session, year: int, month: int) -> dict:
    start, following = month_dates(year, month)
    in_period = (
        SafetyReport.occurred_at >= utc_midnight(start),
        SafetyReport.occurred_at < utc_midnight(following),
    )
    cases = db.execute(
        select(SafetyReport.report_type, func.count())
        .where(*in_period, SafetyReport.report_type != "sick_leave")
        .group_by(SafetyReport.report_type)
    ).all()
    persons = set()
    count = days = 0
    for employee, granted in db.execute(
        select(SafetyReport.reporter_id, SafetyReport.days_granted).where(
            *in_period, SafetyReport.report_type == "sick_leave", SafetyReport.status == "approved"
        )
    ):
        persons.add(employee)
        count += 1
        days += granted or 0
    return {
        "year": year,
        "month": month,
        "approved_sick_leaves": count,
        "employees_with_approved_leave": len(persons),
        "granted_days_for_leaves_starting_in_month": days,
        "safety_cases_by_type": dict(cases),
    }
