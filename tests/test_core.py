import sys,os,tempfile,unittest,json,time,hashlib,hmac
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'agent'));sys.path.insert(0,str(ROOT/'service'))
from cryptography.fernet import Fernet
os.environ['GESTOR_DATA']=tempfile.mkdtemp();os.environ['GESTOR_ENCRYPTION_KEY']=Fernet.generate_key().decode();os.environ['PAYMENT_WEBHOOK_SECRET']='test-only-not-for-production'
from fastapi.testclient import TestClient
import app
from m3u import parse
class Core(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.client=TestClient(app.app,headers={"Origin":"http://testserver"});cls.admin_id=app.uid()
  with app.db() as c:c.execute('INSERT INTO users(id,name,email,password,role,referral_code,created) VALUES(?,?,?,?,?,?,?)',(cls.admin_id,'Admin','admin@example.test',app.pwd('admin-test-123456'),'admin','ADM',app.now()))
  cls.a={'Authorization':'Bearer '+cls.client.post('/auth/login',json={'email':'admin@example.test','password':'admin-test-123456'}).json()['token']}
  cls.client.post('/admin/plans',headers=cls.a,json={'name':'Mensal','price_cents':4900,'days':30,'server_limit':2})
  cls.plan=cls.client.get('/plans').json()[0]['id']
 def client_account(self,suffix,referral=''):
  email=app.uid()+'@example.test';r=self.client.post('/auth/register',json={'name':suffix,'email':email,'password':'client-test-123456','referral':referral});self.assertEqual(r.status_code,200)
  r=self.client.post('/auth/login',json={'email':email,'password':'client-test-123456'}).json();return r['user'],{'Authorization':'Bearer '+r['token']}
 def enable(self,u):self.client.post('/admin/clients/'+u['id'],headers=self.a,json={'plan_id':self.plan,'expires':app.now()+86400,'blocked':False})
 def payment(self,i,event=None,amount=4900,payment=None):
  raw=json.dumps({'event_id':event or app.uid(),'payment_id':payment or app.uid(),'invoice_id':i,'amount_cents':amount,'currency':'BRL','status':'paid'}).encode();ts=str(app.now());sig=hmac.new(os.environ['PAYMENT_WEBHOOK_SECRET'].encode(),ts.encode()+b'.'+raw,hashlib.sha256).hexdigest()
  return self.client.post('/payments/confirmed',content=raw,headers={'x-timestamp':ts,'x-signature':sig,'content-type':'application/json'})
 def test_payment_idempotency_expiry_and_referral(self):
  ref,rh=self.client_account('Indicador');u,h=self.client_account('Cliente',ref['referral_code'])
  self.client.post('/admin/referral',headers=self.a,json={'days':7})
  self.assertEqual(self.client.post('/servers',headers=h,json={'name':'Meu XUI'}).status_code,402)
  inv=self.client.post('/invoices',headers=h,json={'plan_id':self.plan}).json()['id']
  self.assertEqual(self.payment(inv,amount=4901).status_code,400)
  event=app.uid();pid=app.uid();self.assertEqual(self.payment(inv,event=event,payment=pid).status_code,200)
  expires=self.client.get('/me',headers=h).json()['expires']
  self.assertEqual(self.payment(inv,event=event,payment=pid).status_code,200)
  self.assertEqual(self.payment(inv,payment=pid).status_code,200)
  self.assertEqual(self.client.get('/me',headers=h).json()['expires'],expires)
  self.assertEqual(len(self.client.get('/referrals',headers=rh).json()['credits']),1)
  self.assertEqual(self.client.post('/servers',headers=h,json={'name':'Meu XUI'}).status_code,200)
  with app.db() as c:c.execute('UPDATE users SET expires=? WHERE id=?',(app.now()-1,u['id']))
  self.assertEqual(self.client.post('/servers',headers=h,json={'name':'Outro XUI'}).status_code,402)
 def test_tenant_isolation_and_lease(self):
  u,h=self.client_account('Cliente A');v,vh=self.client_account('Cliente B');self.enable(u);self.enable(v)
  s=self.client.post('/servers',headers=h,json={'name':'XUI A'}).json();agent={'Authorization':'Bearer '+s['token']}
  src={'name':'Fonte','server_id':s['id'],'url':'https://example.com/list.m3u','options':{'server_id':1,'on_demand':True}}
  self.assertEqual(self.client.post('/sources',headers=vh,json=src).status_code,404)
  id=self.client.post('/sources',headers=h,json=src).json()['id']
  self.assertEqual(self.client.post('/sources/'+id+'/run',headers=vh).status_code,404)
  job=self.client.post('/sources/'+id+'/run',headers=h).json()['id']
  self.assertEqual(self.client.post('/sources/'+id+'/run',headers=h).json()['id'],job)
  j=self.client.post('/agent/claim',headers=agent).json()['job']
  self.assertEqual(j['id'],job)
  self.assertEqual(self.client.post('/agent/jobs/'+job,headers=agent,json={'lease':'incorrect','status':'completed'}).status_code,409)
  self.assertEqual(self.client.post('/agent/jobs/'+job,headers=agent,json={'lease':j['lease'],'status':'completed','result':{'created':1}}).status_code,200)
  self.assertEqual(self.client.get('/jobs',headers=vh).json(),[])
  self.assertNotIn('secret',self.client.get('/sources',headers=h).json()[0])
 def test_manual_block_not_removed_by_payment(self):
  u,h=self.client_account('Bloqueado');self.enable(u)
  self.client.post('/admin/clients/'+u['id'],headers=self.a,json={'plan_id':self.plan,'expires':app.now(),'blocked':True})
  id=self.client.post('/invoices',headers=h,json={'plan_id':self.plan}).json()['id'];self.payment(id)
  self.assertFalse(self.client.get('/me',headers=h).json()['active'])
 def test_invalid_webhook(self):self.assertEqual(self.client.post('/payments/confirmed',json={'status':'paid'}).status_code,401)
 def test_parser(self):
  text='''#EXTM3U
#EXTINF:-1 group-title="Ação, Drama",Filme (2020)
https://example.com/movie/1.mp4
#EXTINF:-1 group-title="Series",Minha Série S01E02
https://example.com/series/2.mkv
#EXTINF:-1 tvg-id="tv1" group-title="TV",Canal
https://example.com/live/1.ts
#EXTINF:-1,Ambíguo
https://example.com/123
'''
  rows=list(parse(text.splitlines()));self.assertEqual([r.get('type') for r in rows],['movie','series','live',None]);self.assertEqual(rows[0]['group'],'Ação, Drama');self.assertEqual(rows[1]['episode'],2);self.assertIn('error',rows[3])
 def test_automatic_invoice_singleton(self):
  u,h=self.client_account('Renovação');self.enable(u);app.tick();app.tick()
  self.assertEqual(len(self.client.get('/invoices',headers=h).json()),1)
if __name__=='__main__':unittest.main()
