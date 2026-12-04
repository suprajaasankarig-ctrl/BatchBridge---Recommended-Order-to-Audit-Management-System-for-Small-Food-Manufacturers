import os, unittest
from pathlib import Path

os.environ['BATCHBRIDGE_DB']=str(Path(__file__).resolve().parent/'test.sqlite3')
from app.database import connect, initialize
from app.seed import load_demo
from app.services import balance, money_to_paise, RuleError, create_order, approve_order

class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_demo(reset=True,benchmark=True)
    def test_expected_stock_balances(self):
        with connect() as db:
            self.assertEqual(balance(db,'material',1),120000)
            self.assertEqual(balance(db,'material',2),19500)
            self.assertEqual(balance(db,'material',3),306000)
            self.assertEqual(balance(db,'product',1),88000)
    def test_variances_and_invoice_figures(self):
        with connect() as db:
            p=db.execute('SELECT planned_qty,actual_qty FROM productions WHERE id=1').fetchone()
            self.assertEqual((p['planned_qty'],p['actual_qty']),(200,188))
            line=db.execute('SELECT planned_milli,actual_milli FROM production_lines WHERE production_id=1 AND material_id=2').fetchone()
            self.assertEqual(line['planned_milli'],10000);self.assertEqual(line['actual_milli'],10500)
            i=db.execute('SELECT * FROM invoices WHERE id=1').fetchone()
            self.assertEqual((i['taxable_paise'],i['cgst_paise'],i['sgst_paise'],i['total_paise']),(750000,18750,18750,787500))
            paid=db.execute('SELECT SUM(amount_paise) FROM payments WHERE invoice_id=1').fetchone()[0]
            self.assertEqual(i['total_paise']-paid,387500)
    def test_distributor_shortage_is_32(self):
        with connect() as db:
            row=db.execute("SELECT note FROM orders WHERE reference='SO-DEMO-DISTRIBUTOR-B'").fetchone()
            import json
            self.assertEqual(json.loads(row['note'])[0]['shortage'],32)
    def test_tax_money_uses_paise(self):
        self.assertEqual(money_to_paise('187.50'),18750)
    def test_cost_per_packet_and_ledger_sources(self):
        with connect() as db:
            cost=db.execute("SELECT COALESCE(SUM(((actual_milli+damaged_milli)*unit_cost_paise+500)/1000),0) FROM production_lines WHERE production_id=1").fetchone()[0]
            self.assertEqual(cost,2596300)
            self.assertEqual((cost+188//2)//188,13810)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM stock_movements WHERE source_type='production' AND source_id=1").fetchone()[0],4)
    def test_stock_shortage_does_not_create_invoice(self):
        create_order({'customer_id':1,'reference':'SO-TOO-MANY','lines':[{'product_id':1,'qty':1000}]},2)
        result=approve_order(3,1)
        self.assertEqual(result['status'],'shortage')
        with connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM invoices').fetchone()[0],1)

if __name__=='__main__':unittest.main()
