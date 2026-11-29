@echo off
rem Ghost Readers, step 2 of the scale-up (Nov 28, 2026). Double-click to run.
rem 1. Builds data\city_pages_v2.csv with four page types: city, landmark,
rem    neighborhood, transit. data\city_pages.csv (first list) is not changed;
rem    the filter keeps the pages of both lists.
rem 2. Downloads the dump files for Jan 1 - May 31, 2025 (about 170 GB, kept in raw\)
rem    and keeps only the lines of listed pages in filtered\ (pipeline\prefilter_dumps.py).
rem    Order: Mar 14-27 (already on disk), then Mar 28 - May 31, then Mar 13 back to Jan 1.
rem 3. Packs filtered\ into _transfer\filtered_partNN.tar for the cloud workspace.
rem Takes about 6 hours, mostly downloading. Keep the laptop plugged in and awake.
rem If it stops, double-click again: finished files are skipped.
setlocal
cd /d "%~dp0"
title Ghost Readers - more days
if not exist logs mkdir logs
set "PY="
if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY for /f "delims=" %%p in ('where python 2^>nul ^| findstr /v /i WindowsApps') do if not defined PY set "PY=%%p"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY (
  echo Python was not found.
  pause
  exit /b 1
)
echo Using Python: %PY%

if exist logs\city_pages_v2.done goto prefilter
echo.
echo [1/2] Querying Wikidata for city, landmark, neighborhood and transit pages...
"%PY%" -u -m pipeline.city_pages --wikis en,pt,es,fr,de --types city,landmark,neighborhood,transit --out data\city_pages_v2.csv > logs\city_pages_v2.log 2>&1
type logs\city_pages_v2.log
findstr /c:"saved" logs\city_pages_v2.log >nul && echo done> logs\city_pages_v2.done

:prefilter
echo.
echo [2/2] Downloading and filtering Jan 1 - May 31, 2025. Progress is also in logs\prefilter.log
"%PY%" -u -m pipeline.prefilter_dumps --pages data\city_pages.csv,data\city_pages_v2.csv --dates 2025-03-14:2025-03-27,2025-03-28:2025-05-31,2025-03-13:2025-01-01
echo.
echo Finished. Tell Claude "done"; the files to send are in _transfer\
pause
