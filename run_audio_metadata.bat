@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Python launcher "py" was not found.
  echo Install Python 3.10 or newer from https://www.python.org/ and enable the py launcher.
  pause
  exit /b 1
)
set /p "TARGET=Enter folder path to scan (drag-and-drop path is OK): "
set "TARGET=%TARGET:"=%"
if not defined TARGET (
  echo No folder specified.
  pause
  exit /b 1
)
rem A trailing backslash escapes the closing quote. Keep it only for a drive root such as C:\
if "%TARGET:~-1%"=="\" if not "%TARGET:~-2,1%"==":" set "TARGET=%TARGET:~0,-1%"
py -3 "%~dp0extract_audio_metadata.py" "%TARGET%" --output "%~dp0audio_metadata_output"
if errorlevel 2 (
  echo Could not scan that folder. Check the path and try again.
) else if errorlevel 1 (
  echo Some files failed. Check the status/error columns in the CSV.
)
pause
