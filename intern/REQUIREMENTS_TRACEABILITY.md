# Requirements traceability

## Source and limits

This version is mapped to the user-pasted benchmark result table and sections 6–10 of the internship brief. PDF page numbers are not in the excerpt. Sections 1–5 (business context, complete benchmark input/master data, and any rules before the scope tiers) were not supplied, so all source page numbers and assumptions still require checking against the original PDF. No original BatchBridge code was present when implementation began.

Status refers to the delivered code in this workspace. “Implemented” means supported by code and the cited tests; “Partial” identifies a known gap. All API paths below are handled by `app/server.py`, with business transactions in `app/services.py` and relational storage in `app/database.py` unless a row says otherwise.

| ID | Requirement | Source | Frontend | Backend, tables, endpoint | Test/evidence | Status |
|---|---|---|---|---|---|---|
| AUTH-001 | Login with at least salesman, admin, production roles; seed all five demo roles. | §6 Must-have; exact pages unavailable | `web/index.html`, `web/app.js` | `app/services.py`; `users`; `POST /api/login`, `GET /api/me` | `tests/test_http.py` verifies all five logins and production-role 403 for purchase | Implemented for local demo; tokens live in memory |
| MASTER-001 | Product, customer, raw-material, BOM masters. | §6 Must-have | Admin-only Masters tab in `web/app.js` | `products`, `customers`, `materials`, `bom_lines`; GET/POST `/api/products`, `/api/customers`, `/api/materials`, `/api/bom` | Seed masters; HTTP CRUD test not added | Partial: create flows; no edit/archive/search |
| SALES-001 | Mobile-friendly salesman order entry. | §6 Must-have; §9 | Responsive order form `web/index.html`, `web/app.js` | `orders`, `order_lines`; `POST /api/orders` | Seeded order transaction and mobile-responsive CSS inspected | Implemented; no timed usability study |
| SALES-002 | Admin order verification/approval and stock check. | §6 Must-have | Orders tab | `orders`, `invoices`, `stock_movements`; `POST /api/orders/{id}/approve` | Shortage test confirms no invoice on insufficient stock | Implemented for approve/shortage; reject/edit flow absent |
| GST-001 | GST invoice as PDF; CGST/SGST or IGST by customer state. | §6 Must-have; benchmark table | Invoices tab | `invoices`, `invoice_sequences`, customers; approval and `GET /api/invoices/{id}.pdf` | Tax figures asserted; HTTP test checks `%PDF-` | Implemented under documented demo assumptions |
| PROD-001 | Production run automatically reduces raw stock and increases finished stock. | §6 Must-have | Production tab | `productions`, `production_lines`, `stock_movements`; `POST /api/production` | Stock balances and references tested | Implemented transactionally |
| PROD-002 | Planned versus actual consumption and yield visible with variance. | §6 Must-have | Production variance table | Production tables; `GET /api/reports/variances` | −6% yield and +5% oil values verified in tests/live endpoint | Implemented |
| INV-001 | Stock summary and source-referenced stock ledger. | §6 Must-have | Dashboard and Reports | `stock_movements`; `GET /api/summary`, `GET /api/reports/ledger` | Seeded balances reconcile to expected outputs | Implemented; polymorphic source IDs are not SQL foreign keys |
| REP-001 | Sales register and stock report exported to CSV and Excel. | §6 Must-have | Reports download buttons | `app/exports.py`; invoice and ledger queries; `/api/reports/{sales,stock}.{csv,xlsx}` | HTTP test validates XLSX archive contents; endpoints smoke-tested | Implemented; no date filters |
| PUR-001 | Purchases and supplier records. | §6 Should-have | Purchases tab | `suppliers`, `purchases`, `purchase_lines`, ledger; `POST /api/purchases` | Seed purchase produces flour movement | Implemented; supplier master is seed-only |
| PAY-001 | Payments, outstanding balance, receivables ageing. | §6 Should-have | Invoices tab and Reports | `payments`, `invoices`; `POST /api/invoices/{id}/payments`, `/api/reports/ageing` | ₹3,875 outstanding asserted | Implemented; no ageing buckets/allocation across invoices |
| COST-001 | Cost per packet with overheads. | §6 Should-have; benchmark output | Production form and Reports | Weighted-average material cost snapshot in `production_lines`; labour/overhead columns; `/api/reports/costing` | Test asserts material cost ₹25,963.00 and ₹138.10/packet at zero added overhead | Implemented with explicit user-entered labour/overhead; seed inputs for them absent |
| GST-002 | GST summary report. | §6 Should-have | Reports tab | `invoices`; `GET /api/reports/gst` | Endpoint smoke-tested; invoice totals tested | Implemented by financial year |
| PROD-003 | Variance alert beyond tolerance. | §6 Should-have | Production variance flags | `production_lines`; `GET /api/reports/variances` | Seeded benchmark figures flagged | Implemented with assumed 2% tolerance |
| DASH-001 | Owner dashboard. | §6 Should-have | Dashboard tab | Orders, invoices, payments, ledger; `GET /api/summary` | Live endpoint smoke-tested | Implemented as aggregate view |
| STRETCH-001 | Pick any optional stretch features. | §6 Stretch goals | — | None selected | Not applicable | Not implemented; stretch features were optional |
| DB-001 | Real relational database; balances derived from/reconciled to ledger. | §7 | — | SQLite schema in `app/database.py`; inventory service | Benchmark stock assertions; foreign-key pragma enabled | Implemented; item/source polymorphic ledger keys cannot use direct foreign keys |
| FIN-001 | Decimal or integer-paisa money arithmetic. | §7 | UI displays formatted integer paise | `app/services.py`; monetary columns use integer paise | Tax/payment and `money_to_paise` tests | Implemented for money/tax |
| AUDIT-001 | Every stock movement has source reference. | §7 | — | `stock_movements.source_type/source_id`; `app/services.py` | Benchmark movement sources inspected; ledger test | Implemented; source references are application-enforced |
| AUDIT-002 | Log invoice/production edits; cancel posted invoice with credit note, not deletion. | §7 | — | `audit_log`; create actions logged | Code/schema review | Partial: create events logged; no edit or credit-note workflow |
| SEED-001 | Repeatable seed for benchmark masters/scenario. | §7 and benchmark table | — | `app/seed.py`; `python -m app.seed --reset` | Benchmark suite passes on fresh test database | Partial: seeded from excerpted outputs; full §5 input data unavailable |
| DEPLOY-001 | Hosted demo or single local command. | §7–8 | Browser app | `python -m app.server`; SQLite | Launched locally and API/PDF/XLSX endpoints smoke-tested | Local run implemented; hosted demo absent; clean-machine validation pending |
| DOC-001 | README setup/stack/tiers/assumptions/gaps/benchmark explanations. | §7–8 | — | `README.md`, `DESIGN_NOTE.md` | Reviewed against supplied excerpt | Partial pending full PDF |
| DELIV-001 | Public repository with clear commit history. | §8 | — | Repository | Git executable is unavailable in this environment | Not delivered |
| DELIV-002 | Design note up to two pages covering schema, stock/BOM, costing/valuation. | §8 | — | `DESIGN_NOTE.md` | Markdown created; final page count depends on rendering | Partial: review against full statement pending |
| DELIV-003 | Demo video up to eight minutes showing mobile sales and admin. | §8 | — | Video link | Not created | Not delivered |
| DELIV-004 | Live link or run command and role test logins. | §8 | `README.md` | Local server and seeded accounts | Local API run; all role accounts seeded | Partial: local run/credentials provided, no hosted link |
| BENCH-001 | Flour closes at 120 kg (100 + 60 − 40). | Benchmark result table; page unverified | Dashboard/Reports | Seed + material ledger | `test_expected_stock_balances` passed | Reproduced; source inputs unverified |
| BENCH-002 | Oil closes at 19.5 L. | Benchmark result table; page unverified | Dashboard/Reports | Seed + material ledger | Same test passed | Reproduced; source inputs unverified |
| BENCH-003 | Pouches close at 306 (188 used + 6 damaged). | Benchmark result table; page unverified | Production/Reports | Production lines + ledger | Same test passed | Reproduced; source inputs unverified |
| BENCH-004 | Finished goods after run = 238 (50 + 188). | Benchmark result table; page unverified | Dashboard | Opening + production ledger entries | Reconstructs to 238 before dispatch | Reproduced; source inputs unverified |
| BENCH-005 | Finished goods after Retailer A dispatch = 88. | Benchmark result table; page unverified | Dashboard | Invoice movement | `test_expected_stock_balances` passed | Reproduced; source inputs unverified |
| BENCH-006 | Yield 188/200, −6%, flagged. | Benchmark result table; page unverified | Production | Variance endpoint | HTTP variance test passed | Reproduced; threshold assumed 2% |
| BENCH-007 | Oil consumption +5%, flagged. | Benchmark result table; page unverified | Production | Variance endpoint | Planned/actual values tested | Reproduced; threshold assumed 2% |
| BENCH-008 | Retailer A: ₹7,500 taxable + ₹187.50 CGST + ₹187.50 SGST = ₹7,875. | Benchmark result table; page unverified | Invoices/PDF | Invoice service | Tax assertion and PDF signature test passed | Reproduced; state/rate assumption needs PDF validation |
| BENCH-009 | Retailer A outstanding = ₹3,875. | Benchmark result table; page unverified | Invoices/Reports | Payments/invoice | Benchmark test passed | Reproduced; payment assumption needs PDF validation |
| BENCH-010 | Distributor B shortage 32 packets; IGST if invoiced. | Benchmark result table; page unverified | Orders | Approval stock check | `test_distributor_shortage_is_32` passed | Shortage reproduced; no invoice because stock is insufficient |
| BENCH-011 | Give cost per packet and state valuation/overhead rule. | Benchmark result table; page unverified | Reports | Weighted-average material issue valuation; labour/overhead supplied per production run | Cost test passed | ₹138.10 per good packet under seeded costs and zero labour/overhead; all assumptions documented |
| RULE-001 | Dummy data only; document assumptions for unclear rules. | §10 | — | Seed data and README | Seed records are synthetic; assumptions listed | Implemented for supplied sample data; validate against PDF |

## Assumptions requiring source verification

- Demo company state is Tamil Nadu (GST code 33); same-state split GST, otherwise IGST.
- Demo product GST rate is 5%; production variance flag threshold is 2%.
- Seed opening oil stock is 30 L so 10.5 L actual usage leaves the excerpted 19.5 L. Pouch opening is 500 and finished opening is 50.
- Demo material unit costs are ₹600/kg flour, ₹150/L oil, and ₹2/pouch. Opening and purchase costs are equal in the seeded example. Labour/overhead defaults to zero because no amount was supplied.
- Quantities are stored as integer thousandths of the base unit; money is stored as integer paise.
- The brief's sections 1–5 and PDF page numbers remain outstanding.
