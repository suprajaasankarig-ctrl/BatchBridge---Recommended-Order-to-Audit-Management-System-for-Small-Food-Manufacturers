# BatchBridge design note

## Data model

```text
users ──< orders >── customers
                 └──< order_lines >── products ──< bom_lines >── materials
orders ──0..1 invoices ──< payments
suppliers ──< purchases ──< purchase_lines >── materials
products ──< productions ──< production_lines >── materials
products/materials ──< stock_movements (typed item + source reference)
users ──< audit_log
```

SQLite foreign keys protect master/transaction links. A stock balance is a sum over `stock_movements`, not an editable balance field. Purchase, production consumption, production yield, damage, opening stock, and invoice dispatch movements retain a source type and source ID.

## Stock and production

Quantities are integers in thousandths of each base unit. BOM usage per packet times planned packet quantity gives planned material quantity. The production transaction records planned and actual output, planned/actual material consumption, and damaged material; it rejects missing BOM consumption or insufficient material stock. It posts negative raw-material movements and positive finished-goods output in one SQLite transaction. Yield variance is `(actual − planned) / planned`; consumption variance uses the same formula against planned material use. The UI exposes the captured inputs; explicit threshold policy/reporting remains to be completed.

Order approval compares requested packets with ledger-derived finished stock. An insufficient order is marked `shortage` and does not create an invoice or dispatch movement. A fully covered order creates a financial-year invoice and posts stock deductions atomically. Same-state tax is split between CGST and SGST; interstate tax is IGST. Money uses integer paise, and tax is rounded to the nearest paise.

## Costing and valuation

On purchase receipt, the material's moving weighted average is updated from prior ledger quantity/value and the receipt quantity/cost. Production issue movements take a snapshot of that moving-average cost. Material usage and damaged packaging are valued at that rate; user-entered labour and overhead are added to the run cost and divided by good packets, rounded to the nearest paisa. In the supplied demo, material issue cost is ₹25,963.00 and labour/overhead are ₹0 because the prompt excerpt has no such inputs, producing ₹138.10 per good packet.
