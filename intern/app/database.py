"""SQLite schema and connection helpers."""
from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(__import__("os").environ.get("BATCHBRIDGE_DB", ROOT / "data" / "batchbridge.sqlite3"))

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','salesman','production','accounts','owner')));
CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, state_code TEXT NOT NULL, gstin TEXT, credit_limit_paise INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, name TEXT NOT NULL, pack_g INTEGER NOT NULL, selling_price_paise INTEGER NOT NULL, gst_rate_bp INTEGER NOT NULL DEFAULT 500, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS materials(id INTEGER PRIMARY KEY, sku TEXT UNIQUE NOT NULL, name TEXT NOT NULL, unit TEXT NOT NULL, reorder_level_milli INTEGER NOT NULL DEFAULT 0, average_cost_paise_per_unit INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS bom_lines(id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id), material_id INTEGER NOT NULL REFERENCES materials(id), qty_milli_per_packet INTEGER NOT NULL CHECK(qty_milli_per_packet>0), UNIQUE(product_id,material_id));
CREATE TABLE IF NOT EXISTS purchases(id INTEGER PRIMARY KEY, supplier_id INTEGER NOT NULL REFERENCES suppliers(id), reference TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, user_id INTEGER REFERENCES users(id));
CREATE TABLE IF NOT EXISTS purchase_lines(id INTEGER PRIMARY KEY, purchase_id INTEGER NOT NULL REFERENCES purchases(id), material_id INTEGER NOT NULL REFERENCES materials(id), qty_milli INTEGER NOT NULL, unit_cost_paise INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS productions(id INTEGER PRIMARY KEY, reference TEXT UNIQUE NOT NULL, product_id INTEGER NOT NULL REFERENCES products(id), planned_qty INTEGER NOT NULL, actual_qty INTEGER NOT NULL, user_id INTEGER REFERENCES users(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, note TEXT, labour_cost_paise INTEGER NOT NULL DEFAULT 0, overhead_cost_paise INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS production_lines(id INTEGER PRIMARY KEY, production_id INTEGER NOT NULL REFERENCES productions(id), material_id INTEGER NOT NULL REFERENCES materials(id), planned_milli INTEGER NOT NULL, actual_milli INTEGER NOT NULL, damaged_milli INTEGER NOT NULL DEFAULT 0, unit_cost_paise INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, reference TEXT UNIQUE NOT NULL, customer_id INTEGER NOT NULL REFERENCES customers(id), status TEXT NOT NULL CHECK(status IN ('pending','approved','shortage','invoiced','dispatched')), user_id INTEGER REFERENCES users(id), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, note TEXT);
CREATE TABLE IF NOT EXISTS order_lines(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), qty INTEGER NOT NULL CHECK(qty>0));
CREATE TABLE IF NOT EXISTS invoices(id INTEGER PRIMARY KEY, order_id INTEGER UNIQUE NOT NULL REFERENCES orders(id), invoice_number TEXT UNIQUE NOT NULL, financial_year TEXT NOT NULL, taxable_paise INTEGER NOT NULL, cgst_paise INTEGER NOT NULL, sgst_paise INTEGER NOT NULL, igst_paise INTEGER NOT NULL, total_paise INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'posted', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL REFERENCES invoices(id), amount_paise INTEGER NOT NULL CHECK(amount_paise>0), reference TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, user_id INTEGER REFERENCES users(id));
CREATE TABLE IF NOT EXISTS stock_movements(id INTEGER PRIMARY KEY, item_type TEXT NOT NULL CHECK(item_type IN ('material','product')), item_id INTEGER NOT NULL, qty_milli INTEGER NOT NULL, source_type TEXT NOT NULL, source_id INTEGER NOT NULL, unit_cost_paise INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, user_id INTEGER REFERENCES users(id), UNIQUE(source_type,source_id,item_type,item_id,qty_milli));
CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id INTEGER NOT NULL, details TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS invoice_sequences(financial_year TEXT PRIMARY KEY, next_number INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS idx_stock_item ON stock_movements(item_type,item_id);
CREATE INDEX IF NOT EXISTS idx_stock_source ON stock_movements(source_type,source_id);
"""

def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    return db

def initialize() -> None:
    with connect() as db:
        db.executescript(SCHEMA)
        # Additive migrations keep existing local databases usable.
        for table, name, declaration in (("productions","labour_cost_paise","INTEGER NOT NULL DEFAULT 0"),("productions","overhead_cost_paise","INTEGER NOT NULL DEFAULT 0"),("production_lines","unit_cost_paise","INTEGER NOT NULL DEFAULT 0")):
            columns={row[1] for row in db.execute(f"PRAGMA table_info({table})")}
            if name not in columns: db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {declaration}")
