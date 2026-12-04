# Project file manifest

The generated database and Python bytecode are runtime artifacts and are excluded by `.gitignore`. Current source tree:

```text
intern/
├── .gitignore
├── DESIGN_NOTE.md
├── NEXT_SESSION_TASKS.md
├── PROJECT_COMPLETION_REPORT.md
├── PROJECT_FILE_MANIFEST.md
├── README.md
├── REQUIREMENTS_TRACEABILITY.md
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── exports.py
│   ├── seed.py
│   ├── server.py
│   └── services.py
├── tests/
│   ├── test_benchmark.py
│   └── test_http.py
└── web/
    ├── app.js
    └── index.html
```

| Path | Purpose / module | Dependencies | Status | Verification |
|---|---|---|---|---|
| `.gitignore` | Exclude databases, bytecode, local environments | Git | Created | Checked against generated artifacts |
| `app/__init__.py` | Python package marker | Python | Complete | Imports succeed |
| `app/database.py` | SQLite schema, additive migrations, connections | Python sqlite3 | Complete for current schema | Tests initialize DB |
| `app/services.py` | Authentication hashing, stock ledger, purchases, production, orders, GST, payments | database.py | Core flows implemented | Benchmark tests passed |
| `app/server.py` | JSON API, role checks, static hosting, PDF generation, reports | services.py, exports.py | Core routes implemented | HTTP integration tests passed; API smoke check |
| `app/exports.py` | Create XLSX workbooks using standard library | Python zipfile/XML | Complete for basic tabular exports | HTTP test opens workbook archive |
| `app/seed.py` | Demo users, masters, opening balances, benchmark transaction sequence | services.py | Complete for supplied excerpt | Benchmark tests passed |
| `web/index.html` | Responsive shell and login | None | Complete | Served by local HTTP server |
| `web/app.js` | Role-aware dashboard and workflow screens | `/api/*` routes | Core workflows connected | HTTP integration tests; code review |
| `tests/test_benchmark.py` | Seeded figures, ledger balances, tax, payment, shortage, costing | unittest | Complete for excerpted results | 6 tests pass |
| `tests/test_http.py` | All role logins, role denial, API responses, PDF/XLSX | unittest | Complete for covered routes | 4 tests pass |
| `requirements.txt` | Declares standard-library-only runtime | Python 3.11+ | Complete | No third-party imports required |
| `README.md` | Setup, credentials, stack, benchmark assumptions, gaps | Markdown | Complete for supplied excerpt | Reviewed |
| `DESIGN_NOTE.md` | Schema and stock/BOM/cost method | Markdown | Initial design note | Content created; PDF page limit not rendered |
| `REQUIREMENTS_TRACEABILITY.md` | Requirement mapping and verification evidence | Markdown | Mapped against provided excerpt | Reviewed; source PDF pages unavailable |
| `PROJECT_COMPLETION_REPORT.md` | Implementation state, tests, known gaps | Markdown | Current report | Updated after test run |
| `NEXT_SESSION_TASKS.md` | Outstanding source-validation and delivery work | Markdown | Current continuation plan | Updated |

## Runtime artifacts

`data/batchbridge.sqlite3` is created by the seed command. `tests/test.sqlite3` is a local integration-test database. Both are excluded from the source manifest by `.gitignore` and can be regenerated.
