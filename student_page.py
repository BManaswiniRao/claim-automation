"""The page students see when they open an event link (…/?event=CODE).

They only see a short form for themselves. They never see other students or the team pages.
"""
from datetime import date

import streamlit as st

from claim_tools.attachments import ALLOWED_TYPES
from claim_tools.bundle import FEST
from claim_tools.dates import long_date
from claim_tools.models import PERIOD_LABELS
from claim_tools.storage import StorageError
from page_common import small_upload

MAX_FILE_MB = 15


def student_page(storage, code):
    code = str(code).strip().upper()
    if storage is None:
        st.error("This link cannot be used yet: the app's record keeping is not set up. "
                 "Please tell the documentation team.")
        return
    try:
        event = storage.get_event(code)
    except StorageError as exc:
        st.error(str(exc))
        return
    if not event:
        st.error("This link is not valid. Please check it with the documentation team.")
        return

    days = [date.fromisoformat(d) for d in event["dates"]]
    st.title("Attendance Claim Entry")
    st.write(f"**{event['name']}**")
    st.write("Date(s): " + ", ".join(long_date(d) for d in days))
    if not event.get("open"):
        st.info("Entries for this event are closed. Please contact the documentation team.")
        return

    if st.session_state.get(f"sent_{code}"):
        st.success("Thank you. Your entry has been received. You can close this page.")
        if st.button("Fill another entry (for a different student)"):
            st.session_state[f"sent_{code}"] = False
            st.rerun()
        return

    st.write("Fill in your own details. If you make a mistake, simply fill the form again; "
             "your latest entry is the one that counts.")
    with st.form("student_entry"):
        a, b, c = st.columns(3)
        reg_no = a.text_input("Register number")
        name = b.text_input("Full name (as in college records)")
        class_name = c.text_input("Class", placeholder="e.g. 6 BBA A")

        st.markdown("**Tick the periods you missed**")
        ticks = {}
        for d in days:
            st.write(long_date(d))
            cols = st.columns(len(PERIOD_LABELS))
            ticks[d] = [label for col, label in zip(cols, PERIOD_LABELS)
                        if col.checkbox(label, key=f"p_{d}_{label}")]

        a, b = st.columns(2)
        physical = a.number_input("Physical attendance % (without this claim)", min_value=0.0,
                                  max_value=100.0, value=None, step=0.01, format="%.2f")
        with_claims = b.number_input("Attendance % with this claim", min_value=0.0,
                                     max_value=100.0, value=None, step=0.01, format="%.2f")
        certificates = []
        if event["type"] == FEST:
            certificates = st.file_uploader(
                "Your participation certificate (photo or PDF)", type=ALLOWED_TYPES,
                accept_multiple_files=True)
        sent = st.form_submit_button("Submit", type="primary")

    if not sent:
        return
    problems = []
    for value, label in ((reg_no, "register number"), (name, "full name"), (class_name, "class")):
        if not value.strip():
            problems.append(f"Please fill in your {label}.")
    if not any(ticks.values()):
        problems.append("Please tick at least one period you missed.")
    if physical is None or with_claims is None:
        problems.append("Please fill in both attendance percentages.")
    elif with_claims < physical:
        problems.append("The attendance % with this claim should not be lower than the physical %.")
    if event["type"] == FEST and not certificates:
        problems.append("Please upload your participation certificate.")
    for f in certificates or []:
        if f.size > MAX_FILE_MB * 1024 * 1024:
            problems.append(f"{f.name} is too big (more than {MAX_FILE_MB} MB).")
    if problems:
        st.error("**Please fix these first:**\n\n" + "\n".join(f"- {p}" for p in problems))
        return

    submission = {
        "reg_no": reg_no.strip(), "name": name.strip(), "class": class_name.strip(),
        "entries": {d.isoformat(): periods for d, periods in ticks.items() if periods},
        "physical": physical, "with_claims": with_claims,
    }
    files = [small_upload(f.name, f.getvalue()) for f in certificates or []]
    with st.spinner("Sending…"):
        try:
            storage.add_submission(code, submission, files)
        except StorageError as exc:
            st.error(f"Your entry was not sent. {exc}")
            return
    st.session_state[f"sent_{code}"] = True
    st.rerun()
