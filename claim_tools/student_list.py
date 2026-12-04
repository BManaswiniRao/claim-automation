"""The student table: reading an uploaded Excel/CSV list and checking the rows."""
import io
import re
from datetime import date, datetime

import pandas as pd

from .models import PERIODS, StudentRow

# Column names shown in the app and used in the sample list
COL_REG = "Reg No"
COL_NAME = "Student Name"
COL_CLASS = "Class Name"
COL_DATE = "Date"
COL_PHYSICAL = "Physical Attendance %"
COL_WITH_CLAIMS = "With Claims Attendance %"
PERIOD_COLS = [label for _, label in PERIODS]          # "9:45 AM" ... "3:45 PM"
ALL_COLS = [COL_REG, COL_NAME, COL_CLASS, COL_DATE, *PERIOD_COLS, COL_PHYSICAL, COL_WITH_CLAIMS]

NO_WORDS = {"", "no", "n", "0", "false", "-", "nan", "none"}


def _norm(text) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _header_aliases():
    aliases = {}
    for col, words in {
        COL_REG: ["regno", "registerno", "registrationno", "registernumber", "regnumber", "reg"],
        COL_NAME: ["studentname", "name"],
        COL_CLASS: ["classname", "class"],
        COL_DATE: ["date"],
        COL_PHYSICAL: ["physicalattendance", "physical"],
        COL_WITH_CLAIMS: ["withclaimsattendance", "withclaims", "withclaimattendance"],
    }.items():
        for w in words:
            aliases[w] = col
    for name, label in PERIODS:      # "Period9_45AM", "9:45 AM", "Period 9:45 AM"...
        for w in (name, label, "period" + label, name.replace("Period", "")):
            aliases[_norm(w)] = label
    return aliases


HEADER_ALIASES = _header_aliases()


def empty_table() -> pd.DataFrame:
    df = pd.DataFrame({c: pd.Series(dtype="object") for c in ALL_COLS})
    for c in PERIOD_COLS:
        df[c] = df[c].astype(bool)
    df[COL_DATE] = pd.Series(dtype="object")
    df[COL_PHYSICAL] = pd.Series(dtype="float")
    df[COL_WITH_CLAIMS] = pd.Series(dtype="float")
    return df


# ---------- small value readers ----------

def _text(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))          # 2420268.0 -> "2420268"
    return str(value).strip()


def _date(value):
    if value is None or (not isinstance(value, (date, datetime)) and pd.isna(value)):
        return None
    if isinstance(value, pd.Timestamp):
        return value.date()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%d.%m.%y",
                "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


def _ticked(value) -> bool:
    if isinstance(value, bool):
        return value
    return _norm(_text(value)) not in NO_WORDS


def _number(value):
    text = _text(value).replace("%", "").strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return "bad"


# ---------- upload ----------

def read_uploaded_list(filename: str, data: bytes) -> pd.DataFrame:
    """Read an uploaded .xlsx/.xls/.csv list into the app's table format."""
    if filename.lower().endswith(".csv"):
        raw = pd.read_csv(io.BytesIO(data), dtype=object)
    else:
        raw = pd.read_excel(io.BytesIO(data), dtype=object)

    mapping = {}
    for col in raw.columns:
        target = HEADER_ALIASES.get(_norm(col))
        if target and target not in mapping.values():
            mapping[col] = target
    missing = [c for c in (COL_REG, COL_NAME, COL_CLASS, COL_DATE) if c not in mapping.values()]
    if missing:
        raise ValueError(
            "The uploaded list is missing these columns: " + ", ".join(missing)
            + ". Download the sample list to see the right column names.")

    raw = raw.rename(columns=mapping)
    table = empty_table()
    rows = []
    for _, r in raw.iterrows():
        if all(_text(r.get(c)) == "" for c in (COL_REG, COL_NAME, COL_CLASS)):
            continue  # empty line
        row = {
            COL_REG: _text(r.get(COL_REG)),
            COL_NAME: _text(r.get(COL_NAME)),
            COL_CLASS: _text(r.get(COL_CLASS)),
            COL_DATE: _date(r.get(COL_DATE)),
        }
        for c in PERIOD_COLS:
            row[c] = _ticked(r.get(c)) if c in raw.columns else False
        for c in (COL_PHYSICAL, COL_WITH_CLAIMS):
            n = _number(r.get(c)) if c in raw.columns else None
            row[c] = n if isinstance(n, float) else None
        rows.append(row)
    if rows:
        table = pd.DataFrame(rows, columns=ALL_COLS)
    return table


def sample_list_bytes() -> bytes:
    """A small example list the team can download and copy."""
    example = pd.DataFrame([
        {COL_REG: "2420101", COL_NAME: "Example Student", COL_CLASS: "6 BBA A",
         COL_DATE: "19/11/2026", "9:45 AM": "Yes", "10:45 AM": "Yes", "11:45 AM": "",
         "1:45 PM": "", "2:45 PM": "", "3:45 PM": "", COL_PHYSICAL: 72.5, COL_WITH_CLAIMS: 95},
        {COL_REG: "2620102", COL_NAME: "Another Student", COL_CLASS: "2 BBA B",
         COL_DATE: "19/11/2026", "9:45 AM": "", "10:45 AM": "", "11:45 AM": "",
         "1:45 PM": "Yes", "2:45 PM": "Yes", "3:45 PM": "Yes", COL_PHYSICAL: 80, COL_WITH_CLAIMS: 100},
    ], columns=ALL_COLS)
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        example.to_excel(writer, index=False, sheet_name="Students")
        ws = writer.sheets["Students"]
        for col, width in zip("ABCDEFGHIJKLM", [12, 22, 12, 12, 9, 9, 9, 9, 9, 9, 22, 24]):
            ws.column_dimensions[col].width = width
    return out.getvalue()


# ---------- checking the table ----------

def table_to_rows(table: pd.DataFrame):
    """Turn the app table into StudentRows. Returns (rows, list_of_problems)."""
    rows, problems = [], []
    for i, r in enumerate(table.to_dict("records"), start=1):
        reg, name, cls = _text(r.get(COL_REG)), _text(r.get(COL_NAME)), _text(r.get(COL_CLASS))
        day = _date(r.get(COL_DATE))
        periods = {pname for pname, label in PERIODS if _ticked(r.get(label, False))}
        physical, with_claims = _number(r.get(COL_PHYSICAL)), _number(r.get(COL_WITH_CLAIMS))
        if not (reg or name or cls or day or periods):
            continue  # blank row
        who = f"Student row {i}" + (f" ({name})" if name else "")
        problems_before = len(problems)
        missing = [label for label, v in ((COL_REG, reg), (COL_NAME, name),
                                          (COL_CLASS, cls), (COL_DATE, day)) if not v]
        if missing:
            problems.append(f"{who}: please fill in {', '.join(missing)}.")
        if not periods:
            problems.append(f"{who}: tick at least one period that was missed.")
        for label, v in ((COL_PHYSICAL, physical), (COL_WITH_CLAIMS, with_claims)):
            if v is None:
                problems.append(f"{who}: please fill in {label}.")
            elif v == "bad" or not 0 <= v <= 100:
                problems.append(f"{who}: {label} must be a number from 0 to 100.")
        if len(problems) == problems_before:
            rows.append(StudentRow(reg, name, cls, day, periods, physical, with_claims))
    return rows, problems
