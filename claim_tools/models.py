"""The shared pieces of data: periods and one student row."""
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

# (name written in the Excel, label shown to the team)
PERIODS = [
    ("Period9_45AM", "9:45 AM"),
    ("Period10_45AM", "10:45 AM"),
    ("Period11_45AM", "11:45 AM"),
    ("Period13_45PM", "1:45 PM"),
    ("Period14_45PM", "2:45 PM"),
    ("Period15_45PM", "3:45 PM"),
]
PERIOD_NAMES = [name for name, _ in PERIODS]
PERIOD_LABELS = [label for _, label in PERIODS]


@dataclass
class StudentRow:
    """One student on one date (a student who missed classes on 2 days = 2 rows)."""
    reg_no: str
    name: str
    class_name: str
    day: date
    periods: set = field(default_factory=set)  # names from PERIOD_NAMES
    physical_pct: Optional[float] = None
    with_claims_pct: Optional[float] = None
