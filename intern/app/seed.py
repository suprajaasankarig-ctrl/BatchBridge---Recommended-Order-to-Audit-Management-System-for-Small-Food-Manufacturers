"""Create demo logins, master data, and the supplied benchmark scenario."""
from __future__ import annotations
import argparse
from .database import DB_PATH, connect, initialize
from .services import hash_password, add_movement, create_purchase, create_production, create_order, approve_order, record_payment

def load_demo(reset=False, benchmark=True):
    if reset and DB_PATH.exists(): DB_PATH.unlink()
    initialize()
    with connect() as db:
        if db.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            if not reset: raise RuntimeError("Database already has data; pass --reset to recreate demo database")
        users=[("admin","admin"),("sales","salesman"),("production","production"),("accounts","accounts"),("owner","owner")]
        for username,role in users:
            db.execute("INSERT OR IGNORE INTO users(username,password_hash,role) VALUES(?,?,?)",(username,hash_password("batchbridge"),role))
        if db.execute("SELECT COUNT(*) FROM products").fetchone()[0]: return
        db.execute("INSERT INTO customers(name,state_code,gstin,credit_limit_paise) VALUES('Retailer A','33','33ABCDE1234F1Z5',1000000)")
        db.execute("INSERT INTO customers(name,state_code,gstin,credit_limit_paise) VALUES('Distributor B','27','27ABCDE1234F1Z1',5000000)")
        db.execute("INSERT INTO customers(name,state_code,gstin,credit_limit_paise) VALUES('Retailer C','33','33ABCDE5678F1Z2',1000000)")
        db.execute("INSERT INTO suppliers(name) VALUES('Demo Ingredients Co.')")
        db.execute("INSERT INTO products(sku,name,pack_g,selling_price_paise,gst_rate_bp) VALUES('SNACK-200','Millet Snack (200 g)',200,5000,500)")
        db.execute("INSERT INTO materials(sku,name,unit,reorder_level_milli,average_cost_paise_per_unit) VALUES('FLOUR','Flour','kg',20000,60000)")
        db.execute("INSERT INTO materials(sku,name,unit,reorder_level_milli,average_cost_paise_per_unit) VALUES('OIL','Oil','L',5000,15000)")
        db.execute("INSERT INTO materials(sku,name,unit,reorder_level_milli,average_cost_paise_per_unit) VALUES('POUCH','Pouches','each',50000,200)")
        db.execute("INSERT INTO bom_lines(product_id,material_id,qty_milli_per_packet) VALUES(1,1,200)")
        db.execute("INSERT INTO bom_lines(product_id,material_id,qty_milli_per_packet) VALUES(1,2,50)")
        db.execute("INSERT INTO bom_lines(product_id,material_id,qty_milli_per_packet) VALUES(1,3,1000)")
        add_movement(db,"material",1,100000,"opening",1,1,60000)
        add_movement(db,"material",2,30000,"opening",1,1,15000)
        add_movement(db,"material",3,500000,"opening",1,1,200)
        add_movement(db,"product",1,50000,"opening",1,1)
    if not benchmark:return
    create_purchase({"supplier_id":1,"reference":"PO-DEMO-001","lines":[{"material_id":1,"qty_milli":60000,"unit_cost_paise":60000}]},1)
    create_production({"product_id":1,"reference":"PR-DEMO-001","planned_qty":200,"actual_qty":188,"note":"Benchmark run: 6% yield loss; 5% excess oil use.","materials":[{"material_id":1,"actual_milli":40000},{"material_id":2,"actual_milli":10500},{"material_id":3,"actual_milli":188000,"damaged_milli":6000}]},3)
    create_order({"customer_id":1,"reference":"SO-DEMO-RETAILER-A","lines":[{"product_id":1,"qty":150}]},2)
    approved=approve_order(1,1)
    if approved["status"]!="invoiced":raise RuntimeError(f"Retailer A benchmark failed: {approved}")
    record_payment(1,{"amount_paise":400000,"reference":"PAY-DEMO-001"},4)
    create_order({"customer_id":2,"reference":"SO-DEMO-DISTRIBUTOR-B","lines":[{"product_id":1,"qty":120}]},2)
    result=approve_order(2,1)
    if result["status"]!="shortage":raise RuntimeError(f"Distributor B benchmark failed: {result}")

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--reset",action="store_true",help="Delete and recreate local demo DB"); parser.add_argument("--masters-only",action="store_true",help="Load master data without benchmark transactions")
    args=parser.parse_args();load_demo(args.reset,not args.masters_only);print(f"Demo database ready at {DB_PATH}")
if __name__=="__main__":main()
