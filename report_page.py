"""Activity Report page (shown inside app.py)."""
import re
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from claim_tools.activity_report import (ActivityReport, Speaker, build_report_zip,
                                         check_report, report_dates_text)
from claim_tools.ai_draft import DraftError, draft_synopsis, find_api_key
from claim_tools.pdf_convert import PdfConversionError

PHOTO_TYPES = ["jpg", "jpeg", "png", "heic", "heif", "webp"]
SPEAKER_COLS = ["Name", "Title/Position", "Organization", "Title of Presentation"]


def _lines(text):
    """One point per line; drops empty lines and any bullet or number the person typed."""
    points = [re.sub(r"^\s*(?:[•\-*–·]|\d{1,2}[.)])\s*", "", line).strip()
              for line in (text or "").splitlines()]
    return [p for p in points if p]


def header():
    """Plain institutional heading shown above every page."""
    st.markdown(
        "<div style='text-align:center; line-height:1.4; margin-bottom:0.4rem'>"
        "<div style='font-size:1.15rem; font-weight:600'>CHRIST (Deemed to be University), Bangalore</div>"
        "<div style='font-size:1rem'>School of Business and Management</div>"
        "<div style='font-size:0.9rem; color:#555'>Documentation Team</div></div>",
        unsafe_allow_html=True)
    st.divider()


def report_page():
    state = st.session_state
    state.setdefault("rep_speakers", pd.DataFrame(columns=SPEAKER_COLS, dtype="string"))
    state.setdefault("rep_result", None)
    for key in ("rep_highlights", "rep_takeaways", "rep_summary"):
        state.setdefault(key, "")

    st.title("Activity Report")
    st.write("Fill in the steps below, then press **Generate report**. "
             "You get one ZIP with the report as Word and PDF, in the usual format.")

    # ---------- 1 ----------
    st.header("1. General information")
    a, b = st.columns(2)
    with a:
        activity_type = st.text_input("Type of Activity", placeholder="e.g. Valedictory Ceremony")
        title = st.text_input("Title of the Activity", placeholder="e.g. VISTAS 2026 – XORDIUM")
        first_day = st.date_input("Date", value=date.today(), format="DD/MM/YYYY")
        more_days = st.checkbox("The activity ran over more than one day")
        last_day = first_day
        if more_days:
            last_day = st.date_input("Last day", value=first_day + timedelta(days=1),
                                     min_value=first_day, format="DD/MM/YYYY")
    with b:
        time = st.text_input("Time", placeholder="e.g. 1:45PM - 4:45PM")
        venue = st.text_input("Venue", placeholder="e.g. Main Auditorium, CHRIST (Deemed to be "
                                                   "University), Bangalore Central Campus")
        collaboration = st.text_input("Collaboration/Sponsor (if any)", value="Nil")
    days = [first_day + timedelta(days=i) for i in range((last_day - first_day).days + 1)]
    st.caption(f"Date in the report: **{report_dates_text(days)}**")

    # ---------- 2 ----------
    st.header("2. Speaker / Guest / Presenter")
    st.write("One row per speaker. Leave the table empty if there was no speaker "
             "(the report will say **Nil**).")
    speakers_table = st.data_editor(
        state.rep_speakers, num_rows="dynamic", hide_index=True, width="stretch",
        column_config={c: st.column_config.TextColumn(c) for c in SPEAKER_COLS},
        key="rep_speaker_editor")
    speakers = []
    for _, row in speakers_table.fillna("").iterrows():
        values = [str(row[c]).strip() for c in SPEAKER_COLS]
        if any(values):
            speakers.append(Speaker(*values))

    # ---------- 3 ----------
    st.header("3. Participants")
    a, b = st.columns(2)
    with a:
        participant_type = st.text_input("Type of Participants", value="Students")
    with b:
        participant_count = st.text_input("No. of Participants", placeholder="e.g. 450")

    # ---------- 4 ----------
    st.header("4. What happened (synopsis)")
    api_key = find_api_key(st.secrets)
    notes = st.text_area(
        "Your rough notes about the event",
        height=180,
        placeholder="Write what happened, in any order and any style. For example:\n"
                    "emcees introduced, welcome address by Dr. X (coordinator), chief guest "
                    "Mrs. Y (MD, Z company) spoke about taking risks and small acts of goodness, "
                    "main video shown, prize distribution, vote of thanks by Ms. W, national anthem")
    if st.button("Draft from notes (AI)", disabled=not api_key,
                 help="Writes the Highlights, Key Takeaways and Summary from your notes. "
                      "You can change the text afterwards."):
        details = "\n".join([
            f"Type of Activity: {activity_type}", f"Title: {title}",
            f"Date: {report_dates_text(days)}", f"Time: {time}", f"Venue: {venue}",
            f"Collaboration/Sponsor: {collaboration}",
            "Speakers: " + ("; ".join(f"{s.name}, {s.position}, {s.organisation}, "
                                      f"talk: {s.topic}" for s in speakers) or "none"),
            f"Participants: {participant_count} {participant_type}"])
        with st.spinner("Writing a draft… this takes about half a minute."):
            try:
                draft = draft_synopsis(details, notes, api_key)
                state.rep_highlights = "\n".join(draft.highlights)
                state.rep_takeaways = "\n".join(draft.takeaways)
                state.rep_summary = draft.summary
                st.success("Draft ready below. Please read it and correct anything that is wrong.")
            except DraftError as exc:
                st.error(str(exc))
    if not api_key:
        st.caption("The AI helper is not switched on yet, so please type these parts yourself.")

    highlights = st.text_area("Highlights of the Activity (one point per line)",
                              key="rep_highlights", height=220)
    takeaways = st.text_area("Key Takeaways (one point per line)", key="rep_takeaways", height=200)
    summary = st.text_area("Summary of the Activity", key="rep_summary", height=150)
    follow_up = st.text_area("Follow-up plan (optional)", height=70)

    # ---------- 5 ----------
    st.header("5. Report prepared by")
    a, b = st.columns(2)
    with a:
        organiser = st.text_input("Name of the Organiser", value="Team Documentation")
    with b:
        designation = st.text_input("Designation/Title (optional)")

    # ---------- 6 ----------
    st.header("6. Annexure")
    a, b = st.columns(2)
    with a:
        photos = st.file_uploader("Photos of the activity (required)", type=PHOTO_TYPES,
                                  accept_multiple_files=True,
                                  help="They are placed 2 per row, all the same size.")
    with b:
        poster = st.file_uploader("Poster of the activity (optional)", type=PHOTO_TYPES)

    # ---------- Generate ----------
    st.divider()
    if st.button("Generate report", type="primary", width="stretch"):
        state.rep_result = None
        report = ActivityReport(
            activity_type=activity_type, title=title, dates=days, time=time, venue=venue,
            collaboration=collaboration, speakers=speakers,
            participant_type=participant_type, participant_count=participant_count,
            highlights=_lines(highlights), takeaways=_lines(takeaways), summary=summary,
            follow_up=follow_up, organiser=organiser, designation=designation,
            photos=[(p.name, p.getvalue()) for p in (photos or [])],
            poster=(poster.name, poster.getvalue()) if poster else None)
        problems = check_report(report)
        if problems:
            st.error("**Please fix these first:**\n\n" + "\n".join(f"- {p}" for p in problems))
        else:
            with st.spinner("Making your report… this can take up to a minute."):
                try:
                    state.rep_result = build_report_zip(report)
                except PdfConversionError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(f"Something went wrong: {exc}")

    if state.rep_result:
        zip_name, zip_bytes = state.rep_result
        st.success("Done! Download your report below and check it before submitting.")
        st.download_button(f"Download {zip_name}", zip_bytes, file_name=zip_name,
                           mime="application/zip", type="primary", width="stretch")
