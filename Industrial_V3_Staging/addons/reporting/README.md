# Batch reporting
Portable stdlib-only, paginated electronic batch record PDF from a full, integrity-verified Ledger.overview JSON export; no web or package dependency, no signature or regulated release claim. Includes disposition, observed terminal tags, metrics, events, fictitious shipments and serials, full-report digest. The sample PDF is explicitly SYNTHETIC_FIXTURE using unit-test data, never actual PLC results.
Run from staging root after collecting a real observed batch:
python cli.py --mode PLC_BRIDGE --db demo-live.sqlite report ACTUAL-RUN-ID 1 --output batch-1
python -m addons.reporting.batch_pdf batch-1.json batch-1.pdf
The database remains local. Verify exact captured source and actual run, and inspect rendered PDF before release. No diagnosis authority or real trade implied.
