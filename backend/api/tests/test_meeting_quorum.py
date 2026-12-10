from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.domains.meetings.quorum import calculate_quorum


def attendance(attended=None):
    return SimpleNamespace(attended=attended)


def test_ordinary_quorum_uses_floor_half_plus_one():
    start = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)
    rows = [attendance(True), attendance(True), attendance(False), attendance(None), attendance(None)]

    result = calculate_quorum(start, rows, start + timedelta(minutes=29))

    assert result["member_count"] == 5
    assert result["recorded_count"] == 3
    assert result["present_count"] == 2
    assert result["required_count"] == 3  # floor(5 / 2) + 1
    assert result["verified"] is False
    assert result["verification_phase"] == "before_30_minutes"


def test_after_30_minutes_one_present_member_can_sit():
    start = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)
    rows = [attendance(True), attendance(False), attendance(None), attendance(None)]

    before = calculate_quorum(start, rows, start + timedelta(minutes=29, seconds=59))
    at_deadline = calculate_quorum(start, rows, start + timedelta(minutes=30))

    assert before["verification_phase"] == "before_30_minutes"
    assert before["required_count"] == 3
    assert before["verified"] is False
    assert at_deadline["verification_phase"] == "after_30_minutes"
    assert at_deadline["required_count"] == 1
    assert at_deadline["verified"] is True


def test_no_attendees_never_verifies_quorum():
    start = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)

    before = calculate_quorum(start, [], start + timedelta(minutes=5))
    after = calculate_quorum(start, [], start + timedelta(minutes=30))

    assert before["required_count"] == 1 and before["verified"] is False
    assert after["required_count"] == 1 and after["verified"] is False
    assert before["present_count"] == after["present_count"] == 0
