"""Attendance Claim page (shown inside app.py)."""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from claim_tools.attachments import ALLOWED_TYPES
from claim_tools.bundle import FEST, OTHER, Claim, build_zip, check_claim
from claim_tools.dates import date_segments, long_date, plain_text
from claim_tools.pdf_convert import PdfConversionError
from claim_tools.storage import StorageError
from claim_tools.student_list import (ALL_COLS, COL_CLASS, COL_DATE, COL_NAME, COL_PHYSICAL,
                                      COL_REG, COL_WITH_CLAIMS, PERIOD_COLS, empty_table,
                                      read_uploaded_list, sample_list_bytes, table_to_rows)
from page_common import save_to_records, student_link

PHOTO_TYPES = ["jpg", "jpeg", "png", "heic", "heif", "webp"]


def as_files(uploads):
    return [(u.name, u.getvalue()) for u in (uploads or [])]


def submissions_to_table(submissions):
    """Student entries -> the claim table (one row per student per date).
    If a student sent the form twice, only the latest entry is used."""
    latest = {}
    for s in submissions:
        latest[str(s.get("reg_no", "")).strip().upper()] = s
    rows = []
    for s in latest.values():
        for day, periods in sorted((s.get("entries") or {}).items()):
            row = {COL_REG: s.get("reg_no", ""), COL_NAME: s.get("name", ""),
                   COL_CLASS: s.get("class", ""), COL_DATE: date.fromisoformat(day),
                   COL_PHYSICAL: s.get("physical"), COL_WITH_CLAIMS: s.get("with_claims")}
            for label in PERIOD_COLS:
                row[label] = label in periods
            rows.append(row)
    table = pd.DataFrame(rows, columns=ALL_COLS) if rows else empty_table()
    return table, list(latest.values())


def _load_entries(storage, event):
    """Button action: put the students' entries and certificates into the claim."""
    state = st.session_state
    try:
        subs = storage.list_submissions(event["code"])
        table, latest = submissions_to_table(subs)
        certs = []
        for s in latest:
            for f in s.get("files") or []:
                certs.append((f"{s.get('reg_no', '')} {f['name']}", storage.get_file(f["id"])))
    except StorageError as exc:
        state.load_message = ("error", str(exc))
        return
    state.students = table
    state.editor_version += 1
    state.student_certificates = certs
    state.claim_type = event["type"]
    if event["type"] == FEST:
        state.event_name = event["name"]
    state.load_message = ("success", f"Loaded {len(latest)} students ({len(table)} rows) and "
                                     f"{len(certs)} certificates from the student link. "
                                     "Check them in step 3.")


def student_link_section(storage):
    state = st.session_state
    st.header("Collect details from students (optional)")
    if storage is None:
        st.info("Student links need record keeping, which is not set up yet. "
                "You can still type or upload the students in step 3.")
        return
    st.write("Create a link, share it on WhatsApp, and students fill in their own details and "
             "certificates. Then press **Load entries** to bring them into this claim.")

    if "events_cache" not in state:
        try:
            state.events_cache = storage.list_events()
        except StorageError as exc:
            st.error(str(exc))
            return
    events = sorted(state.events_cache, key=lambda e: e.get("created", ""), reverse=True)

    with st.expander("Create a new student link"):
        with st.form("new_event", clear_on_submit=True):
            name = st.text_input("Event name and place",
                                 placeholder="e.g. Zerodha Varsity Quiz - Christ University, Bannerghatta")
            kind = st.radio("Claim type", [FEST, OTHER], horizontal=True)
            a, b = st.columns(2)
            first = a.date_input("First day missed", value=date.today(), format="DD/MM/YYYY")
            last = b.date_input("Last day missed", value=date.today(), format="DD/MM/YYYY")
            create = st.form_submit_button("Create link", type="primary")
        if create:
            if not name.strip():
                st.error("Please type the event name.")
            elif last < first:
                st.error("The last day cannot be before the first day.")
            elif (last - first).days > 30:
                st.error("That is more than a month of dates. Please check the days.")
            else:
                days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
                try:
                    ev = storage.create_event(name.strip(), kind, days)
                    state.events_cache = state.events_cache + [ev]
                    state.chosen_event = ev["code"]
                    st.rerun()
                except StorageError as exc:
                    st.error(str(exc))

    if not events:
        return
    labels = {e["code"]: f"{e['name']}  ({', '.join(long_date(date.fromisoformat(d)) for d in e['dates'][:3])}"
                         f"{'…' if len(e['dates']) > 3 else ''})" + ("" if e.get("open") else "  [closed]")
              for e in events}
    codes = [e["code"] for e in events]
    default = codes.index(state.get("chosen_event")) if state.get("chosen_event") in codes else 0
    code = st.selectbox("Student link", codes, index=default, format_func=labels.get)
    state.chosen_event = code
    ev = next(e for e in events if e["code"] == code)

    st.write("Share this link with the students:")
    st.code(student_link(code), language=None)
    a, b, c = st.columns(3)
    if a.button("Load entries into this claim", type="primary", width="stretch"):
        with st.spinner("Loading the students' entries…"):
            _load_entries(storage, ev)
    if b.button("Stop accepting entries" if ev.get("open") else "Accept entries again",
                width="stretch"):
        try:
            storage.set_event_open(code, not ev.get("open"))
            ev["open"] = not ev.get("open")
            st.rerun()
        except StorageError as exc:
            st.error(str(exc))
    if c.button("Refresh list", width="stretch"):
        state.pop("events_cache", None)
        st.rerun()
    kind, text = state.pop("load_message", (None, None))
    if kind == "success":
        st.success(text)
    elif kind == "error":
        st.error(text)


def claim_page(storage):
    state = st.session_state
    state.setdefault("students", empty_table())
    state.setdefault("editor_version", 0)
    state.setdefault("last_upload", None)
    state.setdefault("result", None)
    state.setdefault("student_certificates", [])
    state.setdefault("claim_type", FEST)
    state.setdefault("event_name", "")

    st.title("Attendance Claim")
    st.write("Fill in the steps below, then press **Generate**. "
             "You get one ZIP file with everything ready to print and submit.")

    student_link_section(storage)

    # ---------- Step 1 ----------
    st.header("1. Claim type")
    claim_type = st.radio("What kind of claim is this?", [FEST, OTHER], horizontal=True,
                          label_visibility="collapsed", key="claim_type")

    # ---------- Step 2 ----------
    st.header("2. Event details")
    left, right = st.columns(2)
    with left:
        letter_date = st.date_input("Date on the cover letter", value=date.today(), format="DD/MM/YYYY")
        excel_title = st.text_input(
            "Claim title for the Excel",
            placeholder="e.g. Esprit Preparation Claims",
            help="Each Excel sheet title will read: Claim Sheet for 19th November 2026 - <this title>")
    with right:
        if claim_type == FEST:
            event_name = st.text_input("Fest name and place", key="event_name",
                                       placeholder="e.g. Zerodha Varsity Quiz - Christ University, Bannerghatta")
            subject = claim_under = contribution = role = ""
        else:
            event_name = ""
            subject = st.text_input("Subject (after 'Request for yellow form claims for')",
                                    placeholder="e.g. Work Contribution Claims for Esprit 2027")
            claim_under = st.text_input("Claims under", placeholder="e.g. Work Contribution Claims")
            contribution = st.text_input("Contributed towards",
                                         placeholder="e.g. the organisation of Esprit 2027")
            role = st.text_input("Serving as", placeholder="e.g. as Head of Logistics for Esprit 2027")
    st.caption("The dates written in the cover letter are taken from the dates in the student list below.")

    # ---------- Step 3 ----------
    st.header("3. Students")
    st.write("Students loaded from a link appear here. You can also type them in, or upload a list. "
             "One row = one student on one date. Tick the periods they missed.")
    up_col, sample_col = st.columns([3, 1])
    with up_col:
        upload = st.file_uploader("Upload a student list (Excel or CSV) — optional",
                                  type=["xlsx", "xls", "csv"])
    with sample_col:
        st.write("")
        st.download_button("Download sample list", sample_list_bytes(),
                           file_name="sample_student_list.xlsx", width="stretch")

    if upload is not None and upload.file_id != state.last_upload:
        state.last_upload = upload.file_id
        try:
            state.students = read_uploaded_list(upload.name, upload.getvalue())
            state.editor_version += 1
            st.success(f"Loaded {len(state.students)} student rows from {upload.name}. "
                       "Check them in the table below.")
        except Exception as exc:  # show the problem in plain words
            st.error(f"Could not read that list: {exc}")

    column_config = {
        COL_REG: st.column_config.TextColumn(COL_REG, width="small"),
        COL_NAME: st.column_config.TextColumn(COL_NAME, width="medium"),
        COL_CLASS: st.column_config.TextColumn(COL_CLASS, width="small", help="e.g. 6 BBA A"),
        COL_DATE: st.column_config.DateColumn(COL_DATE, format="DD/MM/YYYY", width="small"),
        COL_PHYSICAL: st.column_config.NumberColumn("Physical %", min_value=0, max_value=100,
                                                    help=COL_PHYSICAL, width="small"),
        COL_WITH_CLAIMS: st.column_config.NumberColumn("With claims %", min_value=0, max_value=100,
                                                       help=COL_WITH_CLAIMS, width="small"),
    }
    for label in PERIOD_COLS:
        column_config[label] = st.column_config.CheckboxColumn(label, default=False, width="small")

    students_table = st.data_editor(
        state.students[ALL_COLS], column_config=column_config, num_rows="dynamic",
        hide_index=True, width="stretch", key=f"students_{state.editor_version}")
    rows, student_problems = table_to_rows(students_table)
    if rows:
        dates_text = plain_text(date_segments([r.day for r in rows]))
        st.caption(f"{len(rows)} student rows · dates: {dates_text}")

    # ---------- Step 4 ----------
    certificates = email_approval = photos = []
    geotag = None
    from_students = state.student_certificates
    if claim_type == FEST:
        st.header("4. Fest attachments")
        st.write("All four are required. They go into one PDF in this order: "
                 "certificates → email approval → event photos. "
                 "The geotag photo goes inside the cover letter.")
        a, b = st.columns(2)
        with a:
            certificates = st.file_uploader("Participation certificates", type=ALLOWED_TYPES,
                                            accept_multiple_files=True)
            if from_students:
                st.caption(f"{len(from_students)} certificates sent by students will also be "
                           "included (before any you upload here).")
            photos = st.file_uploader("Event photos", type=ALLOWED_TYPES, accept_multiple_files=True)
        with b:
            email_approval = st.file_uploader("Email approval (screenshot or PDF)", type=ALLOWED_TYPES,
                                              accept_multiple_files=True)
            geotag = st.file_uploader("Geotagged photo", type=PHOTO_TYPES)
    else:
        st.header("4. Attachments")
        st.write("Not needed for this claim type.")

    # ---------- Generate ----------
    st.divider()
    if st.button("Generate", type="primary", width="stretch"):
        state.result = None
        all_certificates = (list(from_students) if claim_type == FEST else []) + as_files(certificates)
        claim = Claim(
            claim_type=claim_type, excel_title=excel_title, letter_date=letter_date, rows=rows,
            event_name=event_name, subject=subject, claim_under=claim_under,
            contribution=contribution, role=role,
            certificates=all_certificates, email_approval=as_files(email_approval),
            photos=as_files(photos), geotag=(geotag.name, geotag.getvalue()) if geotag else None,
        )
        problems = check_claim(claim) + student_problems
        if problems:
            st.error("**Please fix these first:**\n\n" + "\n".join(f"- {p}" for p in problems))
        else:
            with st.spinner("Making your files… this can take up to a minute."):
                try:
                    state.result = build_zip(claim)
                except PdfConversionError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(f"Something went wrong: {exc}")
            if state.result:
                title = event_name if claim_type == FEST else subject
                save_to_records(storage, "Attendance claim", title.strip(),
                                plain_text(date_segments([r.day for r in rows])),
                                len({r.reg_no for r in rows}), state.result[1])

    if state.result:
        zip_name, zip_bytes = state.result
        st.success("Done! Download your claim below and check the files before printing.")
        st.download_button(f"Download {zip_name}", zip_bytes, file_name=zip_name,
                           mime="application/zip", type="primary", width="stretch")
