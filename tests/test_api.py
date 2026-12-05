import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app, connect
from seed import seed

BODY = {'patient_code':'SYN-0001','facility':'Clinic A','service':'Nutrition','visit_date':'2025-01-02','status':'Completed'}

class APITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.sqlite'
        self.client=TestClient(create_app(self.path));self.client.__enter__();self.addCleanup(self.client.__exit__,None,None,None)
    def add(self, **kw):
        r=self.client.post('/visits',json=dict(BODY,**kw));self.assertEqual(r.status_code,201,r.text);return r
    def test_health(self): self.assertEqual(self.client.get('/health').json()['status'],'ok')
    def test_create(self):
        r=self.add();self.assertEqual(r.json()['patient_code'],'SYN-0001');self.assertEqual(r.headers['location'],f"/visits/{r.json()['id']}")
    def test_get(self):
        x=self.add().json();self.assertEqual(self.client.get(f"/visits/{x['id']}").json(),x)
    def test_patch(self):
        x=self.add().json();r=self.client.patch(f"/visits/{x['id']}",json={'status':'Cancelled'});self.assertEqual(r.json()['status'],'Cancelled');self.assertEqual(r.json()['service'],'Nutrition')
    def test_delete(self):
        i=self.add().json()['id'];r=self.client.delete(f'/visits/{i}');self.assertEqual(r.status_code,204);self.assertEqual(r.content,b'');self.assertEqual(self.client.get(f'/visits/{i}').status_code,404)
    def test_missing(self):
        for method,kw in [('get',{}),('delete',{}),('patch',{'json':{'status':'Cancelled'}})]:self.assertEqual(getattr(self.client,method)('/visits/999',**kw).status_code,404)
    def test_invalid_create(self):
        for k,v in [('patient_code','REAL-0001'),('visit_date','2025-02-29'),('status','Other'),('facility','X'),('name','Someone')]:self.assertEqual(self.client.post('/visits',json=dict(BODY,**{k:v})).status_code,422)
    def test_invalid_patch(self):
        i=self.add().json()['id']
        for body in [{},{'service':None},{'patient_code':'SYN-0002'},{'status':'bad'}]:self.assertEqual(self.client.patch(f'/visits/{i}',json=body).status_code,422)
    def test_pagination(self):
        for _ in range(4):self.add()
        a=self.client.get('/visits?limit=2').json();b=self.client.get('/visits?limit=2&offset=2').json();self.assertEqual(a['total'],4);self.assertEqual(len(a['items']),2);self.assertLess(a['items'][-1]['id'],b['items'][0]['id'])
    def test_filters(self):
        self.add();self.add(facility='Clinic B');self.add(status='No-show');self.add(visit_date='2025-03-01')
        r=self.client.get('/visits?facility=Clinic+A&status=Completed&start=2025-01-01&end=2025-01-31&service=Nutrition').json();self.assertEqual(r['total'],1)
    def test_invalid_queries(self):
        for q in ['limit=0','limit=101','offset=-1','facility=bad','start=2025-03-01&end=2025-01-01']:self.assertEqual(self.client.get('/visits?'+q).status_code,422)
    def test_summary(self):
        self.add();self.add(status='No-show');self.add(status='Cancelled');self.add(status='Scheduled');s=self.client.get('/summary').json();self.assertEqual(s['total'],4);self.assertEqual(s['no_show_denominator'],2);self.assertEqual(s['no_show_rate'],.5)
    def test_empty_summary(self):self.assertIsNone(self.client.get('/summary').json()['no_show_rate'])
    def test_seed(self):
        self.assertEqual(seed(self.path),120);self.assertEqual(self.client.get('/visits').json()['total'],120)
        with self.assertRaises(ValueError):seed(self.path)
    def test_persistence(self):
        i=self.add().json()['id']
        with TestClient(create_app(self.path)) as c:self.assertEqual(c.get(f'/visits/{i}').status_code,200)
    def test_openapi(self):
        o=self.client.get('/openapi.json').json();self.assertIn('/visits',o['paths']);self.assertIn('patch',o['paths']['/visits/{visit_id}'])
    def test_bound_parameters(self):
        r=self.client.get('/visits',params={'facility':"Clinic A' OR 1=1 --"});self.assertEqual(r.status_code,422)
    def test_db_constraints(self):
        with self.assertRaises(Exception) as ctx:
            with connect(self.path) as c:c.execute("INSERT INTO visits(patient_code,facility,service,visit_date,status) VALUES('BAD','Clinic A','Nutrition','2025-01-01','Completed')")
        import sqlite3
        self.assertIsInstance(ctx.exception,sqlite3.IntegrityError)
