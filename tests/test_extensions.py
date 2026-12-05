import sys,os,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'agent'));sys.path.insert(0,str(ROOT/'service'))
import test_core
from fastapi.testclient import TestClient
import app
from sports_core import read_m3u,generate,m3u,parse_games
from extensions import domain_change

M3U='#EXTM3U\n#EXTINF:-1 group-title="Esportes, BR",SporTV FHD\nhttps://media.example/live/one.ts\n#EXTINF:-1,SporTV HD\nhttps://media.example/live/two.ts\n'
class Modules(unittest.TestCase):
 def setUp(self):
  self.c=TestClient(app.app,headers={'Origin':'http://testserver'});self.u=app.uid()
  with app.db() as c:c.execute('INSERT INTO users(id,name,email,password,role,referral_code,created) VALUES(?,?,?,?,?,?,?)',(self.u,'Tester',self.u+'@example.test',app.pwd('test-password-long'),'admin',self.u,app.now()))
  login=self.c.post('/auth/login',json={'email':self.u+'@example.test','password':'test-password-long'})
  self.h={'Authorization':'Bearer '+login.json()['token']}
  self.s=self.c.post('/servers',headers=self.h,json={'name':'Test server'}).json();self.ah={'Authorization':'Bearer '+self.s['token']}
  self.inv={'servers':[{'id':1,'server_name':'Main'}],'bouquets':[{'id':1,'bouquet_name':'Sports'}],'categories':[],'extensions':True}
  self.c.post('/agent/heartbeat',headers=self.ah,json={'inventory':self.inv})
 def post(self,path,body):
  r=self.c.post(path,headers=self.h,json=body);self.assertEqual(r.status_code,200,r.text);return r.json()
 def playlist(self):return self.post('/sports/playlists',{'name':'Sports','text':M3U})['id']
 def destination(self,pid):
  d={'name':'Daily','server_id':self.s['id'],'xui_server_id':1,'playlist_ids':[pid],'bouquet_ids':[1],'enabled':True,'schedule':'00:00'}
  self.post('/sports/destinations/test',d);return d
 def test_server_inventory_owner_only(self):
  path='/servers/'+self.s['id']+'/inventory'
  response=self.c.get(path)
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.json()['inventory']['servers'],self.inv['servers'])
  other=TestClient(app.app)
  self.assertEqual(other.get(path).status_code,401)
  v=app.uid()
  with app.db() as c:
   c.execute('INSERT INTO users(id,name,email,password,role,referral_code,created) VALUES(?,?,?,?,?,?,?)',(v,'Other',v+'@example.test',app.pwd('test-password-long'),'admin',v,app.now()))
  token=other.post('/auth/login',json={'email':v+'@example.test','password':'test-password-long'}).json()['token']
  self.assertEqual(other.get(path,headers={'Authorization':'Bearer '+token}).status_code,404)
 def test_legacy_movie_routes_fast_without_disabling_tmdb(self):
  from agent import Agent
  a=object.__new__(Agent)
  with patch.object(a,'import_movies_fast',return_value='fast') as fast:
   self.assertEqual(a.execute({'options':{'content_type':'movie','use_tmdb':False}}),'fast')
   fast.assert_called_once()
  with patch.object(a,'validate_options',side_effect=ValueError('advanced-path')):
   with self.assertRaisesRegex(ValueError,'advanced-path'):
    a.execute({'options':{'content_type':'movie','use_tmdb':True}})
 def test_cookie_session_reload_logout_csrf(self):
  self.assertEqual(self.c.get('/me').status_code,200)
  cookie=self.c.cookies.get('gestor_session');self.assertTrue(cookie)
  with TestClient(app.app,headers={'Origin':'http://testserver'},cookies={'gestor_session':cookie}) as reopened:
   self.assertEqual(reopened.get('/me').status_code,200)
   self.assertEqual(reopened.post('/servers',json={'name':'Forbidden'},headers={'Origin':'https://attacker.example'}).status_code,403)
   self.assertEqual(reopened.post('/auth/logout').status_code,200)
   self.assertEqual(reopened.get('/me').status_code,401)
 def test_list_export_mapping_tenant_isolation(self):
  pid=self.playlist();r=self.c.get('/sports/playlists/'+pid+'/entries',headers=self.h).json();self.assertNotIn('url',r[0])
  self.post('/sports/mappings',{'name':'Sport TV','aliases':['SporTV'],'entry_ids':[r[0]['id']]})
  out=self.post('/sports/playlists/'+pid+'/export',['Esportes, BR']);self.assertEqual(len(read_m3u(out['m3u'])),1)
  other=TestClient(app.app);self.assertEqual(other.get('/sports/playlists').status_code,401)
  v=app.uid()
  with app.db() as c:
   c.execute('INSERT INTO users(id,name,email,password,role,referral_code,created) VALUES(?,?,?,?,?,?,?)',(v,'Other',v+'@example.test',app.pwd('test-password-long'),'admin',v,app.now()))
  token=other.post('/auth/login',json={'email':v+'@example.test','password':'test-password-long'}).json()['token']
  self.assertEqual(other.get('/sports/playlists/'+pid+'/entries',headers={'Authorization':'Bearer '+token}).status_code,404)
 def test_games_lease_encryption_and_scheduler_once(self):
  from datetime import datetime
  from zoneinfo import ZoneInfo
  day=datetime.now(ZoneInfo('America/Sao_Paulo')).date().isoformat()
  pid=self.playlist();self.destination(pid)
  self.post('/sports/program',{'day':day,'text':json.dumps([{'time':'20:00','league':'A','home':'B','away':'C','channels':['SporTV']}])})
  app.sports_tick();app.sports_tick()
  js=self.c.get('/jobs',headers=self.h).json();self.assertEqual(len(js),1)
  j=self.post_agent_claim();self.assertEqual(j['kind'],'games');self.assertEqual(len(j['entries']),2)
  self.assertEqual(self.c.post('/agent/jobs/'+j['id'],headers=self.ah,json={'lease':'wrong','status':'completed'}).status_code,409)
  with app.db() as c:
   r=c.execute('SELECT secret FROM sports_docs WHERE user_id=? AND kind=\'playlist\'',(self.u,)).fetchone();self.assertNotIn('media.example',r['secret'])
 def post_agent_claim(self):return self.c.post('/agent/claim',headers=self.ah).json()['job']
 def test_old_agent_does_not_claim_extension(self):
  self.post('/tools/jobs',{'server_id':self.s['id'],'operation':'search'})
  self.c.post('/agent/heartbeat',headers=self.ah,json={'inventory':{**self.inv,'extensions':False}})
  self.assertIsNone(self.post_agent_claim())
 def test_movies_category_scan_import_flow(self):
  b=self.post('/movies/scan',{'server_id':self.s['id'],'destination_id':1,'urls':['https://example.com/movies.m3u']})
  j=self.post_agent_claim();self.assertEqual(j['kind'],'scan_categories')
  request={'batch_id':b['batch_id'],'categories':[{'name':'Action','enabled':True}]}
  self.assertEqual(self.c.post('/movies/import',headers=self.h,json=request).status_code,409)
  self.c.post('/agent/jobs/'+j['id'],headers=self.ah,json={'lease':j['lease'],'status':'completed','result':{'categories':[{'name':'Action','count':2}]}})
  self.post('/movies/import',request);j2=self.post_agent_claim();self.assertEqual(j2['kind'],'import_movies_fast');self.assertEqual(j2['options']['selected_total'],2)
 def test_tool_apply_requires_exact_owned_preview(self):
  req={'server_id':self.s['id'],'operation':'rename','ids':[1],'find':'Old','replace':'New'}
  p=self.post('/tools/jobs',req);j=self.post_agent_claim()
  self.c.post('/agent/jobs/'+j['id'],headers=self.ah,json={'lease':j['lease'],'status':'completed','result':{'preview_token':'test-token','total':1}})
  self.assertEqual(self.c.post('/tools/jobs',headers=self.h,json={**req,'apply':True,'preview_job_id':p['id'],'replace':'Different'}).status_code,409)
  self.post('/tools/jobs',{**req,'apply':True,'preview_job_id':p['id']});ap=self.post_agent_claim();self.assertEqual(ap['preview_token'],'test-token')
 def test_private_remote_source_rejected(self):
  r=self.c.post('/sports/playlists',headers=self.h,json={'name':'SSRF','url':'http://127.0.0.1/private'})
  self.assertEqual(r.status_code,400)
 def test_invalid_program_preserves_previous(self):
  data={'day':'2026-09-23','text':'[{"time":"20:00","league":"A","home":"B","away":"C","channels":[]}]'}
  self.post('/sports/program',data)
  self.assertEqual(self.c.post('/sports/program',headers=self.h,json={**data,'text':'[]'}).status_code,400)
  self.assertEqual(len(self.c.get('/sports/program/2026-09-23',headers=self.h).json()['games']),1)
class Pure(unittest.TestCase):
 def test_roundtrip_and_match(self):
  es=read_m3u(M3U);self.assertEqual(es[0]['group'],'Esportes, BR');self.assertEqual(len(read_m3u(m3u(es))),2)
  gs=parse_games('[{"time":"20:00","league":"A","home":"B","away":"C","channels":["SporTV"]}]','2026-09-23')
  out,missing=generate(gs,es,[],{'max_channels':1,'quality':'HD','leagues':[''],'teams':['']});self.assertEqual(out[0]['url'],es[1]['url']);self.assertFalse(missing)
  self.assertNotEqual(gs[0]['id'],parse_games('[{"time":"20:00","league":"A","home":"B Feminino","away":"C","channels":[]}]','2026-09-23')[0]['id'])
 def test_domain_matches_host_only(self):
  self.assertEqual(domain_change('https://old.test/u/p/one.ts?x=old.test','old.test','https://new.test:8443'),'https://new.test:8443/u/p/one.ts?x=old.test')
  self.assertEqual(domain_change('https://other.test/old.test','old.test','new.test'),'https://other.test/old.test')
  self.assertIsNone(domain_change('https://old.test/one','old.test',''))
if __name__=='__main__':unittest.main()
