# Attendance Claim Generator: project rules

## Who uses this
The college documentation team files attendance claims for students who missed classes
because of a fest or another approved exemption. The team members are **not programmers**.
Explain everything in simple words and give exact steps.

## Pages (`app.py` is only the router)
- `?event=CODE` → `student_page.py`: students fill their own entry (reg no, name, class, periods per date,
  both %, certificate for fests). They never see the team pages.
- Team pages need `TEAM_PASSWORD` (Secrets; no password set = open, fine on the laptop):
  `claim_page.py` (Attendance claim), `report_page.py` (Activity report),
  `records_page.py` (Records, also needs `ADMIN_PASSWORD`; on the laptop it is always shown).
- Shared bits in `page_common.py`.

## Record keeping (`claim_tools/storage.py`)
- Online: `GoogleStorage` talks to `tools/google_storage_script.gs`, an Apps Script web app in the department
  Google account (Secrets `STORAGE_URL`, `STORAGE_TOKEN`). It keeps events, student entries and certificates,
  and every generated claim/report under Drive "SBM Claims & Reports/Records/<year>/", with a Register sheet.
- Laptop without those secrets: `LocalStorage` in `records/` (git-ignored; real student data).
- Streamlit Cloud's own disk is wiped on restart, so nothing may be kept there.
- Saving to records must never block the download (`save_to_records` only warns).

## What the claim page does
1. Choose claim type: **Fest** or **Other exemption**.
2. Enter event details.
3. Add students by typing, or by uploading an Excel/CSV list (`sample_student_list.xlsx` shows the columns).
4. Fest only: upload certificates, email approval, event photos and the geotag photo.
5. **Generate** gives one ZIP with:
   - the filled claim Excel
   - the filled cover letter (Word + PDF)
   - Fest only: one attachments PDF in this order: certificates, email approval, event photos
   - PRINT COPY.pdf: letter + claim sheet + attachments. The sheet PDF is made from a temporary copy set to
     landscape, one page wide (`printable_copy`); the Excel in the ZIP is unchanged.
6. A fest claim with any attachment missing shows an error and nothing is generated.

## Activity Report page (`report_page.py`, chosen at the top of the app)
- Fills `templates/activity_report_template.docx`, made from the team's "Vistas Val Report.docx" by
  `tools/make_report_template.py` (sample is git-ignored: real names and photos).
- Speaker table repeats once per speaker; no speakers = "Nil". Highlights and Key Takeaways are one
  paragraph per point (takeaways keep the sample's list style). Photos: 2 per row, all the same size
  (centre-cropped 4:3), in a borderless table. Poster after them (optional).
- Output: ZIP with Word + PDF.
- "Draft from notes (AI)" (`claim_tools/ai_draft.py`) writes Highlights, Key Takeaways and Summary from notes
  using Claude (`claude-opus-5-5`). Key: `ANTHROPIC_API_KEY` in Streamlit Secrets (owner adds it; never commit it).
  Without a key the button is disabled and the team types the text.

## Hard rules
- **Never change the layout, fonts or design** of the official templates in `templates/`. Only fill in data.
  - `templates/claim_sheet_template.xlsx`: copied unchanged from the team's "excel claim sampls.xlsx".
  - `templates/fest_letter_template.docx` and `templates/other_letter_template.docx` are made from the team's
    Word samples by `tools/make_letter_templates.py`. That script only swaps the changing words for
    `{{PLACEHOLDERS}}`, keeping each run's formatting.
- Keep the app **very simple** for non-technical students.
- Use git and **commit after each working step**.
- Never commit the original sample files or test outputs. They hold real student data (see `.gitignore`).

## Decisions made with the team (Dec 2026)
- Excel: one sheet per date, named like `29.10.26`. **Every sheet keeps all 6 period columns**
  (Period9_45AM … Period15_45PM). A missed period is written as its name in the box, as in the samples.
- Dates in Excel are written as text `dd/mm/yyyy`. Real Excel dates got flipped to the wrong day/month in the old samples.
- Excel title: `Claim Sheet for <date> - <claim title typed by the team>`.
- Attendance % columns: the team types both numbers (in the app or in the uploaded list).
- Geotag photo goes **only inside the fest cover letter** (under the signature, as in the sample), not in the attachments PDF.
- Letter dates for the event/claims are taken from the dates in the student list.
- The app is hosted **online** at https://sbm-attendance-claims.streamlit.app (Streamlit Community Cloud,
  Python 3.12, deployed from the `main` branch of github.com/BManaswiniRao/claim-automation, which is **public**).
  Pushing to `main` redeploys it. The Word-to-PDF step uses LibreOffice there (`packages.txt`).
  On a Windows laptop with Microsoft Word it uses Word instead.
- Because the GitHub project is public: never commit student data, real photos or personal emails.
  Commits use the GitHub noreply email; template file properties have author fields cleared.

## How to check work
- `py -3.12 tests/make_test_outputs.py` creates test files in `test_outputs/` using made-up students.
- `py -3.12 -m streamlit run app.py` starts the app locally.
