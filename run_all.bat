@echo off
cd /d %~dp0
if not exist data\raw\flights.csv python python\00_generate_sample_data.py
python python\01_clean_flights.py || exit /b 1
python python\02_verify_and_reconcile.py || exit /b 1
python python\03_charts_and_insights.py || exit /b 1
echo Done. See reports\ and docs\.
