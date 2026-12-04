"""Small dependency-free JSON HTTP server for BatchBridge."""
from __future__ import annotations
import json, secrets, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .database import connect, initialize
from .services import RuleError, verify_password, create_order, create_purchase, create_production, approve_order, record_payment, balance, money
from .exports import xlsx

ROOT=Path(__file__).resolve().parent.parent
TOKENS={}
LOCK=threading.Lock()

def as_dicts(rows): return [dict(x) for x in rows]

def invoice_pdf(invoice_id: int) -> bytes:
    with connect() as db:
        row=db.execute("SELECT i.*,o.reference AS order_ref,c.name AS customer,c.state_code FROM invoices i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id WHERE i.id=?",(invoice_id,)).fetchone()
        if not row: raise RuleError("Invoice not found")
        lines=db.execute("SELECT p.name,l.qty,p.selling_price_paise FROM order_lines l JOIN products p ON p.id=l.product_id WHERE l.order_id=(SELECT order_id FROM invoices WHERE id=?)",(invoice_id,)).fetchall()
    text=["BatchBridge Foods - TAX INVOICE",f"Invoice: {row['invoice_number']}  Order: {row['order_ref']}",f"Bill to: {row['customer']}  State code: {row['state_code']}","Items:"]
    text += [f"{x['name']} x {x['qty']} @ Rs {money(x['selling_price_paise'])}" for x in lines]
    text += [f"Taxable: Rs {money(row['taxable_paise'])}",f"CGST: Rs {money(row['cgst_paise'])}  SGST: Rs {money(row['sgst_paise'])}  IGST: Rs {money(row['igst_paise'])}",f"Total: Rs {money(row['total_paise'])}","Computer generated invoice"]
    esc=lambda s:s.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
    commands="BT /F1 12 Tf 55 790 Td "+" ".join(f"({esc(s)}) Tj 0 -24 Td" for s in text)+" ET"
    stream=commands.encode("latin-1","replace")
    objs=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"\nendstream"]
    out=bytearray(b"%PDF-1.4\n"); offsets=[0]
    for i,obj in enumerate(objs,1): offsets.append(len(out)); out.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref=len(out); out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for off in offsets[1:]: out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return bytes(out)

class Handler(BaseHTTPRequestHandler):
    server_version="BatchBridge/1.0"
    def log_message(self, fmt,*args): print("%s - %s"%(self.address_string(),fmt%args))
    def body(self):
        n=int(self.headers.get("Content-Length",0)); raw=self.rfile.read(n)
        return json.loads(raw or b"{}")
    def send_json(self,obj,status=200):
        body=json.dumps(obj,default=str).encode(); self.send_response(status); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body))); self.send_header("Access-Control-Allow-Origin","*"); self.end_headers(); self.wfile.write(body)
    def send_bytes(self,body,mime,name=None):
        self.send_response(200); self.send_header("Content-Type",mime); self.send_header("Content-Length",str(len(body)))
        if name:self.send_header("Content-Disposition",f'attachment; filename="{name}"')
        self.end_headers(); self.wfile.write(body)
    def user(self):
        token=self.headers.get("Authorization","").removeprefix("Bearer ")
        return TOKENS.get(token)
    def require(self,*roles):
        u=self.user()
        if not u: raise PermissionError("Please log in")
        if roles and u["role"] not in roles: raise PermissionError("Your role cannot perform this action")
        return u
    def do_OPTIONS(self): self.send_response(204); self.send_header("Access-Control-Allow-Origin","*"); self.send_header("Access-Control-Allow-Headers","Authorization,Content-Type"); self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS"); self.end_headers()
    def do_GET(self):
        path=urlparse(self.path).path
        try:
            if path=="/" or path=="/index.html": return self.send_bytes((ROOT/"web"/"index.html").read_bytes(),"text/html; charset=utf-8")
            if path=="/app.js": return self.send_bytes((ROOT/"web"/"app.js").read_bytes(),"text/javascript; charset=utf-8")
            u=self.require()
            with connect() as db:
                if path=="/api/me": return self.send_json({"username":u["username"],"role":u["role"]})
                if path=="/api/products": return self.send_json(as_dicts(db.execute("SELECT * FROM products WHERE active=1 ORDER BY name")))
                if path=="/api/bom": return self.send_json(as_dicts(db.execute("SELECT b.*,p.name product,m.name material,m.unit FROM bom_lines b JOIN products p ON p.id=b.product_id JOIN materials m ON m.id=b.material_id ORDER BY p.name,m.name")))
                if path=="/api/customers": return self.send_json(as_dicts(db.execute("SELECT * FROM customers ORDER BY name")))
                if path=="/api/materials":
                    rows=as_dicts(db.execute("SELECT * FROM materials ORDER BY name"))
                    for x in rows:x["balance_milli"]=balance(db,"material",x["id"])
                    return self.send_json(rows)
                if path=="/api/orders": return self.send_json(as_dicts(db.execute("SELECT o.*,c.name customer FROM orders o JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC")))
                if path=="/api/invoices": return self.send_json(as_dicts(db.execute("SELECT i.*,c.name customer,COALESCE((SELECT SUM(amount_paise) FROM payments p WHERE p.invoice_id=i.id),0) paid_paise FROM invoices i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id ORDER BY i.id DESC")))
                if path=="/api/suppliers": return self.send_json(as_dicts(db.execute("SELECT * FROM suppliers")))
                if path=="/api/summary":
                    product=as_dicts(db.execute("SELECT id,name FROM products")); stock={str(x["id"]):balance(db,"product",x["id"])//1000 for x in product}
                    pending=db.execute("SELECT COUNT(*) FROM orders WHERE status IN ('pending','shortage')").fetchone()[0]
                    sales=db.execute("SELECT COALESCE(SUM(total_paise),0) FROM invoices WHERE status='posted'").fetchone()[0]
                    ar=db.execute("SELECT COALESCE(SUM(i.total_paise),0)-COALESCE((SELECT SUM(amount_paise) FROM payments p WHERE p.invoice_id=i.id),0) FROM invoices i WHERE i.status='posted'").fetchone()[0]
                    return self.send_json({"stock":stock,"products":product,"pending_orders":pending,"sales_paise":sales,"receivables_paise":ar})
                if path=="/api/reports/stock.csv":
                    lines=["type,item,unit,balance_milli"]
                    for x in db.execute("SELECT id,name,unit FROM materials"):lines.append(f"material,{x['name']},{x['unit']},{balance(db,'material',x['id'])}")
                    for x in db.execute("SELECT id,name FROM products"):lines.append(f"product,{x['name']},packet,{balance(db,'product',x['id'])//1000}")
                    return self.send_bytes(("\r\n".join(lines)+"\r\n").encode(),"text/csv","stock.csv")
                if path=="/api/reports/sales.csv":
                    rows=db.execute("SELECT i.invoice_number,c.name,i.taxable_paise,i.cgst_paise,i.sgst_paise,i.igst_paise,i.total_paise,i.created_at FROM invoices i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id ORDER BY i.id")
                    lines=["invoice,customer,taxable_paise,cgst_paise,sgst_paise,igst_paise,total_paise,date"]+[",".join(str(v).replace(","," ") for v in x) for x in rows]
                    return self.send_bytes(("\r\n".join(lines)+"\r\n").encode(),"text/csv","sales-register.csv")
                if path in ("/api/reports/stock.xlsx","/api/reports/sales.xlsx"):
                    if path.endswith("stock.xlsx"):
                        rows=[["Type","Item","Unit","Balance milli-units"]]
                        for x in db.execute("SELECT id,name,unit FROM materials"):rows.append(["material",x["name"],x["unit"],balance(db,"material",x["id"])])
                        for x in db.execute("SELECT id,name FROM products"):rows.append(["product",x["name"],"packet",balance(db,"product",x["id"])//1000])
                        return self.send_bytes(xlsx(rows,"Stock"),"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","stock.xlsx")
                    rows=[["Invoice","Customer","Taxable paise","CGST paise","SGST paise","IGST paise","Total paise","Date"]]
                    rows += [list(x) for x in db.execute("SELECT i.invoice_number,c.name,i.taxable_paise,i.cgst_paise,i.sgst_paise,i.igst_paise,i.total_paise,i.created_at FROM invoices i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id ORDER BY i.id")]
                    return self.send_bytes(xlsx(rows,"Sales"),"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","sales-register.xlsx")
                if path=="/api/reports/variances":
                    runs=as_dicts(db.execute("SELECT p.id,p.reference,p.planned_qty,p.actual_qty FROM productions p ORDER BY p.id DESC"))
                    for run in runs:
                        run["yield_variance_pct"]=round((run["actual_qty"]-run["planned_qty"])*100/run["planned_qty"],2)
                        run["yield_flag"]=abs(run["yield_variance_pct"])>=2
                        run["materials"]=as_dicts(db.execute("SELECT m.name,m.unit,l.planned_milli,l.actual_milli,l.damaged_milli,ROUND(100.0*(l.actual_milli-l.planned_milli)/NULLIF(l.planned_milli,0),2) variance_pct FROM production_lines l JOIN materials m ON m.id=l.material_id WHERE l.production_id=?",(run["id"],)))
                        for row in run["materials"]:row["flag"]=abs(row["variance_pct"] or 0)>=2
                    return self.send_json(runs)
                if path=="/api/reports/gst":
                    return self.send_json(as_dicts(db.execute("SELECT financial_year,COUNT(*) invoice_count,SUM(taxable_paise) taxable_paise,SUM(cgst_paise) cgst_paise,SUM(sgst_paise) sgst_paise,SUM(igst_paise) igst_paise,SUM(total_paise) total_paise FROM invoices WHERE status='posted' GROUP BY financial_year ORDER BY financial_year DESC")))
                if path=="/api/reports/monthly":
                    return self.send_json(as_dicts(db.execute("SELECT substr(created_at,1,7) month,COUNT(*) invoice_count,SUM(taxable_paise) taxable_paise,SUM(cgst_paise) cgst_paise,SUM(sgst_paise) sgst_paise,SUM(igst_paise) igst_paise,SUM(total_paise) total_paise FROM invoices WHERE status='posted' GROUP BY substr(created_at,1,7) ORDER BY month DESC")))
                if path=="/api/reports/purchases":
                    return self.send_json(as_dicts(db.execute("SELECT p.reference,p.created_at,s.name supplier,m.name material,l.qty_milli,l.unit_cost_paise FROM purchases p JOIN suppliers s ON s.id=p.supplier_id JOIN purchase_lines l ON l.purchase_id=p.id JOIN materials m ON m.id=l.material_id ORDER BY p.id DESC")))
                if path=="/api/reports/audit":
                    return self.send_json(as_dicts(db.execute("SELECT a.*,u.username FROM audit_log a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.id DESC LIMIT 500")))
                if path=="/api/reports/ageing":
                    return self.send_json(as_dicts(db.execute("SELECT c.name customer,i.invoice_number,i.total_paise-COALESCE((SELECT SUM(p.amount_paise) FROM payments p WHERE p.invoice_id=i.id),0) outstanding_paise,CAST(julianday('now')-julianday(i.created_at) AS INTEGER) age_days FROM invoices i JOIN orders o ON o.id=i.order_id JOIN customers c ON c.id=o.customer_id WHERE i.status='posted' AND i.total_paise>COALESCE((SELECT SUM(p.amount_paise) FROM payments p WHERE p.invoice_id=i.id),0) ORDER BY age_days DESC")))
                if path=="/api/reports/costing":
                    rows=as_dicts(db.execute("SELECT p.id,p.reference,p.actual_qty,p.labour_cost_paise,p.overhead_cost_paise,COALESCE(SUM(((l.actual_milli+l.damaged_milli)*l.unit_cost_paise+500)/1000),0) material_cost_paise FROM productions p LEFT JOIN production_lines l ON l.production_id=p.id GROUP BY p.id ORDER BY p.id DESC"))
                    for row in rows:
                        row["total_cost_paise"]=row["material_cost_paise"]+row["labour_cost_paise"]+row["overhead_cost_paise"]
                        row["cost_per_packet_paise"]=(row["total_cost_paise"]+row["actual_qty"]//2)//row["actual_qty"]
                    return self.send_json(rows)
                if path.startswith("/api/invoices/") and path.endswith(".pdf"):
                    iid=int(path.split("/")[3].split(".")[0]); return self.send_bytes(invoice_pdf(iid),"application/pdf",f"invoice-{iid}.pdf")
                if path=="/api/reports/ledger":
                    return self.send_json(as_dicts(db.execute("SELECT m.*,CASE WHEN item_type='material' THEN (SELECT name FROM materials WHERE id=item_id) ELSE (SELECT name FROM products WHERE id=item_id) END item_name FROM stock_movements m ORDER BY id DESC LIMIT 500")))
            return self.send_json({"error":"Not found"},404)
        except PermissionError as e:return self.send_json({"error":str(e)},401 if not self.user() else 403)
        except Exception as e:return self.send_json({"error":str(e)},400)
    def do_POST(self):
        path=urlparse(self.path).path
        try:
            data=self.body()
            if path=="/api/login":
                with connect() as db: row=db.execute("SELECT * FROM users WHERE username=?",(data.get("username",""),)).fetchone()
                if not row or not verify_password(data.get("password",""),row["password_hash"]): return self.send_json({"error":"Invalid username or password"},401)
                token=secrets.token_urlsafe(32); payload={"id":row["id"],"username":row["username"],"role":row["role"]}
                with LOCK:TOKENS[token]=payload
                return self.send_json({"token":token,"user":payload})
            u=self.user()
            if not u: raise PermissionError("Please log in")
            if path=="/api/orders":
                if u["role"] not in ("admin","salesman","owner"): raise PermissionError("Salesman role required")
                return self.send_json({"id":create_order(data,u["id"])},201)
            if path in ("/api/customers","/api/products","/api/materials","/api/bom"):
                if u["role"]!="admin": raise PermissionError("Admin role required")
                with connect() as db:
                    if path=="/api/customers":
                        cur=db.execute("INSERT INTO customers(name,state_code,gstin,credit_limit_paise) VALUES(?,?,?,?)",(data["name"],data["state_code"],data.get("gstin",""),int(data.get("credit_limit_paise",0))))
                    elif path=="/api/products":
                        cur=db.execute("INSERT INTO products(sku,name,pack_g,selling_price_paise,gst_rate_bp) VALUES(?,?,?,?,?)",(data["sku"],data["name"],int(data["pack_g"]),int(data["selling_price_paise"]),int(data.get("gst_rate_bp",500))))
                    elif path=="/api/materials":
                        cur=db.execute("INSERT INTO materials(sku,name,unit,reorder_level_milli,average_cost_paise_per_unit) VALUES(?,?,?,?,?)",(data["sku"],data["name"],data["unit"],int(data.get("reorder_level_milli",0)),int(data.get("average_cost_paise_per_unit",0))))
                    else:
                        db.execute("INSERT INTO bom_lines(product_id,material_id,qty_milli_per_packet) VALUES(?,?,?)",(int(data["product_id"]),int(data["material_id"]),int(data["qty_milli_per_packet"]))); cur=type("Result",(),{"lastrowid":db.execute("SELECT last_insert_rowid()").fetchone()[0]})()
                    db.execute("INSERT INTO audit_log(user_id,action,entity_type,entity_id,details) VALUES(?,?,?,?,?)",(u["id"],"master.created",path.rsplit('/',1)[-1],cur.lastrowid,json.dumps(data)))
                    return self.send_json({"id":cur.lastrowid},201)
            if path=="/api/purchases":
                if u["role"] not in ("admin","accounts"): raise PermissionError("Admin or accounts role required")
                return self.send_json({"id":create_purchase(data,u["id"])},201)
            if path=="/api/production":
                if u["role"] not in ("admin","production"): raise PermissionError("Production role required")
                return self.send_json({"id":create_production(data,u["id"])},201)
            if path.startswith("/api/orders/") and path.endswith("/approve"):
                if u["role"] not in ("admin","owner"): raise PermissionError("Admin role required")
                return self.send_json(approve_order(int(path.split("/")[3]),u["id"]))
            if path.startswith("/api/invoices/") and path.endswith("/payments"):
                if u["role"] not in ("admin","accounts"): raise PermissionError("Accounts role required")
                return self.send_json(record_payment(int(path.split("/")[3]),data,u["id"]))
            return self.send_json({"error":"Not found"},404)
        except PermissionError as e:return self.send_json({"error":str(e)},401 if not self.user() else 403)
        except RuleError as e:return self.send_json({"error":str(e)},422)
        except Exception as e:return self.send_json({"error":str(e)},400)

def main():
    initialize(); host="127.0.0.1"; port=8000
    print(f"BatchBridge running at http://{host}:{port}")
    ThreadingHTTPServer((host,port),Handler).serve_forever()
if __name__=="__main__":main()
