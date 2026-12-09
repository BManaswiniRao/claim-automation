"""Small pieces shared by the pages: secrets, passwords, the heading, saving records."""
import hmac
import io

import streamlit as st
from PIL import Image, ImageOps

from claim_tools import attachments  # noqa: F401  (lets Pillow open iPhone HEIC photos)
from claim_tools.storage import StorageError, running_online, zip_members

ONLINE_URL = "https://sbm-attendance-claims.streamlit.app"


def secret(name):
    try:
        return st.secrets.get(name)
    except Exception:          # no secrets file at all
        return None


def header():
    """Plain institutional heading shown above every page."""
    st.markdown(
        "<div style='text-align:center; line-height:1.4; margin-bottom:0.4rem'>"
        "<div style='font-size:1.15rem; font-weight:600'>CHRIST (Deemed to be University), Bangalore</div>"
        "<div style='font-size:1rem'>School of Business and Management</div>"
        "<div style='font-size:0.9rem; color:#555'>Documentation Team</div></div>",
        unsafe_allow_html=True)
    st.divider()


def password_gate(secret_name, state_key, label):
    """True when the password in Secrets was typed (or none is set). Otherwise shows the box."""
    expected = secret(secret_name)
    if not expected or st.session_state.get(state_key):
        return True
    with st.form(f"gate_{state_key}"):
        typed = st.text_input(label, type="password")
        ok = st.form_submit_button("Open")
    if ok:
        if hmac.compare_digest(typed.encode(), str(expected).encode()):
            st.session_state[state_key] = True
            st.rerun()
        st.error("That password is not right.")
    return False


def app_url():
    if running_online():
        return secret("APP_URL") or ONLINE_URL
    try:
        url = st.context.url or ""
        return url.split("?")[0].rstrip("/") or "http://localhost:8501"
    except Exception:
        return "http://localhost:8501"


def student_link(code):
    return f"{app_url()}/?event={code}"


def small_upload(name, data, max_px=2000):
    """Phone photos are made upright and smaller (JPEG); PDFs and other files stay as they are."""
    if name.lower().endswith(".pdf"):
        return name, data
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    except Exception:
        return name, data
    img.thumbnail((max_px, max_px), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    stem = name.rsplit(".", 1)[0]
    return f"{stem}.jpg", out.getvalue()


def save_to_records(storage, kind, title, dates_text, count, zip_bytes):
    """Files the generated documents. Never blocks the download if it fails."""
    if storage is None:
        st.info("This was not saved to the records: record keeping is not set up yet.")
        return
    with st.spinner(f"Saving a copy to the records ({storage.label})…"):
        try:
            where = storage.save_record(kind, title, dates_text, count, zip_members(zip_bytes))
            st.caption(f"A copy was saved to the records ({storage.label}).")
            return where
        except StorageError as exc:
            st.warning(f"Your files are ready, but the copy for the records was not saved: {exc}")
        except Exception as exc:
            st.warning(f"Your files are ready, but the copy for the records was not saved: {exc}")
