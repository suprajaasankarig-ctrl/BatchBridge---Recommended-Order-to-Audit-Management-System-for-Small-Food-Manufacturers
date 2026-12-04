"""Business rules: inventory ledger, production, GST, invoices and receivables."""
from __future__ import annotations
import hashlib, hmac, json, secrets
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from .database import connect

COMPANY_STATE = "33"  # Tamil Nadu; assumption pending full brief.

class RuleError(ValueError): pass

def money_to_paise(value) -> int:
    return int((Decimal(str(value)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def money(paise: int) -> str:
    return f"{Decimal(paise) / 100:.2f}"

def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 180_000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password: str, encoded: str) -> bool:
    salt_hex, digest_hex = encoded.split("$", 1)
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 180_000).hex(), digest_hex)

def audit(db, user_id, action, entity, entity_id, details=""):
    db.execute("INSERT INTO audit_log(user_id,action,entity_type,entity_id,details) VALUES(?,?,?,?,?)", (user_id,action,entity,entity_id,details))

def balance(db, item_type: str, item_id: int) -> int:
    return db.execute("SELECT COALESCE(SUM(qty_milli),0) FROM stock_movements WHERE item_type=? AND item_id=?", (item_type,item_id)).fetchone()[0]

def add_movement(db, typ, item_id, qty_milli, source_type, source_id, user_id, unit_cost=0):
    if qty_milli == 0: raise RuleError("Stock movement cannot be zero")
    db.execute("INSERT INTO stock_movements(item_type,item_id,qty_milli,source_type,source_id,user_id,unit_cost_paise) VALUES(?,?,?,?,?,?,?)", (typ,item_id,qty_milli,source_type,source_id,user_id,unit_cost))

def create_purchase(data, user_id):
    with connect() as db:
        cur = db.execute("INSERT INTO purchases(supplier_id,reference,user_id) VALUES(?,?,?)", (int(data["supplier_id"]), data["reference"], user_id))
        purchase_id=cur.lastrowid
        for line in data["lines"]:
            qty=int(line["qty_milli"]); cost=int(line["unit_cost_paise"]); mid=int(line["material_id"])
            if qty<=0 or cost<0: raise RuleError("Purchase quantity must be positive and cost non-negative")
            db.execute("INSERT INTO purchase_lines(purchase_id,material_id,qty_milli,unit_cost_paise) VALUES(?,?,?,?)",(purchase_id,mid,qty,cost))
            old_qty=balance(db,"material",mid)
            old_avg=db.execute("SELECT average_cost_paise_per_unit FROM materials WHERE id=?",(mid,)).fetchone()[0]
            new_avg=(old_qty*old_avg+qty*cost + (old_qty+qty)//2)//(old_qty+qty)
            db.execute("UPDATE materials SET average_cost_paise_per_unit=? WHERE id=?",(new_avg,mid))
            add_movement(db,"material",mid,qty,"purchase",purchase_id,user_id,cost)
        audit(db,user_id,"purchase.created","purchase",purchase_id,data["reference"])
        return purchase_id

def create_production(data, user_id):
    with connect() as db:
        product_id=int(data["product_id"]); actual_qty=int(data["actual_qty"]); planned_qty=int(data["planned_qty"])
        if actual_qty<=0 or planned_qty<=0: raise RuleError("Planned and actual output must be positive")
        bom=db.execute("SELECT material_id,qty_milli_per_packet FROM bom_lines WHERE product_id=?",(product_id,)).fetchall()
        if not bom: raise RuleError("Product has no BOM")
        ref=data["reference"]
        labour=int(data.get("labour_cost_paise",0)); overhead=int(data.get("overhead_cost_paise",0))
        if labour<0 or overhead<0: raise RuleError("Labour and overhead costs cannot be negative")
        cur=db.execute("INSERT INTO productions(reference,product_id,planned_qty,actual_qty,user_id,note,labour_cost_paise,overhead_cost_paise) VALUES(?,?,?,?,?,?,?,?)",(ref,product_id,planned_qty,actual_qty,user_id,data.get("note",""),labour,overhead))
        run_id=cur.lastrowid; entered={int(x["material_id"]):x for x in data.get("materials",[])}
        if not {int(x["material_id"]) for x in bom}.issubset(set(entered)): raise RuleError("Actual consumption must be supplied for every BOM material")
        for row in bom:
            mid=int(row["material_id"]); planned=int(row["qty_milli_per_packet"])*planned_qty
            actual=int(entered[mid]["actual_milli"]); damaged=int(entered[mid].get("damaged_milli",0))
            if actual<0 or damaged<0: raise RuleError("Consumption cannot be negative")
            if balance(db,"material",mid)<actual+damaged: raise RuleError(f"Insufficient stock for material {mid}")
            unit_cost=db.execute("SELECT average_cost_paise_per_unit FROM materials WHERE id=?",(mid,)).fetchone()[0]
            db.execute("INSERT INTO production_lines(production_id,material_id,planned_milli,actual_milli,damaged_milli,unit_cost_paise) VALUES(?,?,?,?,?,?)",(run_id,mid,planned,actual,damaged,unit_cost))
            if actual: add_movement(db,"material",mid,-actual,"production",run_id,user_id,unit_cost)
            if damaged: add_movement(db,"material",mid,-damaged,"production_damage",run_id,user_id,unit_cost)
        add_movement(db,"product",product_id,actual_qty*1000,"production",run_id,user_id)
        audit(db,user_id,"production.created","production",run_id,json.dumps(data,sort_keys=True))
        return run_id

def create_order(data,user_id):
    with connect() as db:
        customer_id=int(data["customer_id"])
        cur=db.execute("INSERT INTO orders(reference,customer_id,status,user_id,note) VALUES(?,?,'pending',?,?)",(data["reference"],customer_id,user_id,data.get("note","")))
        oid=cur.lastrowid
        for line in data["lines"]:
            qty=int(line["qty"])
            if qty<=0: raise RuleError("Order quantity must be positive")
            db.execute("INSERT INTO order_lines(order_id,product_id,qty) VALUES(?,?,?)",(oid,int(line["product_id"]),qty))
        audit(db,user_id,"order.created","order",oid)
        return oid

def approve_order(order_id,user_id):
    with connect() as db:
        order=db.execute("SELECT o.*,c.state_code FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.id=?",(order_id,)).fetchone()
        if not order or order["status"] not in ("pending","shortage"): raise RuleError("Order not found or not awaiting stock approval")
        lines=db.execute("SELECT l.*,p.selling_price_paise,p.gst_rate_bp FROM order_lines l JOIN products p ON p.id=l.product_id WHERE l.order_id=?",(order_id,)).fetchall()
        missing=[]
        for line in lines:
            available=balance(db,"product",line["product_id"] )//1000
            if available<line["qty"]: missing.append({"product_id":line["product_id"],"requested":line["qty"],"available":available,"shortage":line["qty"]-available})
        if missing:
            db.execute("UPDATE orders SET status='shortage',note=? WHERE id=?",(json.dumps(missing),order_id)); audit(db,user_id,"order.shortage","order",order_id,json.dumps(missing)); return {"status":"shortage","shortages":missing}
        taxable=sum(x["selling_price_paise"]*x["qty"] for x in lines)
        tax=sum((x["selling_price_paise"]*x["qty"]*x["gst_rate_bp"]+5000)//10000 for x in lines)
        intra=order["state_code"]==COMPANY_STATE
        cgst=tax//2 if intra else 0; sgst=tax-cgst if intra else 0; igst=0 if intra else tax
        today=date.today(); fy=f"{today.year}-{str(today.year+1)[-2:]}" if today.month>=4 else f"{today.year-1}-{str(today.year)[-2:]}"
        row=db.execute("SELECT next_number FROM invoice_sequences WHERE financial_year=?",(fy,)).fetchone(); seq=row[0] if row else 1
        db.execute("INSERT INTO invoice_sequences(financial_year,next_number) VALUES(?,?) ON CONFLICT(financial_year) DO UPDATE SET next_number=excluded.next_number",(fy,seq+1))
        number=f"BB/{fy}/{seq:04d}"
        cur=db.execute("INSERT INTO invoices(order_id,invoice_number,financial_year,taxable_paise,cgst_paise,sgst_paise,igst_paise,total_paise) VALUES(?,?,?,?,?,?,?,?)",(order_id,number,fy,taxable,cgst,sgst,igst,taxable+tax)); invoice_id=cur.lastrowid
        for line in lines: add_movement(db,"product",line["product_id"],-line["qty"]*1000,"invoice",invoice_id,user_id)
        db.execute("UPDATE orders SET status='invoiced' WHERE id=?",(order_id,)); audit(db,user_id,"invoice.posted","invoice",invoice_id,number)
        return {"status":"invoiced","invoice_id":invoice_id,"invoice_number":number,"taxable_paise":taxable,"cgst_paise":cgst,"sgst_paise":sgst,"igst_paise":igst,"total_paise":taxable+tax}

def record_payment(invoice_id,data,user_id):
    amount=int(data["amount_paise"])
    if amount<=0: raise RuleError("Payment must be positive")
    with connect() as db:
        inv=db.execute("SELECT total_paise FROM invoices WHERE id=? AND status='posted'",(invoice_id,)).fetchone()
        if not inv: raise RuleError("Posted invoice not found")
        paid=db.execute("SELECT COALESCE(SUM(amount_paise),0) FROM payments WHERE invoice_id=?",(invoice_id,)).fetchone()[0]
        if paid+amount>inv[0]: raise RuleError("Payment exceeds outstanding balance")
        cur=db.execute("INSERT INTO payments(invoice_id,amount_paise,reference,user_id) VALUES(?,?,?,?)",(invoice_id,amount,data["reference"],user_id)); audit(db,user_id,"payment.created","payment",cur.lastrowid)
        return {"paid_paise":paid+amount,"outstanding_paise":inv[0]-paid-amount}
