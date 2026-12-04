# How to use the Attendance Claim Generator

## Start the app (on this laptop)
1. Open the **claim-automation** folder on the Desktop.
2. Double-click **Start Claim App.bat**.
3. A black window opens. Wait until your web browser opens the app (the first time takes a few minutes).
4. Keep the black window open while you work. Close it when you are done.

If the browser does not open by itself, go to **http://localhost:8501**.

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

## Putting it online (later)
The app is ready for **Streamlit Community Cloud** (free). That needs a GitHub account.
Ask for help with this step. It has not been tried online yet.
