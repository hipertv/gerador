import io,json,unittest,tempfile,subprocess,hashlib,hmac
from pathlib import Path
from unittest.mock import patch
import test_core,test_extensions,app
from fastapi.testclient import TestClient
from studio import Document,Scene,TemplateRequest,make_template
from studio_render import render
from standings import normalize,make_document
from PIL import Image

class Webstream(unittest.TestCase):
 def setUp(self):
  case=test_extensions.Modules();case.setUp();self.c=case.c;self.h=case.h;self.admin=case.u
  self.id=app.uid()
  with app.db() as c:c.execute('INSERT INTO users(id,name,email,password,role,referral_code,created,expires) VALUES(?,?,?,?,?,?,?,?)',(self.id,'Client',self.id+'@example.test',app.pwd('test-password-long'),'client',self.id,app.now(),app.now()+86400))
  self.client=TestClient(app.app,headers={'Origin':'http://testserver'})
  login=self.client.post('/auth/login',json={'email':self.id+'@example.test','password':'test-password-long'})
  self.ch={'Authorization':'Bearer '+login.json()['token']}
 def post(self,path,body,client=False):
  r=(self.client if client else self.c).post(path,headers=self.ch if client else self.h,json=body);self.assertEqual(r.status_code,200,r.text);return r.json()
 def image(self,client=False,shared=False):
  b=io.BytesIO();Image.new('RGB',(80,80),'red').save(b,'PNG')
  return (self.client if client else self.c).post('/studio/assets?kind=image&shared='+str(shared).lower(),headers=self.ch if client else self.h,content=b.getvalue())
 def test_private_shared_assets_revision_and_preview(self):
  image=self.image();self.assertEqual(image.status_code,200,image.text);aid=image.json()['id']
  self.assertEqual(self.client.get('/studio/assets/'+aid,headers=self.ch).status_code,404)
  self.assertEqual(self.image(client=True,shared=True).status_code,403)
  self.post('/admin/studio/assets/'+aid+'/sharing?shared=true',{})
  doc=make_template(TemplateRequest(category='custom')).model_dump();doc['logo']=aid;doc['video']=False
  saved=self.post('/studio/documents/new',{'document':doc},True)
  self.assertEqual(self.c.get('/studio/documents/'+saved['id'],headers=self.h).status_code,404)
  self.assertEqual(self.client.post('/studio/documents/'+saved['id'],headers=self.ch,json={'document':doc,'revision':0}).status_code,409)
  self.assertEqual(self.c.post('/admin/studio/assets/'+aid+'/sharing?shared=false',headers=self.h).status_code,409)
  preview=self.client.post('/studio/preview',headers=self.ch,json={'document':doc});self.assertEqual(preview.status_code,200,preview.text[:100] if preview.status_code!=200 else '')
  self.assertEqual(Image.open(io.BytesIO(preview.content)).size,(486,864))
  job=self.post('/studio/export/'+saved['id'],{},True)
  app.media_tick()
  with app.db() as c:r=c.execute('SELECT * FROM media_jobs WHERE id=?',(job['id'],)).fetchone()
  self.assertEqual(r['status'],'completed',dict(r))
  self.assertEqual(self.c.get('/media/jobs/'+job['id']+'/file/pacote.zip',headers=self.h).status_code,404)
 def test_standings_pagination_and_missing_coverage(self):
  rows=[{'rank':i+1,'team':{'id':i,'name':'Equipe '+str(i)},'points':30-i,'all':{'played':12,'win':8,'draw':2,'lose':2},'goalsDiff':10-i} for i in range(20)]
  groups=normalize({'response':[{'league':{'id':71,'standings':[rows]}}]},71)
  doc=make_document(groups,71,2026,0,'Minha marca');self.assertEqual(len(doc.scenes),2)
  self.assertTrue(any(x.text=='Equipe 19' for x in doc.scenes[1].layers))
  from football_media import ProviderError
  with self.assertRaises(ProviderError):normalize({'response':[]},71)
  self.assertEqual(self.client.post('/studio/standings',headers=self.ch,json={'league':999,'season':2026}).status_code,400)
 def configure(self):
  self.post('/admin/gateways/mercadopago',{'enabled':True,'access_token':'test-token','webhook_secret':'test-webhook','account_id':'123','public_url':'https://api.example.test','return_url':'https://panel.example.test'})
  p=self.post('/admin/plans',{'name':'Plano teste','price_cents':4990,'days':30,'server_limit':1})
  p=self.c.get('/plans',headers=self.h).json()[-1]
  return self.post('/invoices',{'plan_id':p['id']},True)['id']
 def test_verified_payment_checkout_idempotency_and_hold(self):
  inv=self.configure()
  with patch('management.request_mp',return_value={'id':'preference','init_point':'https://www.mercadopago.com/checkout/test'}) as provider:
   self.post('/invoices/'+inv+'/checkout',{},True);self.post('/invoices/'+inv+'/checkout',{},True);self.assertEqual(provider.call_count,1)
  payment={'id':555,'collector_id':123,'external_reference':inv,'transaction_amount':49.90,'currency_id':'BRL','status':'approved'}
  with patch('management.request_mp',return_value=payment):
   app.payment_confirm('555')
   with app.db() as c:first=c.execute('SELECT expires FROM users WHERE id=?',(self.id,)).fetchone()[0]
   app.payment_confirm('555')
   with app.db() as c:self.assertEqual(c.execute('SELECT expires FROM users WHERE id=?',(self.id,)).fetchone()[0],first)
  with patch('management.request_mp',return_value={**payment,'collector_id':999}):
   self.assertEqual(self.c.post('/admin/payments/reconcile/555',headers=self.h).status_code,400)
  with patch('management.request_mp',return_value={**payment,'status':'charged_back'}):app.payment_confirm('555')
  self.assertEqual(self.client.get('/studio/assets',headers=self.ch).status_code,402)
  cfg=self.c.get('/admin/gateways',headers=self.h).text;self.assertNotIn('test-token',cfg);self.assertNotIn('test-webhook',cfg)
  self.assertEqual(self.client.get('/admin/gateways',headers=self.ch).status_code,403)
 def test_webhook_signature_and_paggpay_block(self):
  self.configure()
  self.assertEqual(self.c.post('/payments/mercadopago/webhook?data.id=123').status_code,401)
  self.assertEqual(self.c.post('/admin/gateways/paggpay',headers=self.h,json={'enabled':True}).status_code,409)
  stamp=str(app.now());sig=hmac.new(b'test-webhook',f'id:123;request-id:req;ts:{stamp};'.encode(),hashlib.sha256).hexdigest()
  with patch('management.request_mp',return_value={'id':123,'collector_id':999}) as provider:
   r=self.c.post('/payments/mercadopago/webhook?data.id=123',headers={'x-request-id':'req','x-signature':f'ts={stamp},v1={sig}'})
   self.assertEqual(r.status_code,400);provider.assert_called_once()
 def test_mail_admin_only_and_delivery(self):
  inv=self.configure()
  cfg={'enabled':True,'host':'smtp.example.test','port':587,'username':'mail-user','password':'mail-secret','sender':'billing@example.test','security':'starttls'}
  self.post('/admin/mail',cfg)
  self.assertNotIn('mail-secret',self.c.get('/admin/mail',headers=self.h).text)
  self.assertEqual(self.client.get('/admin/mail',headers=self.ch).status_code,403)
  with app.db() as c:
   c.execute("UPDATE invoices SET payment_url='https://www.mercadopago.com/pay/test' WHERE id=?",(inv,))
   c.execute('INSERT INTO notices(id,user_id,invoice_id,kind) VALUES(?,?,?,?)',(app.uid(),self.id,inv,'renewal'))
  with patch('management.smtplib.SMTP') as transport:
   app.send_notices();self.assertTrue(transport.return_value.__enter__.return_value.send_message.called)
  with app.db() as c:self.assertGreater(c.execute('SELECT sent FROM notices WHERE invoice_id=?',(inv,)).fetchone()[0],0)
 def test_football_badge_layers_and_layouts(self):
  from studio_render import compose
  games=[{'home':'Equipe Azul','away':'Equipe Verde','home_id':1,'away_id':2,'league':'Liga de demonstração','time':'20:00','channels':['Canal teste']} for _ in range(8)]
  for layout,pages in [('cards',2),('list',1),('duel',8)]:
   doc=make_template(TemplateRequest(category='football',layout=layout),games)
   self.assertEqual(len(doc.scenes),pages)
   badges=[l for l in doc.scenes[0].layers if l.kind=='badge'];self.assertEqual({l.team_id for l in badges},{1,2})
   with tempfile.TemporaryDirectory() as temp,patch('studio_render.team_badge',return_value=Image.new('RGBA',(100,100),'red')) as fetch:
    im=compose(doc,0,{'__cache__':Path(temp)})
    self.assertEqual(fetch.call_count,2)
    badge=badges[0];x=int((badge.x+badge.w/2)*im.width/100);y=int((badge.y+badge.h/2)*im.height/100)
    self.assertEqual(im.getpixel((x,y))[:3],(255,0,0))
 def test_external_helpers_reject_client_and_hide_process_secrets(self):
  self.assertEqual(self.client.get('/admin/bot',headers=self.ch).status_code,403)
  self.assertEqual(self.client.get('/admin/remote-media',headers=self.ch).status_code,403)
  with patch('bot_admin.subprocess.run',return_value=subprocess.CompletedProcess([],1,'not-json','SECRET-DO-NOT-RETURN')):
   r=self.c.get('/admin/bot',headers=self.h)
   self.assertEqual(r.status_code,502)
   self.assertNotIn('SECRET-DO-NOT-RETURN',r.text)
  with patch('bot_admin.subprocess.run',side_effect=FileNotFoundError()):
   self.assertEqual(self.c.get('/admin/bot',headers=self.h).status_code,503)
 def test_video_intro_audio_and_logo(self):
  import imageio_ffmpeg
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);exe=imageio_ffmpeg.get_ffmpeg_exe();intro=p/'intro.mp4';audio=p/'audio.wav';logo=p/'logo.png'
   Image.new('RGBA',(80,80),'red').save(logo)
   subprocess.run([exe,'-y','-v','error','-f','lavfi','-i','color=c=blue:s=320x320:r=25','-t','2','-c:v','libx264','-threads','1',str(intro)],check=True)
   subprocess.run([exe,'-y','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=44100','-t','2',str(audio)],check=True)
   ids=['a'*32,'b'*32,'c'*32];doc=Document(format='square',intro=ids[0],intro_duration=2,audio=ids[1],logo=ids[2],scenes=[Scene(duration=2)])
   files=render(doc.model_dump(),p/'out',dict(zip(ids,[intro,audio,logo])));self.assertIn('video-01.mp4',files)
   reader=imageio_ffmpeg.read_frames(str(p/'out/video-01.mp4'));meta=next(reader);reader.close();self.assertGreaterEqual(meta['duration'],3.9);self.assertEqual(meta['size'],(1080,1080));self.assertTrue(meta.get('audio_codec'),meta)
if __name__=='__main__':unittest.main()
