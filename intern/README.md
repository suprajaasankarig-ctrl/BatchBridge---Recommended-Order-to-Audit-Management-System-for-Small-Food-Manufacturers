# BatchBridge

BatchBridge is a local-first order, production, invoicing, and inventory ledger app for a small packaged-food business. It uses Python's standard-library HTTP server and SQLite, so a clean Python 3.11+ install can run it without downloading dependencies.

## Run locally

```powershell
python -m app.seed --reset
python -m app.server
```

Then open <http://127.0.0.1:8000>. The seed creates a complete benchmark demonstration, including the retailer invoice/payment and Distributor B shortage.

Demo login (all passwords are `batchbridge`):

| Role | Username |
|---|---|
| Admin | `admin` |
| Salesman | `sales` |
| Production | `production` |
| Accounts | `accounts` |
| Owner | `owner` |

The demo database is `data/batchbridge.sqlite3`. To use another path, set `BATCHBRIDGE_DB` before starting the server. **Demo credentials are for local evaluation only; change them before exposing a deployment.**

## Stack and design

Python's standard library keeps local setup to one command sequence and makes the business logic easy to inspect in a live interview. SQLite provides relational constraints and atomic transactions for a single-site demo, while the append-only stock movement table makes balances auditable and reproducible.

The backend is in `app/`; responsive browser screens are in `web/`. All money is stored as integer paise. Material quantities use thousandths of the named unit (for example 40 kg is 40,000 milli-kg); finished packet quantities use thousandths of a packet. Invoice numbering is per Indian financial year. Same-state customers receive CGST/SGST; other-state customers receive IGST. The company state is assumed to be Tamil Nadu (GST state code 33), and the product's GST rate is assumed to be 5%, pending the missing original problem statement.

## Implemented against the supplied scope

- Five seeded roles with role-checked routes.
- Product/customer/material/BOM and supplier seed masters.
- Mobile-friendly order entry, admin stock approval, invoice posting, and PDF download.
- Purchases and production runs post stock movements transactionally; BOM planned usage, actual usage, damaged quantities, yield and consumption inputs are retained.
- Invoice/payment records, outstanding balance, stock summary, stock ledger, and CSV sales/stock exports.
- Audit entries for purchases, production, orders, invoices, and payments.

## Benchmark demo results

The supplied excerpt states the following target figures. The seed reproduces them exactly:

| Check | Seeded result |
|---|---:|
| Flour | 120 kg (100 + 60 − 40) |
| Oil | 19.5 L |
| Pouches | 306 (500 − 188 − 6 damaged) |
| Finished stock after production | 238 packets |
| Finished stock after Retailer A | 88 packets |
| Yield | 188/200 = −6%, flagged by recorded variance |
| Oil consumption | 10.5/10.0 L = +5% |
| Retailer A tax invoice | ₹7,500 + ₹187.50 CGST + ₹187.50 SGST = ₹7,875 |
| Retailer A due | ₹3,875 after ₹4,000 payment |
| Distributor B | 120 requested, 88 available, 32 short; no invoice is posted |

Cost per good packet in this seeded run is **₹138.10**: weighted-average issue cost is ₹25,963.00 (flour ₹24,000.00 + oil ₹1,575.00 + pouches including damaged pouches ₹388.00), divided across 188 good packets and rounded to the nearest paisa. Labour and overhead inputs are both zero because the excerpt supplies no values; the production form records and allocates any labour/overhead entered across good packets.

## Tests

Run `python -m unittest discover -s tests -v`. The tests cover the supplied stock, production variance, tax, receivable, shortage, and paise arithmetic figures.

## Known gaps and assumptions

The original seven-page brief and its sections 1–5 were not included in the available workspace. Tax state, GST rate, BOM baseline, opening stocks, purchase amounts, and benchmark customer/product fields are documented assumptions based on the supplied result table. Confirm them against the PDF before submission.

This is an evaluation/demo baseline, not a hardened public deployment: tokens are in-memory and expire on server restart; password-change/reset, rate limiting, HTTPS, backup/restore, multi-site support, invoice cancellation by credit note, master record editing/archive, full CRUD supplier screens, and complete audit coverage for edits are not yet implemented. GST and ageing reports are provided; ageing is reported as elapsed days rather than grouped buckets. There is no public repository or demo video in this workspace. See `PROJECT_COMPLETION_REPORT.md` and `REQUIREMENTS_TRACEABILITY.md`; this project is not claimed 100% complete.
