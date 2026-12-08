"""Attendance Claim Generator (+ Activity Report page): the web page.

Start it with:  py -3.12 -m streamlit run app.py
"""
from datetime import date

import streamlit as st

from claim_tools.attachments import ALLOWED_TYPES
from claim_tools.bundle import FEST, OTHER, Claim, build_zip, check_claim
from claim_tools.dates import date_segments, plain_text
from claim_tools.pdf_convert import PdfConversionError
from report_page import report_page
from claim_tools.student_list import (ALL_COLS, COL_CLASS, COL_DATE, COL_NAME, COL_PHYSICAL,
                                      COL_REG, COL_WITH_CLAIMS, PERIOD_COLS, empty_table,
                                      read_uploaded_list, sample_list_bytes, table_to_rows)

PHOTO_TYPES = ["jpg", "jpeg", "png", "heic", "heif", "webp"]

st.set_page_config(page_title="SBM Claims & Reports", page_icon="📝", layout="wide")

CLAIM_PAGE, REPORT_PAGE = "📝 Attendance claim", "📄 Activity report"
page = st.radio("What do you want to make?", [CLAIM_PAGE, REPORT_PAGE], horizontal=True)
if page == REPORT_PAGE:
    report_page()
    st.stop()

# ---------- remembered between clicks ----------
state = st.session_state
state.setdefault("students", empty_table())
state.setdefault("editor_version", 0)
state.setdefault("last_upload", None)
state.setdefault("result", None)


def as_files(uploads):
    return [(u.name, u.getvalue()) for u in (uploads or [])]


st.title("📝 Attendance Claim Generator")
st.write("Fill in the four steps below, then press **Generate**. "
         "You get one ZIP file with everything ready to submit.")

# ---------- Step 1 ----------
st.header("1. Claim type")
claim_type = st.radio("What kind of claim is this?", [FEST, OTHER], horizontal=True,
                      label_visibility="collapsed")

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
        event_name = st.text_input("Fest name and place",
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
st.write("Type the students into the table, **or** upload a list. One row = one student on one date. "
         "Tick the periods they missed.")
up_col, sample_col = st.columns([3, 1])
with up_col:
    upload = st.file_uploader("Upload a student list (Excel or CSV) — optional",
                              type=["xlsx", "xls", "csv"])
with sample_col:
    st.write("")
    st.download_button("⬇️ Download sample list", sample_list_bytes(),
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
if claim_type == FEST:
    st.header("4. Fest attachments")
    st.write("All four are required. They go into one PDF in this order: "
             "certificates → email approval → event photos. The geotag photo goes inside the cover letter.")
    a, b = st.columns(2)
    with a:
        certificates = st.file_uploader("Participation certificates", type=ALLOWED_TYPES,
                                        accept_multiple_files=True)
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
if st.button("✅ Generate", type="primary", width="stretch"):
    state.result = None
    claim = Claim(
        claim_type=claim_type, excel_title=excel_title, letter_date=letter_date, rows=rows,
        event_name=event_name, subject=subject, claim_under=claim_under,
        contribution=contribution, role=role,
        certificates=as_files(certificates), email_approval=as_files(email_approval),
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
    zip_name, zip_bytes = state.result
    st.success("Done! Download your claim below and check the files before submitting.")
    st.download_button(f"⬇️ Download {zip_name}", zip_bytes, file_name=zip_name,
                       mime="application/zip", type="primary", width="stretch")
