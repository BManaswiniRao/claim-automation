"""Where everything is kept: student links (events), student entries, and the records archive.

Two places it can be kept:
- GoogleStorage: the admin's Google Drive + a Google Sheet, through the small Google Apps Script
  in tools/google_storage_script.gs. Used online. Needs STORAGE_URL and STORAGE_TOKEN in Secrets.
- LocalStorage: a "records" folder next to the app. Used on this laptop when no Google storage
  is set up (the folder is in OneDrive, so it is backed up too). Never committed to git.
"""
import base64
import csv
import io
import json
import mimetypes
import re
import secrets as pysecrets
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL_ROOT = ROOT / "records"
CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # no 0/O or 1/I mix-ups

REGISTER_COLS = ["Saved on", "Type", "Title", "Date(s)", "Count", "Folder"]


class StorageError(Exception):
    """A problem talking to the storage, in plain words."""


def new_code(length=6) -> str:
    return "".join(pysecrets.choice(CODE_LETTERS) for _ in range(length))


def now_text() -> str:
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def clean_name(text: str, limit=80) -> str:
    text = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", str(text))
    return re.sub(r"\s+", " ", text).strip()[:limit] or "Untitled"


def mime_of(name: str) -> str:
    return mimetypes.guess_type(name)[0] or "application/octet-stream"


# Event = {"code", "name", "type", "dates": ["2026-11-19", ...], "created", "open": bool}
# Submission = {"submitted", "reg_no", "name", "class", "entries": {"2026-11-19": ["9:45 AM", ...]},
#               "physical", "with_claims", "files": [{"id", "name"}]}


class LocalStorage:
    label = "this laptop (records folder)"

    def __init__(self, root: Path = LOCAL_ROOT):
        self.root = Path(root)

    # --- small helpers ---
    def _read(self, name, default):
        path = self.root / name
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))

    def _write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")

    # --- events ---
    def create_event(self, name, event_type, dates):
        events = self._read("events.json", [])
        event = {"code": new_code(), "name": name, "type": event_type,
                 "dates": [d.isoformat() for d in dates], "created": now_text(), "open": True}
        events.append(event)
        self._write("events.json", events)
        return event

    def list_events(self):
        return self._read("events.json", [])

    def get_event(self, code):
        return next((e for e in self.list_events() if e["code"] == code), None)

    def set_event_open(self, code, is_open):
        events = self.list_events()
        for e in events:
            if e["code"] == code:
                e["open"] = bool(is_open)
        self._write("events.json", events)

    # --- student entries ---
    def add_submission(self, code, submission, files):
        folder = self.root / "student uploads" / code
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        refs = []
        for i, (name, data) in enumerate(files):
            stored = f"{stamp}-{i} {clean_name(submission['reg_no'], 20)} {clean_name(name, 60)}"
            (folder / stored).write_bytes(data)
            refs.append({"id": f"student uploads/{code}/{stored}", "name": name})
        submission = {**submission, "submitted": now_text(), "files": refs}
        subs = self._read(f"student uploads/{code}/entries.json", [])
        subs.append(submission)
        self._write(f"student uploads/{code}/entries.json", subs)

    def list_submissions(self, code):
        return self._read(f"student uploads/{code}/entries.json", [])

    def get_file(self, file_id):
        return (self.root / file_id).read_bytes()

    # --- records archive ---
    def save_record(self, kind, title, dates_text, count, files):
        """files: [(name, bytes)]. Returns where it was saved (text)."""
        year = datetime.now().strftime("%Y")
        folder_name = clean_name(f"{datetime.now():%Y-%m-%d} {kind} - {title}")
        folder = self.root / "Records" / year / folder_name
        n = 2
        while folder.exists():
            folder = folder.with_name(f"{folder_name} ({n})")
            n += 1
        folder.mkdir(parents=True)
        for name, data in files:
            (folder / clean_name(name, 120)).write_bytes(data)
        register = self.root / "Register.csv"
        new = not register.exists()
        with register.open("a", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if new:
                w.writerow(REGISTER_COLS)
            w.writerow([now_text(), kind, title, dates_text, count, str(folder)])
        return str(folder)

    def list_register(self):
        register = self.root / "Register.csv"
        if not register.exists():
            return []
        with register.open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))


class GoogleStorage:
    label = "Google Drive"

    def __init__(self, url, token):
        self.url, self.token = url, token

    def _call(self, action, timeout=120, **data):
        import requests
        try:
            resp = requests.post(self.url, json={"token": self.token, "action": action, **data},
                                 timeout=timeout)
        except requests.RequestException:
            raise StorageError("Could not reach the Google storage. Please check the internet "
                               "connection and try again.")
        try:
            body = resp.json()
        except ValueError:
            raise StorageError("The Google storage gave an unexpected answer. Check that the "
                               "Apps Script is deployed with access for 'Anyone'.")
        if not body.get("ok"):
            raise StorageError(f"Google storage problem: {body.get('error', 'unknown')}")
        return body.get("result")

    @staticmethod
    def _b64(data):
        return base64.b64encode(data).decode("ascii")

    def create_event(self, name, event_type, dates):
        event = {"code": new_code(), "name": name, "type": event_type,
                 "dates": [d.isoformat() for d in dates], "created": now_text(), "open": True}
        self._call("create_event", event=event)
        return event

    def list_events(self):
        return self._call("list_events") or []

    def get_event(self, code):
        return self._call("get_event", code=code)

    def set_event_open(self, code, is_open):
        self._call("set_event_open", code=code, open=bool(is_open))

    def add_submission(self, code, submission, files):
        payload = [{"name": n, "mime": mime_of(n), "b64": self._b64(d)} for n, d in files]
        self._call("add_submission", code=code, submission={**submission, "submitted": now_text()},
                   files=payload, timeout=180)

    def list_submissions(self, code):
        return self._call("list_submissions", code=code) or []

    def get_file(self, file_id):
        return base64.b64decode(self._call("get_file", id=file_id)["b64"])

    def save_record(self, kind, title, dates_text, count, files):
        folder = self._call("start_record", kind=kind, title=title, dates=dates_text,
                            count=str(count), saved=now_text(),
                            folder_name=clean_name(f"{datetime.now():%Y-%m-%d} {kind} - {title}"),
                            year=datetime.now().strftime("%Y"))
        for name, data in files:      # one file per call keeps each request small
            self._call("add_record_file", folder_id=folder["id"], name=clean_name(name, 120),
                       mime=mime_of(name), b64=self._b64(data), timeout=300)
        return folder["url"]

    def list_register(self):
        return self._call("list_register") or []


def running_online() -> bool:
    return str(ROOT).replace("\\", "/").startswith("/mount/src")


def get_storage(secrets=None):
    """GoogleStorage if set up in Secrets, else LocalStorage on a laptop, else None."""
    try:
        url = secrets.get("STORAGE_URL") if secrets is not None else None
        token = secrets.get("STORAGE_TOKEN") if secrets is not None else None
    except Exception:          # no secrets file at all
        url = token = None
    if url and token:
        return GoogleStorage(url, token)
    if not running_online():
        return LocalStorage()
    return None


def zip_members(zip_bytes):
    """[(name, bytes)] inside a ZIP, used to file the generated documents."""
    import zipfile
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        return [(n, z.read(n)) for n in z.namelist()]
