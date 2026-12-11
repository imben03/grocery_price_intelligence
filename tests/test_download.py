from datetime import date

from src.ingest.download_pricecatcher import months_between, months_to_refresh


def test_months_between_is_inclusive():
    assert months_between("2026-01", "2026-03", today=date(2026, 12, 1)) == [
        "2026-01",
        "2026-02",
        "2026-03",
    ]


def test_months_between_stops_at_current_month():
    months = months_between("2026-10", "2027-06", today=date(2026, 12, 11))
    assert months[-1] == "2026-12"


def test_refresh_covers_this_and_last_month_across_new_year():
    assert months_to_refresh(today=date(2027, 1, 5)) == {"2027-01", "2026-12"}
