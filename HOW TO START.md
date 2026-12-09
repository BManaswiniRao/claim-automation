# How to use the Claims & Reports app

## Use it online (easiest)
Open **https://sbm-attendance-claims.streamlit.app** in any web browser. Nothing to install.
Type the **team password** when asked.

If the page says the app is asleep, click the button to wake it up and wait about a minute.
(Free apps go to sleep when nobody has used them for a while.)

## Start the app (on this laptop, without internet hosting)
1. Open the **claim-automation** folder on the Desktop.
2. Double-click **Start Claim App.bat**.
3. A black window opens. Wait until your web browser opens the app (the first time takes a few minutes).
4. Keep the black window open while you work. Close it when you are done.

If the browser does not open by itself, go to **http://localhost:8501**.
On this laptop, records are kept in the **records** folder inside claim-automation.

At the top of the page, choose **Attendance claim**, **Activity report** or **Records**.

## Make a claim
**Easiest way: let the students fill in their own details.**
1. Under **Collect details from students**, open **Create a new student link**. Type the event name,
   choose Fest or Other exemption, pick the first and last day, and press **Create link**.
2. Copy the link shown and share it on WhatsApp. Each student opens it, types their register number,
   name, class and percentages, ticks the periods they missed and uploads their certificate.
   Students only see their own form. If a student fills it twice, the latest entry counts.
3. When everyone has filled it, press **Stop accepting entries**, then **Load entries into this claim**.
   The students and their certificates come into the claim.

**Then, as before:**
1. **Claim type** and **Event details**: check and fill in every box.
2. **Students**: check the table. You can still type rows yourself or upload an Excel list.
3. **Fest attachments** (fest only): upload the email approval, event photos and the geotagged photo.
   Certificates from students are already included; you can add more.
4. Click **Generate**. If something is missing, a red box tells you what. Fix it and click again.
5. Click **Download** to get the ZIP.

The ZIP contains:
- **PRINT COPY.pdf**: everything in order (cover letter, claim sheet, attachments). Print this one file,
  get it signed, and submit it at the office.
- the claim Excel (one sheet per date)
- the cover letter as Word and as PDF (fest letters include the geotag photo)
- fest only: one Attachments PDF (certificates, then email approval, then event photos)

A copy is saved to the records automatically.

## Make an activity report
1. Choose **Activity report** at the top.
2. Fill in the general information, speakers (one row each; leave empty for "Nil") and participants.
3. Type rough notes about what happened, then press **Draft from notes (AI)**. It writes the Highlights,
   Key Takeaways and Summary. **Read them and correct anything wrong** before generating.
   (You can also type these three parts yourself, one point per line.)
4. Upload the photos (required) and the poster (optional).
5. Press **Generate report** and download the ZIP (report as Word and PDF).
   A copy is saved to the records automatically.

## Find old claims and reports (admin)
Choose **Records** at the top and type the admin password. Search by event name, year or type,
and click **Open folder** to see the files. Everything is also in the admin's Google Drive, in the folder
**SBM Claims & Reports**, with a Google Sheet **SBM Claims & Reports - Register** listing every item.

---

# One-time setup (by the app owner)

Do these in order. All the secret values go into the app's **Secrets** box:
share.streamlit.io → the **⋮** next to the app → **Settings** → **Secrets** → paste → **Save changes**.
Each line looks like `NAME = "value"`. Never put these values in GitHub or send them to anyone.

## A. Record keeping in Google Drive (about 10 minutes)
Use a **department Google account** (not a student's personal one), so the records stay with the
department after people graduate. Everything is saved in this account's Google Drive.
1. Sign in to that Google account and go to **script.google.com**. Click **New project**.
2. Delete the few lines already there. Open the file `tools/google_storage_script.gs` from the
   claim-automation folder in Notepad, copy everything, and paste it in. Press **Ctrl+S**.
3. At the top, make sure **setup** is chosen next to the **Run** button, then click **Run**.
   Google asks for permission: **Review permissions** → choose the account → **Advanced** →
   **Go to Untitled project (unsafe)** → **Allow**. (It says "unsafe" only because you wrote it yourself.)
4. At the bottom, the log shows a line `STORAGE_TOKEN = "…"`. Copy that whole line.
5. Click **Deploy** → **New deployment** → the gear icon → **Web app**.
   Set **Execute as: Me** and **Who has access: Anyone**. Click **Deploy** and copy the **Web app URL**.
6. In the app's Secrets, add:
   ```
   STORAGE_URL = "paste the Web app URL here"
   STORAGE_TOKEN = "paste the token here"
   ```

## B. Passwords
Add two lines to Secrets, with passwords you choose:
```
TEAM_PASSWORD = "a password for the documentation team"
ADMIN_PASSWORD = "a different password, only for the admin"
```

## C. Let students open their links
Only after A and B are saved: share.streamlit.io → **⋮** → **Settings** → **Sharing** →
choose **This app is public and searchable** → **Save changes**. Students can now open their links;
everything else still needs the team password.

## D. AI helper for reports (optional)
The AI helper uses Anthropic's Claude and costs a few cents per report.
1. Go to **console.anthropic.com**, sign in, add a little credit under **Billing**,
   then create a key under **API keys** and copy it.
2. In Secrets, add: `ANTHROPIC_API_KEY = "paste-your-key-here"`

## How the online app is set up
- Hosted free on **Streamlit Community Cloud** (sign in at share.streamlit.io with the BManaswiniRao GitHub account).
- The code lives at https://github.com/BManaswiniRao/claim-automation (public: code and blank templates only,
  no student data, no passwords).
- Any change saved to GitHub updates the online app automatically within a few minutes.
- Online, PDFs are made with LibreOffice, so they can look very slightly different from Word/Excel.
