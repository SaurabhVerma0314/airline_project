#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
[ -f data/raw/flights.csv ] || python3 python/00_generate_sample_data.py   # skipped if you placed the real Kaggle files in data/raw/
python3 python/01_clean_flights.py
python3 python/02_verify_and_reconcile.py
python3 python/03_charts_and_insights.py
echo "Done. See reports/ and docs/."
