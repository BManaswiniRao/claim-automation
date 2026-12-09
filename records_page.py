"""Records page (admin only): every saved claim and report, searchable."""
import pandas as pd
import streamlit as st

from claim_tools.storage import GoogleStorage, StorageError


def records_page(storage):
    st.title("Records")
    if storage is None:
        st.info("Record keeping is not set up yet.")
        return
    if isinstance(storage, GoogleStorage):
        st.write("Every claim and report generated in the app is saved in the admin's Google Drive, "
                 "in the folder **SBM Claims & Reports → Records → year**. "
                 "Click a folder link below to open it (sign in with the admin Google account).")
    else:
        st.write(f"Every claim and report is saved on this laptop in: `{storage.root / 'Records'}`. "
                 f"The list below is also in `{storage.root / 'Register.csv'}` (opens in Excel).")

    if st.button("Refresh") or "register_cache" not in st.session_state:
        try:
            st.session_state.register_cache = storage.list_register()
        except StorageError as exc:
            st.error(str(exc))
            return
    rows = st.session_state.register_cache
    if not rows:
        st.write("Nothing has been saved yet.")
        return
    table = pd.DataFrame(rows).iloc[::-1]        # newest first
    search = st.text_input("Search (event name, year, type…)")
    if search.strip():
        words = search.lower().split()
        mask = table.apply(lambda r: all(w in " ".join(map(str, r.values)).lower() for w in words),
                           axis=1)
        table = table[mask]
    st.caption(f"{len(table)} saved items")
    config = {}
    if isinstance(storage, GoogleStorage):
        config["Folder"] = st.column_config.LinkColumn("Folder", display_text="Open folder")
    st.dataframe(table, hide_index=True, width="stretch", column_config=config)
