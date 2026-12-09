"""SBM Claims & Reports: the web page.

Start it with:  py -3.12 -m streamlit run app.py

- Students open  …/?event=CODE  and only see their entry form (student_page.py).
- The team sees the claim and report pages after typing the team password (TEAM_PASSWORD).
- The Records page needs the admin password (ADMIN_PASSWORD).
"""
import streamlit as st

from claim_page import claim_page
from claim_tools.storage import LocalStorage, get_storage
from page_common import header, password_gate, secret
from records_page import records_page
from report_page import report_page
from student_page import student_page

st.set_page_config(page_title="SBM Claims & Reports", layout="wide")
header()
storage = get_storage(st.secrets)

# ---------- students ----------
event_code = st.query_params.get("event")
if event_code:
    student_page(storage, event_code)
    st.stop()

# ---------- team ----------
if not password_gate("TEAM_PASSWORD", "team_ok", "Team password"):
    st.stop()

CLAIM_PAGE, REPORT_PAGE, RECORDS_PAGE = "Attendance claim", "Activity report", "Records"
pages = [CLAIM_PAGE, REPORT_PAGE]
if secret("ADMIN_PASSWORD") or isinstance(storage, LocalStorage):
    pages.append(RECORDS_PAGE)
page = st.radio("What do you want to make?", pages, horizontal=True)

if page == CLAIM_PAGE:
    claim_page(storage)
elif page == REPORT_PAGE:
    report_page(storage)
elif password_gate("ADMIN_PASSWORD", "admin_ok", "Admin password"):
    records_page(storage)
