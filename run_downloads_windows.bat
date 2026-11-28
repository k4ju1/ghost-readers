@echo off
rem Ghost Readers: download everything the Spark pipeline needs, on Windows.
rem Double-click this file. It uses only the Python standard library.
rem Output goes to logs\download.log; dumps go to raw\ (about 13 GB).
setlocal
cd /d "%~dp0"
title Ghost Readers - downloading data
if not exist logs mkdir logs

rem Find Python: Anaconda first, then python on PATH (not the Store stub), then the py launcher.
set "PY="
if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY for /f "delims=" %%p in ('where python 2^>nul ^| findstr /v /i WindowsApps') do if not defined PY set "PY=%%p"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY (
  echo Python was not found. Install Anaconda or Python 3, then run this file again.
  pause
  exit /b 1
)
echo Using Python: %PY%
echo Started %DATE% %TIME% >> logs\download.log
echo.
echo [1/3] Daily API counts and dump file dates (a few minutes)...
"%PY%" -u fetch_week1.py >> logs\download.log 2>&1
echo [2/3] City and landmark pages from Wikidata (a few minutes)...
"%PY%" -u -m pipeline.city_pages --wikis en,pt,es,fr,de --types city,landmark >> logs\download.log 2>&1
echo [3/3] Pageview dumps for Mar 14-27, 2025 (about 13 GB; can take an hour or more)...
"%PY%" -u -m pipeline.fetch_dumps --dates 2025-03-14:2025-03-27 >> logs\download.log 2>&1
"%PY%" -u -m pipeline.fetch_dumps --dates 2025-03-14:2025-03-27 --check-only >> logs\download.log 2>&1
echo Finished %DATE% %TIME% >> logs\download.log
echo.
echo Done. Details are in logs\download.log. You can close this window.
pause
