@echo off
title Attendance Claim Generator
cd /d "%~dp0"
echo Getting the Claim App ready... (the first time can take a few minutes)
py -3.12 -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo.
  echo Could not install what the app needs. Check your internet connection and try again.
  pause
  exit /b 1
)
echo.
echo The app will open in your web browser.
echo KEEP THIS WINDOW OPEN while you use the app. Close it when you are done.
echo.
py -3.12 -m streamlit run app.py
pause
