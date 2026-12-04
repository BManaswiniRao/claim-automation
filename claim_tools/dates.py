"""Date wording used in the Excel title and the letters, e.g. "19th November 2026"."""
from datetime import date


def ordinal_suffix(day: int) -> str:
    if 11 <= day % 100 <= 13:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")


def long_date(d: date) -> str:
    """29th October 2026 (plain text, used in the Excel title)."""
    return f"{d.day}{ordinal_suffix(d.day)} {d:%B %Y}"


def sheet_name(d: date) -> str:
    """29.10.26, the sheet names used in the team's sample Excel."""
    return f"{d.day}.{d.month}.{d:%y}"


def date_segments(dates) -> list:
    """Wording for one or more dates, split into pieces for Word.

    Returns a list of (text, is_superscript). The "th"/"st"/... parts are superscript,
    exactly like the team's sample letters.

    19 Nov                     -> 19th November 2026
    19, 20 Nov                 -> 19th and 20th November 2026
    28 Oct, 3 Nov, 4 Nov       -> 28th October, 3rd and 4th November 2026
    """
    days = sorted(set(dates))
    if not days:
        return []

    # group days by month
    groups = []
    for d in days:
        if groups and (groups[-1][0].year, groups[-1][0].month) == (d.year, d.month):
            groups[-1].append(d)
        else:
            groups.append([d])

    segments = []

    def add_joiner(i, total):
        if i == 0:
            return
        segments.append((" and " if i == total - 1 else ", ", False))

    for gi, group in enumerate(groups):
        add_joiner(gi, len(groups))
        for di, d in enumerate(group):
            add_joiner(di, len(group))
            segments.append((str(d.day), False))
            segments.append((ordinal_suffix(d.day), True))
        last_of_year = gi == len(groups) - 1 or groups[gi + 1][0].year != group[0].year
        month_text = f" {group[0]:%B}" + (f" {group[0].year}" if last_of_year else "")
        segments.append((month_text, False))
    return segments


def plain_text(segments) -> str:
    return "".join(text for text, _ in segments)
