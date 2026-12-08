# How to use the Claims & Reports app

## Use it online (easiest)
Open **https://sbm-attendance-claims.streamlit.app** in any web browser. Nothing to install.

If the page says the app is asleep, click the button to wake it up and wait about a minute.
(Free apps go to sleep when nobody has used them for a while.)

## Start the app (on this laptop, without internet hosting)
1. Open the **claim-automation** folder on the Desktop.
2. Double-click **Start Claim App.bat**.
3. A black window opens. Wait until your web browser opens the app (the first time takes a few minutes).
4. Keep the black window open while you work. Close it when you are done.

If the browser does not open by itself, go to **http://localhost:8501**.

At the top of the page, choose **Attendance claim** or **Activity report**.

## Make a claim
1. **Claim type**: choose *Fest* or *Other exemption*.
2. **Event details**: fill in every box. The grey text in each box shows an example.
3. **Students**: type them into the table, or click **Upload** to use a list.
   - One row = one student on one date. Tick the periods they missed.
   - Not sure how the list should look? Click **Download sample list** and copy it.
4. **Fest attachments** (fest only): upload certificates, email approval, event photos and the geotagged photo.
5. Click **Generate**. If something is missing, a red box tells you what. Fix it and click again.
6. Click **Download** to get the ZIP. Open it and check the files before submitting.

The ZIP contains:
- the claim Excel (one sheet per date)
- the cover letter as Word and as PDF (fest letters include the geotag photo)
- fest only: one Attachments PDF (certificates, then email approval, then event photos)

## Make an activity report
1. Choose **Activity report** at the top.
2. Fill in the general information, speakers (one row each; leave empty for "Nil") and participants.
3. Type rough notes about what happened, then press **Draft from notes (AI)**. It writes the Highlights,
   Key Takeaways and Summary. **Read them and correct anything wrong** before generating.
   (You can also type these three parts yourself, one point per line.)
4. Upload the photos (required) and the poster (optional).
5. Press **Generate report** and download the ZIP (report as Word and PDF).

## Switch on the AI helper (one time, by the app owner)
The AI helper uses Anthropic's Claude and costs a few cents per report.
1. Go to **console.anthropic.com**, sign in, add a little credit under **Billing**,
   then create a key under **API keys** and copy it.
2. Go to share.streamlit.io → the **⋮** next to the app → **Settings** → **Secrets**.
3. Paste this line, with your key between the quotes, and press **Save**:
   `ANTHROPIC_API_KEY = "paste-your-key-here"`
4. Never put the key in GitHub or send it to anyone.

## How the online app is set up
- Hosted free on **Streamlit Community Cloud** (sign in at share.streamlit.io with the BManaswiniRao GitHub account).
- The code lives at https://github.com/BManaswiniRao/claim-automation (public: code and blank templates only, no student data).
- Any change saved to GitHub updates the online app automatically within a few minutes.
- **Who can open it:** only specific people (right now just the owner). To add a teammate:
  share.streamlit.io → the **⋮** next to the app → **Settings** → **Sharing** → type their email under
  "Invite viewers by email" → **Save changes**. They must sign in with that exact email.
- Online, the cover letter PDF is made with LibreOffice, so it can look very slightly different from Word.
