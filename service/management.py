"""Administração WEBSTREAM e checkout Mercado Pago com confirmação no provedor."""
import hashlib,hmac,json,re,sqlite3,os,smtplib,ssl
from email.message import EmailMessage
from decimal import Decimal,InvalidOperation
from urllib.parse import urlparse
from fastapi import Depends,HTTPException,Request
from pydantic import BaseModel,Field
import httpx

class Gateway(BaseModel):
 enabled:bool=False
 access_token:str=Field(default='',max_length=400)
 webhook_secret:str=Field(default='',max_length=400)
 account_id:str=Field(default='',max_length=80)
 public_url:str=Field(default='',max_length=300)
 return_url:str=Field(default='',max_length=300)
class MailConfig(BaseModel):
 enabled:bool=False
 host:str=Field(min_length=1,max_length=200)
 port:int=Field(default=587,ge=1,le=65535)
 username:str=Field(default='',max_length=200)
 password:str=Field(default='',max_length=500)
 sender:str=Field(min_length=3,max_length=200)
 security:str=Field(default='starttls',pattern=r'^(starttls|ssl)$')
class NewClient(BaseModel):
 name:str=Field(min_length=2,max_length=80);email:str=Field(min_length=5,max_length=160)
 password:str=Field(min_length=12,max_length=128)
class Password(BaseModel):password:str=Field(min_length=12,max_length=128)
class Key(BaseModel):api_key:str=Field(min_length=1,max_length=500)
SCHEMA='''CREATE TABLE IF NOT EXISTS provider_settings(name TEXT PRIMARY KEY,secret TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payment_attempts(invoice_id TEXT PRIMARY KEY,state TEXT NOT NULL,updated INTEGER NOT NULL,error TEXT NOT NULL DEFAULT '',preference_id TEXT);
CREATE TABLE IF NOT EXISTS admin_audit(id TEXT PRIMARY KEY,actor TEXT NOT NULL,action TEXT NOT NULL,target TEXT NOT NULL,created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS financial_holds(invoice_id TEXT PRIMARY KEY,user_id TEXT NOT NULL,reason TEXT NOT NULL,created INTEGER NOT NULL);
'''
def request_mp(token,method,path,**kwargs):
 try:
  with httpx.Client(timeout=25,follow_redirects=False,trust_env=False) as c:
   r=c.request(method,'https://api.mercadopago.com'+path,headers={'Authorization':'Bearer '+token},**kwargs);r.raise_for_status();return r.json()
 except Exception:raise HTTPException(502,'Mercado Pago indisponível ou credenciais rejeitadas. Confira a configuração no ADM.')
def install(a):
 with a.db() as c:c.executescript(SCHEMA)
 def read(c,name):
  r=c.execute('SELECT secret FROM provider_settings WHERE name=?',(name,)).fetchone()
  return json.loads(a.crypt.decrypt(r['secret'].encode())) if r else {}
 def write(c,name,value):c.execute('INSERT INTO provider_settings VALUES(?,?) ON CONFLICT(name) DO UPDATE SET secret=excluded.secret',(name,a.crypt.encrypt(a.pack(value).encode()).decode()))
 def audit(c,u,action,target):c.execute('INSERT INTO admin_audit VALUES(?,?,?,?,?)',(a.uid(),u,action,target,a.now()))
 a.provider_read=read
 @a.app.get('/admin/mail')
 def mail_config(u=Depends(a.admin)):
  with a.db() as c:cfg=read(c,'smtp')
  return {**{k:v for k,v in cfg.items() if k!='password'},'password_configured':bool(cfg.get('password'))}
 @a.app.post('/admin/mail')
 def set_mail(v:MailConfig,u=Depends(a.admin)):
  cfg=v.model_dump()
  if any('\r' in cfg[k] or '\n' in cfg[k] for k in ('host','sender','username')) or '@' not in cfg['sender']:raise HTTPException(400,'Remetente ou servidor inválido.')
  with a.db() as c:
   cfg['password']=cfg['password'] or read(c,'smtp').get('password','');write(c,'smtp',cfg);audit(c,u['id'],'smtp.updated','global')
  return {'ok':True}
 previous_send=a.send_notices
 def send_notices():
  with a.db() as c:cfg=read(c,'smtp')
  if not cfg:
   if os.environ.get('SMTP_HOST'):previous_send()
   return
  if not cfg.get('enabled'):return
  with a.db() as c:rows=c.execute("SELECT n.id,u.email,u.name,i.amount_cents,i.payment_url FROM notices n JOIN users u ON u.id=n.user_id JOIN invoices i ON i.id=n.invoice_id WHERE n.sent=0 AND i.payment_url IS NOT NULL AND i.status='pending' LIMIT 20").fetchall()
  for row in rows:
   try:
    msg=EmailMessage();msg['From']=cfg['sender'];msg['To']=row['email'];msg['Subject']='WEBSTREAM — sua cobrança está disponível'
    msg.set_content(f"Olá, {row['name']}.\nSua cobrança de R$ {row['amount_cents']/100:.2f}:\n{row['payment_url']}\nO acesso é reativado após a confirmação do pagamento.")
    transport=smtplib.SMTP_SSL if cfg['security']=='ssl' else smtplib.SMTP
    with transport(cfg['host'],cfg['port'],timeout=20,**({'context':ssl.create_default_context()} if cfg['security']=='ssl' else {})) as smtp:
     if cfg['security']=='starttls':smtp.starttls(context=ssl.create_default_context())
     if cfg['username']:smtp.login(cfg['username'],cfg['password'])
     smtp.send_message(msg)
    with a.db() as c:c.execute('UPDATE notices SET sent=? WHERE id=?',(a.now(),row['id']))
   except Exception:
    with a.db() as c:audit(c,'worker','email.delivery_failed',row['id'])
 a.send_notices=send_notices
 @a.app.get('/admin/overview')
 def overview(u=Depends(a.admin)):
  with a.db() as c:
   return {'clients':c.execute("SELECT count(*) FROM users WHERE role='client'").fetchone()[0],'active':c.execute("SELECT count(*) FROM users WHERE role='client' AND blocked=0 AND expires>?",(a.now(),)).fetchone()[0],'paid_cents':c.execute("SELECT coalesce(sum(amount_cents),0) FROM invoices WHERE status='paid'").fetchone()[0],'pending':c.execute("SELECT count(*) FROM invoices WHERE status='pending'").fetchone()[0],'servers':c.execute('SELECT count(*) FROM servers').fetchone()[0],'media_pending':c.execute("SELECT count(*) FROM media_jobs WHERE status IN ('queued','running')").fetchone()[0],'version':'0.4.0','name':'WEBSTREAM'}
 @a.app.get('/admin/gateways')
 def gateways(u=Depends(a.admin)):
  with a.db() as c:
   result={}
   for name in ('mercadopago','paggpay'):
    v=read(c,name);result[name]={k:v.get(k,'') for k in ('enabled','account_id','public_url','return_url')};result[name]['configured']=bool(v.get('access_token'));result[name]['webhook_configured']=bool(v.get('webhook_secret'));result[name]['available']=name=='mercadopago'
   result['tmdb']={'configured':bool(read(c,'tmdb').get('api_key'))}
  return result
 @a.app.post('/admin/gateways/{name}')
 def gateway_save(name:str,v:Gateway,u=Depends(a.admin)):
  if name not in ('mercadopago','paggpay'):raise HTTPException(404,'Provedor inválido.')
  if name=='paggpay' and v.enabled:raise HTTPException(409,'Integração aguardando documentação oficial da Paggpay. Não está habilitada para cobrar.')
  with a.db() as c:
   old=read(c,name);cfg=v.model_dump()
   for key in ('access_token','webhook_secret'):cfg[key]=cfg[key].strip() or old.get(key,'')
   if cfg['enabled']:
    if not all(cfg[k] for k in ('access_token','webhook_secret','account_id','public_url','return_url')):raise HTTPException(400,'Preencha credenciais, ID da conta e URLs HTTPS.')
    for key in ('public_url','return_url'):
     url=urlparse(cfg[key])
     if url.scheme!='https' or not url.hostname or url.username or url.query or url.fragment:raise HTTPException(400,'Use uma URL HTTPS pública sem credenciais ou parâmetros.')
   write(c,name,cfg);audit(c,u['id'],'gateway.updated',name)
  return {'ok':True}
 @a.app.post('/admin/gateways/mercadopago/test')
 def test_gateway(u=Depends(a.admin)):
  with a.db() as c:cfg=read(c,'mercadopago')
  if not cfg.get('access_token'):raise HTTPException(400,'Cadastre o Access Token.')
  data=request_mp(cfg['access_token'],'GET','/users/me')
  if str(data.get('id'))!=cfg.get('account_id'):raise HTTPException(400,'O ID da conta não corresponde ao Access Token.')
  return {'ok':True,'account_id':str(data['id'])}
 @a.app.post('/admin/tmdb')
 def tmdb_config(v:Key,u=Depends(a.admin)):
  with a.db() as c:write(c,'tmdb',{'api_key':v.api_key.strip()});audit(c,u['id'],'tmdb.updated','global')
  return {'ok':True}
 @a.app.get('/studio/movies')
 def movies(q:str,u=Depends(a.active)):
  if len(q)<2 or len(q)>100:raise HTTPException(400,'Pesquise de 2 a 100 caracteres.')
  with a.db() as c:key=read(c,'tmdb').get('api_key')
  if not key:raise HTTPException(409,'O administrador ainda não configurou o TMDB.')
  try:
   with httpx.Client(timeout=20,trust_env=False,follow_redirects=False) as client:
    r=client.get('https://api.themoviedb.org/3/search/movie',params={'api_key':key,'query':q,'language':'pt-BR','include_adult':'false'});r.raise_for_status();items=r.json().get('results',[])[:20]
   return [{k:x.get(k) for k in ('id','title','overview','release_date','vote_average','poster_path','backdrop_path')} for x in items]
  except Exception:raise HTTPException(502,'Não foi possível consultar o TMDB.')
 @a.app.get('/admin/invoices')
 def invoices(u=Depends(a.admin)):
  with a.db() as c:return [dict(r) for r in c.execute('SELECT i.*,u.name,u.email FROM invoices i JOIN users u ON u.id=i.user_id ORDER BY i.created DESC LIMIT 500')]
 @a.app.post('/admin/invoices/{id}/cancel')
 def cancel(id:str,u=Depends(a.admin)):
  with a.db() as c:
   row=c.execute('SELECT * FROM invoices WHERE id=?',(id,)).fetchone()
   if not row:raise HTTPException(404,'Cobrança não encontrada.')
   if row['payment_url']:raise HTTPException(409,'Cobrança já emitida no provedor. Cancele no Mercado Pago antes de reconciliar; o link pode estar em uso.')
   if row['status']!='pending':raise HTTPException(409,'Cobrança não está pendente.')
   c.execute("UPDATE invoices SET status='cancelled' WHERE id=?",(id,));audit(c,u['id'],'invoice.cancelled',id)
  return {'ok':True}
 @a.app.get('/admin/audit')
 def audits(u=Depends(a.admin)):
  with a.db() as c:return [dict(r) for r in c.execute('SELECT * FROM admin_audit ORDER BY created DESC LIMIT 200')]
 @a.app.get('/admin/servers')
 def servers(u=Depends(a.admin)):
  with a.db() as c:return [dict(r) for r in c.execute('SELECT s.id,s.name,s.heartbeat,u.email FROM servers s JOIN users u ON u.id=s.user_id ORDER BY s.heartbeat DESC')]
 @a.app.get('/admin/plans')
 def plans(u=Depends(a.admin)):
  with a.db() as c:return [dict(r) for r in c.execute('SELECT * FROM plans ORDER BY price_cents')]
 @a.app.post('/admin/plans/{id}/availability')
 def availability(id:str,enabled:bool,u=Depends(a.admin)):
  with a.db() as c:c.execute('UPDATE plans SET active=? WHERE id=?',(int(enabled),id));audit(c,u['id'],'plan.availability',id)
  return {'ok':True}
 @a.app.post('/admin/client-create')
 def create(v:NewClient,u=Depends(a.admin)):
  if '@' not in v.email:raise HTTPException(400,'E-mail inválido.')
  id=a.uid()
  try:
   with a.db() as c:c.execute('INSERT INTO users(id,name,email,password,referral_code,created) VALUES(?,?,?,?,?,?)',(id,v.name,v.email.strip().lower(),a.pwd(v.password),a.uid()[:10],a.now()));audit(c,u['id'],'client.created',id)
  except sqlite3.IntegrityError:raise HTTPException(409,'E-mail já cadastrado.')
  return {'id':id}
 @a.app.post('/admin/clients/{id}/password')
 def password(id:str,v:Password,u=Depends(a.admin)):
  with a.db() as c:
   changed=c.execute("UPDATE users SET password=? WHERE id=? AND role='client'",(a.pwd(v.password),id))
   if not changed.rowcount:raise HTTPException(404,'Cliente não encontrado.')
   c.execute('DELETE FROM sessions WHERE user_id=?',(id,));audit(c,u['id'],'client.password_reset',id)
  return {'ok':True}
 @a.app.post('/admin/clients/{id}/revoke-sessions')
 def revoke(id:str,u=Depends(a.admin)):
  with a.db() as c:c.execute('DELETE FROM sessions WHERE user_id=?',(id,));audit(c,u['id'],'sessions.revoked',id)
  return {'ok':True}
 def checkout(id,owner=None):
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE');i=c.execute('SELECT i.*,u.email FROM invoices i JOIN users u ON u.id=i.user_id WHERE i.id=?',(id,)).fetchone()
   if not i or (owner and i['user_id']!=owner):raise HTTPException(404,'Cobrança não encontrada.')
   if i['status']!='pending':raise HTTPException(409,'Cobrança não está pendente.')
   if i['payment_url']:return {'payment_url':i['payment_url']}
   cfg=read(c,'mercadopago')
   if not cfg.get('enabled'):raise HTTPException(409,'Mercado Pago ainda não habilitado pelo administrador.')
   attempt=c.execute('SELECT * FROM payment_attempts WHERE invoice_id=?',(id,)).fetchone()
   if attempt and attempt['state']=='creating' and attempt['updated']>a.now()-120:raise HTTPException(409,'Cobrança sendo criada. Aguarde alguns segundos.')
   c.execute("INSERT INTO payment_attempts(invoice_id,state,updated) VALUES(?,'creating',?) ON CONFLICT(invoice_id) DO UPDATE SET state='creating',updated=excluded.updated",(id,a.now()))
  try:
   body={'items':[{'id':id,'title':'Assinatura WEBSTREAM','quantity':1,'currency_id':'BRL','unit_price':i['amount_cents']/100}],'payer':{'email':i['email']},'external_reference':id,'notification_url':cfg['public_url'].rstrip('/')+'/payments/mercadopago/webhook','back_urls':{k:cfg['return_url'] for k in ('success','pending','failure')}}
   data=request_mp(cfg['access_token'],'POST','/checkout/preferences',json=body)
   link=data.get('init_point','');host=urlparse(link).hostname or ''
   if not link.startswith('https://') or not any(host==domain or host.endswith('.'+domain) for domain in ('mercadopago.com.br','mercadopago.com')):raise HTTPException(502,'Resposta de checkout inválida.')
   with a.db() as c:c.execute("UPDATE invoices SET payment_url=? WHERE id=? AND status='pending'",(link,id));c.execute("UPDATE payment_attempts SET state='ready',updated=?,preference_id=?,error='' WHERE invoice_id=?",(a.now(),str(data['id']),id))
   return {'payment_url':link}
  except Exception:
   with a.db() as c:c.execute("UPDATE payment_attempts SET state='failed',updated=?,error='Falha na emissão. Verifique credenciais e conexão.' WHERE invoice_id=?",(a.now(),id))
   raise
 @a.app.post('/invoices/{id}/checkout')
 def checkout_user(id:str,u=Depends(a.user)):return checkout(id,u['id'])
 def confirm(payment_id):
  if not re.fullmatch('[0-9]{1,30}',payment_id):raise HTTPException(400,'Pagamento inválido.')
  with a.db() as c:cfg=read(c,'mercadopago')
  if not cfg.get('access_token'):raise HTTPException(503,'Provedor não configurado.')
  p=request_mp(cfg['access_token'],'GET','/v1/payments/'+payment_id)
  if str(p.get('collector_id'))!=cfg.get('account_id') or str(p.get('id'))!=payment_id:raise HTTPException(400,'Pagamento de outra conta.')
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE');i=c.execute('SELECT * FROM invoices WHERE id=?',(str(p.get('external_reference','')),)).fetchone()
   if not i:raise HTTPException(404,'Referência de cobrança desconhecida.')
   try:amount=Decimal(str(p['transaction_amount']))*100
   except (KeyError,InvalidOperation):raise HTTPException(400,'Valor inválido.')
   if p.get('currency_id')!='BRL' or amount!=i['amount_cents']:raise HTTPException(400,'Valor ou moeda divergente.')
   status=p.get('status');paid_id='mercadopago:'+payment_id
   if status=='approved':
    if Decimal(str(p.get('transaction_amount_refunded',0)))>0:return {'ok':True,'status':'refund_pending_review'}
    if i['status']=='paid' and i['provider_id']!=paid_id:raise HTTPException(409,'Cobrança já paga por outra transação.')
    a.settle(c,i,paid_id)
   elif status in ('refunded','charged_back') and i['provider_id']==paid_id:
    # Bloqueio financeiro é separado do bloqueio manual e não desconta dias de outras compras.
    c.execute('INSERT OR IGNORE INTO financial_holds VALUES(?,?,?,?)',(i['id'],i['user_id'],status,a.now()))
    c.execute('UPDATE invoices SET status=? WHERE id=?',(status,i['id']))
   audit(c,'mercadopago','payment.'+str(status),i['id'])
  return {'ok':True,'status':status}
 @a.app.post('/payments/mercadopago/webhook')
 def webhook(req:Request):
  data_id=req.query_params.get('data.id','').lower();request_id=req.headers.get('x-request-id','')
  values=dict(part.strip().split('=',1) for part in req.headers.get('x-signature','').split(',') if '=' in part)
  stamp=values.get('ts','');sig=values.get('v1','')
  with a.db() as c:cfg=read(c,'mercadopago')
  secret=cfg.get('webhook_secret','')
  # Assinatura identifica ID, request e timestamp; o status é sempre consultado no provedor.
  manifest=f'id:{data_id};request-id:{request_id};ts:{stamp};'
  expected=hmac.new(secret.encode(),manifest.encode(),hashlib.sha256).hexdigest()
  if not secret or not data_id or not request_id or not stamp.isdigit() or not hmac.compare_digest(sig,expected):raise HTTPException(401,'Assinatura inválida.')
  return confirm(data_id)
 @a.app.post('/admin/payments/reconcile/{id}')
 def reconcile(id:str,u=Depends(a.admin)):return confirm(id)
 @a.app.get('/admin/financial-holds')
 def holds(u=Depends(a.admin)):
  with a.db() as c:return [dict(r) for r in c.execute('SELECT * FROM financial_holds')]
 @a.app.post('/admin/financial-holds/{id}/release')
 def release(id:str,u=Depends(a.admin)):
  with a.db() as c:c.execute('DELETE FROM financial_holds WHERE invoice_id=?',(id,));audit(c,u['id'],'financial_hold.released',id)
  return {'ok':True}
 def tick():
  with a.db() as c:
   cfg=read(c,'mercadopago')
   if not cfg.get('enabled'):return
   rows=c.execute("SELECT i.id FROM invoices i LEFT JOIN payment_attempts p ON p.invoice_id=i.id WHERE i.status='pending' AND i.payment_url IS NULL AND (p.updated IS NULL OR p.updated<?) ORDER BY i.created LIMIT 10",(a.now()-300,)).fetchall()
  for row in rows:
   try:checkout(row['id'])
   except Exception:pass
 a.payment_confirm=confirm
 return tick
