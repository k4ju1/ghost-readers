@echo off
rem Ghost Readers: build data\city_pages.csv from Wikidata, on Windows.
rem Double-click this file. Takes a few minutes. Output: logs\city_pages.log
setlocal
cd /d "%~dp0"
title Ghost Readers - city page list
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
echo Querying Wikidata for city and landmark pages (en, pt, es, fr, de)...
"%PY%" -u -m pipeline.city_pages --wikis en,pt,es,fr,de --types city,landmark > logs\city_pages.log 2>&1
type logs\city_pages.log
echo.
echo Done. You can close this window.
pause
