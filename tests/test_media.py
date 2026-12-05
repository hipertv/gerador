import unittest,json,tempfile,subprocess
from pathlib import Path
from unittest.mock import patch
import test_core
import test_extensions
import app
from football_media import LEAGUES,normalize,ProviderError
from media_render import render
from media_api import MediaConfig

def fixture(lid=71,id=10):return {'fixture':{'id':id,'date':'2026-09-23T22:00:00+00:00','status':{'short':'NS'}},'league':{'id':lid},'teams':{'home':{'id':1,'name':'Time da Casa'},'away':{'id':2,'name':'Time Visitante'}}}
class Media(unittest.TestCase):
 def test_provider_admin_only_and_shared_with_clients(self):
  from fastapi.testclient import TestClient
  admin=test_extensions.Modules();admin.setUp()
  key='admin-only-secret-test'
  admin.post('/admin/media/provider',{'api_key':key})
  client=TestClient(app.app);id=app.uid()
  with app.db() as c:
   c.execute('INSERT INTO users(id,name,email,password,role,referral_code,created,expires) VALUES(?,?,?,?,?,?,?,?)',(id,'Client',id+'@example.test',app.pwd('test-password-long'),'client',id,app.now(),app.now()+86400))
  token=client.post('/auth/login',json={'email':id+'@example.test','password':'test-password-long'}).json()['token']
  h={'Authorization':'Bearer '+token}
  self.assertEqual(client.get('/admin/media/provider',headers=h).status_code,403)
  self.assertEqual(client.post('/admin/media/provider',headers=h,json={'api_key':'changed'}).status_code,403)
  self.assertEqual(client.post('/media/config',headers=h,json={'api_key':'changed'}).status_code,403)
  self.assertEqual(client.post('/media/config',headers=h,json={'brand':'Client brand','auto_sync':False}).status_code,200)
  cfg=client.get('/media/config',headers=h);self.assertTrue(cfg.json()['configured']);self.assertNotIn(key,cfg.text);self.assertNotIn('api_key',cfg.json())
  games=normalize({'response':[fixture()]},'2026-09-23','America/Sao_Paulo',[71])
  with patch('media_api.fetch_games',return_value=(games,'99')) as fetch:
   response=client.post('/media/sync',headers=h,json={'day':'2026-09-23'})
   self.assertEqual(response.status_code,200,response.text)
   self.assertEqual(fetch.call_args.args[0],key);self.assertNotIn(key,response.text)
  job=client.post('/media/generate',headers=h,json={'day':'2026-09-23','fixture_ids':[10]}).json()
  with app.db() as c:
   row=c.execute('SELECT secret FROM media_jobs WHERE id=?',(job['id'],)).fetchone()
   self.assertNotIn(key,app.crypt.decrypt(row['secret'].encode()).decode())
   for row in c.execute('SELECT secret FROM sports_docs WHERE user_id=?',(id,)):
    self.assertNotIn(key,app.crypt.decrypt(row['secret'].encode()).decode())
   stored=c.execute('SELECT secret FROM media_provider WHERE id=1').fetchone()['secret'];self.assertNotIn(key,stored)
   c.execute('DELETE FROM media_jobs WHERE id=?',(job['id'],))
 def test_filter_exact_leagues_and_timezone(self):
  data={'response':[fixture(lid,i) for i,lid in enumerate(list(LEAGUES)+[999,45])],'errors':[]}
  games=normalize(data,'2026-09-23','America/Sao_Paulo',list(LEAGUES))
  self.assertEqual(len(games),16);self.assertEqual({g['league_id'] for g in games},set(LEAGUES));self.assertEqual(games[0]['time'],'19:00')
  self.assertEqual(normalize(data,'2026-09-24','America/Sao_Paulo',list(LEAGUES)),[])
 def test_api_errors_and_cancelled_matches(self):
  with self.assertRaises(ProviderError):normalize({'response':[],'errors':{'token':'bad'}},'2026-09-23','America/Sao_Paulo',[71])
  f=fixture();f['fixture']['status']['short']='PST'
  self.assertEqual(normalize({'response':[f]},'2026-09-23','America/Sao_Paulo',[71]),[])
 def test_render_png_and_playable_mp4(self):
  g=normalize({'response':[fixture()]},'2026-09-23','America/Sao_Paulo',[71]);cfg=MediaConfig(format='square',seconds_per_page=3,team_logos=False).model_dump()
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'output';files=render(g,cfg,'2026-09-23',out,Path(d)/'cache');self.assertIn('banner-001.png',files);self.assertIn('video-01.mp4',files)
   from PIL import Image
   with Image.open(out/'banner-001.png') as im:self.assertEqual(im.size,(1080,1080))
   import imageio_ffmpeg
   reader=imageio_ffmpeg.read_frames(str(out/'video-01.mp4'));meta=next(reader);self.assertEqual(meta['size'],(1080,1080));self.assertGreaterEqual(meta['duration'],2.9);reader.close()
 def test_config_key_not_returned_and_worker_output(self):
  case=test_extensions.Modules();case.setUp()
  conf=MediaConfig(api_key='dummy-test-key',video=False,team_logos=False,auto_sync=False).model_dump()
  case.post('/media/config',conf)
  self.assertNotIn('dummy-test-key',case.c.get('/media/config',headers=case.h).text)
  games=normalize({'response':[fixture()]},'2026-09-23','America/Sao_Paulo',[71])
  with patch('media_api.fetch_games',return_value=(games,'99')):case.post('/media/sync',{'day':'2026-09-23'})
  job=case.post('/media/generate',{'day':'2026-09-23','fixture_ids':[10]});app.media_tick()
  jobs=case.c.get('/media/jobs',headers=case.h).json();self.assertEqual(jobs[0]['status'],'completed');self.assertIn('pacote.zip',jobs[0]['result']['files'])
  self.assertEqual(case.c.get('/media/jobs/'+job['id']+'/file/pacote.zip',headers=case.h).status_code,200)
  from fastapi.testclient import TestClient
  self.assertEqual(TestClient(app.app).get('/media/jobs/'+job['id']+'/file/pacote.zip').status_code,401)
  self.assertEqual(case.c.post('/media/config',headers=case.h,json={**conf,'leagues':[999]}).status_code,400)
if __name__=='__main__':unittest.main()
