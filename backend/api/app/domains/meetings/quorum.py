from datetime import datetime, timedelta, timezone

from app.core.timestamps import as_utc

GRACE_PERIOD = timedelta(minutes=30)


def calculate_quorum(
    meeting_start: datetime, attendance_rows: list, checked_at: datetime | None = None
) -> dict:
    """Calculate quorum against a meeting's immutable invitee snapshot.

    The snapshot is populated with active secretary/copasst_member accounts at
    convocation time. Rows marked present are therefore committee members.
    """
    checked_at = checked_at or datetime.now(timezone.utc)
    starts_at = as_utc(meeting_start)
    checked_at = as_utc(checked_at)
    after_grace = checked_at >= starts_at + GRACE_PERIOD
    member_count = len(attendance_rows)
    present_count = sum(row.attended is True for row in attendance_rows)
    required_count = 1 if after_grace else member_count // 2 + 1
    return {
        "member_count": member_count,
        "recorded_count": sum(row.attended is not None for row in attendance_rows),
        "present_count": present_count,
        "required_count": required_count,
        "verified": present_count >= required_count,
        "checked_at": checked_at,
        "verification_phase": "after_30_minutes" if after_grace else "before_30_minutes",
    }
