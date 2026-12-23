# Recorded verification evidence

- [528-record case register](Validation_Case_Register.json): actual recovered case labels, expected and observed values, and verdicts. 518 records have explicit true pass flags; 10 are evidence-only records without explicit verdict. Repeated suites are not independent experiments. Runtime identities are shortened and unnecessary calendar timestamp values omitted. Original numerical process values and pass flags are unchanged.
- [68-image inventory](Screenshot_Inventory.json): archived image names, dimensions, hashes and revision context. Some original images are duplicate views or retained private evidence. 25 curated genuine exhibits are published.
- The retained native build reported zero errors and zero warnings. Final production acceptance 32/32, ecosystem 16/16, actual hardened startup/browser 7/7. Native terminal results differ from evidence eligibility: the candidate experiment was not promoted, with two held outcomes and a successful patched-reader retest.
- Reviewed stage rerun: 117/117 Python and 19/19 Node tests passed. These are regression reruns, not fresh physical tests.
- See the technical report for every scoped suite and limitations.

- [Original earlier native CODESYS six-channel trace CSV](Native_Trace/Native_Trace_Recording.csv) and [measured recipe terminal results](Native_Trace/Measured_Recipe_Results.csv). Retained original archived data; simulation measurements only.
