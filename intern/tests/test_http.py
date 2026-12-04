import json, os, threading, unittest, urllib.request, zipfile
from urllib.error import HTTPError
from io import BytesIO
from pathlib import Path
os.environ.setdefault('BATCHBRIDGE_DB',str(Path(__file__).resolve().parent/'http-test.sqlite3'))
from app.database import DB_PATH, connect
from app.seed import load_demo
from app.server import Handler
from http.server import ThreadingHTTPServer

class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DB_PATH.exists(): load_demo(reset=True,benchmark=True)
        else:
            with connect() as db:
                if not db.execute('SELECT COUNT(*) FROM users').fetchone()[0]:load_demo(reset=True,benchmark=True)
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        req=urllib.request.Request(cls.base+'/api/login',data=json.dumps({'username':'admin','password':'batchbridge'}).encode(),headers={'Content-Type':'application/json'})
        cls.token=json.load(urllib.request.urlopen(req))['token']
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=2)
    def request(self,path,token=None):
        headers={'Authorization':'Bearer '+(token or self.token)}
        return urllib.request.urlopen(urllib.request.Request(self.base+path,headers=headers))
    def test_authenticated_summary_and_report_endpoints(self):
        data=json.load(self.request('/api/summary'))
        self.assertEqual(data['stock']['1'],88)
        self.assertEqual(json.load(self.request('/api/reports/variances'))[0]['yield_variance_pct'],-6.0)
    def test_all_seed_roles_can_log_in(self):
        for username in ('admin','sales','production','accounts','owner'):
            req=urllib.request.Request(self.base+'/api/login',data=json.dumps({'username':username,'password':'batchbridge'}).encode(),headers={'Content-Type':'application/json'})
            payload=json.load(urllib.request.urlopen(req))
            self.assertEqual(payload['user']['username'],username)
            self.assertTrue(payload['token'])
    def test_pdf_and_xlsx_are_real_files(self):
        pdf=self.request('/api/invoices/1.pdf');self.assertEqual(pdf.read(5),b'%PDF-')
        book=self.request('/api/reports/stock.xlsx').read()
        with zipfile.ZipFile(BytesIO(book)) as z:self.assertIn('xl/worksheets/sheet1.xml',z.namelist())
    def test_production_role_cannot_post_admin_purchase(self):
        req=urllib.request.Request(self.base+'/api/login',data=json.dumps({'username':'production','password':'batchbridge'}).encode(),headers={'Content-Type':'application/json'})
        prod=json.load(urllib.request.urlopen(req))['token']
        req=urllib.request.Request(self.base+'/api/purchases',data=b'{}',headers={'Content-Type':'application/json','Authorization':'Bearer '+prod},method='POST')
        try:urllib.request.urlopen(req)
        except HTTPError as error:
            self.assertEqual(error.code,403);error.close()
        else:self.fail('Production role unexpectedly created a purchase')

if __name__=='__main__':unittest.main()
