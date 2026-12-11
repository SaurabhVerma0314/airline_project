# Test Cases — mapped to the project brief

| Brief requirement | Test | Where | Status in this build |
|---|---|---|---|
| Cancelled flights with no times | TC03, TC04, TC05 | `python/02_verify_and_reconcile.py` | ✅ passed |
| Negative delays | TC06 (kept, bounded ≥ −120) | same | ✅ passed |
| Overnight flights | TC07 (no ±1440 error on 15,139 flights) | same | ✅ passed |
| Verify average delay for 3 airlines | TC12 (WN, DL, MQ: raw-Python = pandas = SQL) | same + `sql/09_reconciliation.sql` R4 | ✅ passed (Oracle run = your step) |
| Avg delay & cancellation by airline, airport, month | TC13, TC14, TC15 | same | ✅ passed |
| Top-5 worst routes | TC16 | same + `sql/07` Q4 | ✅ passed |
| Row conservation | TC01 | same | ✅ passed |

Full results with numbers: `reports/reconciliation_report.md`. Tests were executed with SQLite as a stand-in for Oracle; the Oracle
scripts in `sql/` were not executed in this environment — run `sql/09_reconciliation.sql` on your instance and tick the Oracle column.

## Manual verification procedure (for the viva / demo)
1. Open `data/raw/flights.csv` in Excel, filter AIRLINE = `MQ`, CANCELLED = 0, DIVERTED = 0, remove duplicates, and take the mean of ARRIVAL_DELAY → should be close to the reconciliation figure (small difference = the quarantined rows).
2. Compare with the Power BI card for MQ and with Oracle `09_reconciliation.sql` R4.
