"""WEBSTREAM — API SaaS. Banco próprio; não usa o banco XUI para assinaturas."""
import hashlib,hmac,json,os,secrets,sqlite3,time,uuid,smtplib,ssl,re
from contextlib import contextmanager
from pathlib import Path
from email.message import EmailMessage
from urllib.parse import urlparse
from decimal import Decimal
import httpx
from cryptography.fernet import Fernet
from fastapi import FastAPI,HTTPException,Request,Depends,Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field

DATA=Path(os.environ.get('GESTOR_DATA','./data')); DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'gestor.sqlite3'
KEY=os.environ.get('GESTOR_ENCRYPTION_KEY')
if not KEY: raise RuntimeError('Configure GESTOR_ENCRYPTION_KEY antes de iniciar.')
crypt=Fernet(KEY.encode())
app=FastAPI(title='WEBSTREAM',version='0.4.2')
origins=[s.strip() for s in os.environ.get('GESTOR_ORIGINS','').split(',') if s.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=['GET','POST','DELETE'],allow_headers=['Authorization','Content-Type'])

@app.middleware('http')
async def cookie_origin_guard(req:Request,call_next):
 if req.method not in ('GET','HEAD','OPTIONS') and req.cookies.get('gestor_session') and not req.headers.get('authorization'):
  origin=req.headers.get('origin','')
  same=str(req.base_url).rstrip('/')
  if not origin or (origin not in origins and origin!=same):
   from fastapi.responses import JSONResponse
   return JSONResponse({'detail':'Origem do painel não autorizada. Configure GESTOR_ORIGINS.'},status_code=403)
 return await call_next(req)

def now():return int(time.time())
def uid():return uuid.uuid4().hex
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def pack(v):return json.dumps(v,ensure_ascii=False)
@contextmanager
def db():
 c=sqlite3.connect(DB,timeout=30);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
 try:yield c;c.commit()
 except: c.rollback();raise
 finally:c.close()
with db() as c:c.executescript(Path(__file__).with_name('schema.sql').read_text())

def pwd(value,salt=None):
 salt=salt or secrets.token_hex(16)
 return salt+':'+hashlib.scrypt(value.encode(),salt=salt.encode(),n=16384,r=8,p=1).hex()
def check(value,stored):return hmac.compare_digest(pwd(value,stored.split(':')[0]),stored)
def allowed(u):
 if u['role']=='admin':return True
 if u['blocked'] or u['expires']<=now():return False
 with db() as c:return not c.execute('SELECT 1 FROM financial_holds WHERE user_id=?',(u['id'],)).fetchone()
def user(req:Request):
 token=req.headers.get('authorization','').removeprefix('Bearer ') or req.cookies.get('gestor_session','')
 with db() as c:r=c.execute('SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expires>?',(digest(token),now())).fetchone()
 if not r:raise HTTPException(401,'Entre na sua conta.')
 return dict(r)
def active(u=Depends(user)):
 if not allowed(u):raise HTTPException(402,'Assinatura vencida ou acesso suspenso. Consulte as cobranças.')
 return u
def admin(u=Depends(user)):
 if u['role']!='admin':raise HTTPException(403,'Acesso administrativo necessário.')
 return u
def public_user(u):return {k:u[k] for k in ['id','name','email','role','plan_id','expires','blocked','referral_code','created']}
def owned(c,table,id,u):
 if table not in {'servers','sources','jobs','invoices'}:raise ValueError('table')
 r=c.execute(f'SELECT * FROM {table} WHERE id=? AND user_id=?',(id,u['id'])).fetchone()
 if not r:raise HTTPException(404,'Registro não encontrado.')
 return r

def enqueue(c,s,kind='import'):
 pending=c.execute("SELECT id FROM jobs WHERE source_id=? AND status IN ('queued','running')",(s['id'],)).fetchone()
 if pending:return pending['id']
 id=uid();c.execute('INSERT INTO jobs(id,user_id,server_id,source_id,kind,created) VALUES(?,?,?,?,?,?)',(id,s['user_id'],s['server_id'],s['id'],kind,now()))
 c.execute('UPDATE sources SET last_run=? WHERE id=?',(now(),s['id']));return id

class Login(BaseModel):
 email:str=Field(max_length=254);password:str=Field(min_length=1,max_length=200)
class Registration(Login):
 name:str=Field(min_length=2,max_length=150);referral:str=''
@app.get('/health')
def health():return {'status':'ok','version':'0.4.2'}
@app.post('/auth/register')
def register(v:Registration):
 if len(v.password)<12 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v.email):raise HTTPException(400,'Use e-mail válido e senha de pelo menos 12 caracteres.')
 with db() as c:
  ref=c.execute('SELECT id FROM users WHERE referral_code=?',(v.referral,)).fetchone() if v.referral else None
  if v.referral and not ref:raise HTTPException(400,'Código de indicação inválido.')
  try:c.execute('INSERT INTO users(id,name,email,password,referral_code,referrer,created) VALUES(?,?,?,?,?,?,?)',(uid(),v.name,v.email.lower().strip(),pwd(v.password),secrets.token_hex(5),ref['id'] if ref else None,now()))
  except sqlite3.IntegrityError:raise HTTPException(409,'Não foi possível cadastrar esse e-mail.')
 return {'ok':True}
@app.post('/auth/login')
def login(v:Login,req:Request,response:Response):
 email=v.email.lower().strip(); key=digest(email)
 with db() as c:
  r=c.execute('SELECT * FROM login_limits WHERE key=?',(key,)).fetchone()
  if r and r['window']>now()-900 and r['attempts']>=10:raise HTTPException(429,'Aguarde 15 minutos para tentar novamente.')
  u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
  if not u or not check(v.password,u['password']):
   if not r or r['window']<now()-900:c.execute('INSERT OR REPLACE INTO login_limits VALUES(?,?,?)',(key,1,now()))
   else:c.execute('UPDATE login_limits SET attempts=attempts+1 WHERE key=?',(key,))
   c.commit();raise HTTPException(401,'E-mail ou senha incorretos.')
  c.execute('DELETE FROM login_limits WHERE key=?',(key,));token=secrets.token_urlsafe(40)
  lifetime=90*86400
  c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),u['id'],now()+lifetime))
  response.set_cookie('gestor_session',token,max_age=lifetime,httponly=True,secure=req.url.hostname not in ('localhost','127.0.0.1','testserver'),samesite='none' if req.url.hostname not in ('localhost','127.0.0.1','testserver') else 'lax',path='/')
  return {'token':token,'user':public_user(u)}
@app.post('/auth/logout')
def logout(req:Request,response:Response,u=Depends(user)):
 with db() as c:c.execute('DELETE FROM sessions WHERE token=?',(digest(req.headers.get('authorization','').removeprefix('Bearer ') or req.cookies.get('gestor_session','')),))
 response.delete_cookie('gestor_session',path='/')
 return {'ok':True}
@app.get('/me')
def me(u=Depends(user)):return {**public_user(u),'active':allowed(u)}
# ===== ATUALIZE - AVISOS / NOVIDADES =====

class ProductAnnouncement(BaseModel):
 title:str=Field(min_length=2,max_length=120)
 body:str=Field(min_length=2,max_length=1000)
 kind:str=Field(default='manual',max_length=50)
 category:str|None=Field(default=None,max_length=80)
 target_type:str=Field(default='all',max_length=20)
 target_id:str|None=Field(default=None,max_length=100)

def create_product_announcement(
 title,
 body,
 kind='manual',
 category=None,
 target_type='all',
 target_id=None
):
 if target_type not in ('all','plan','user'):
  raise ValueError('target_type invalido')

 announcement_id=uid()

 with db() as c:
  c.execute(
   "INSERT INTO product_announcements "
   "(id,title,body,kind,category,target_type,target_id,created,active) "
   "VALUES(?,?,?,?,?,?,?,?,1)",
   (
    announcement_id,
    str(title).strip(),
    str(body).strip(),
    str(kind).strip(),
    category,
    target_type,
    target_id,
    now()
   )
  )

 return announcement_id

def announcement_target(u):
 return (
  "(p.target_type='all' "
  "OR (p.target_type='user' AND p.target_id=?) "
  "OR (p.target_type='plan' AND p.target_id=?))",
  (u['id'],u.get('plan_id'))
 )

@app.get('/me/announcements')
def my_announcements(u=Depends(user)):
 condition,args=announcement_target(u)

 with db() as c:
  rows=c.execute(
   "SELECT p.id,p.title,p.body,p.kind,p.category,"
   "p.target_type,p.created,"
   "CASE WHEN r.announcement_id IS NULL THEN 0 ELSE 1 END AS read "
   "FROM product_announcements p "
   "LEFT JOIN product_announcement_reads r "
   "ON r.announcement_id=p.id AND r.user_id=? "
   "WHERE p.active=1 AND "+condition+" "
   "ORDER BY p.created DESC LIMIT 100",
   (u['id'],*args)
  ).fetchall()

 items=[dict(r) for r in rows]

 return {
  'items':items,
  'unread':sum(1 for r in items if not r['read'])
 }

@app.post('/me/announcements/{announcement_id}/read')
def read_announcement(announcement_id:str,u=Depends(user)):
 condition,args=announcement_target(u)

 with db() as c:
  found=c.execute(
   "SELECT p.id FROM product_announcements p "
   "WHERE p.id=? AND p.active=1 AND "+condition,
   (announcement_id,*args)
  ).fetchone()

  if not found:
   raise HTTPException(404,'Aviso não encontrado.')

  c.execute(
   "INSERT OR IGNORE INTO product_announcement_reads "
   "(announcement_id,user_id,read_at) VALUES(?,?,?)",
   (announcement_id,u['id'],now())
  )

 return {'ok':True}

@app.post('/me/announcements/read-all')
def read_all_announcements(u=Depends(user)):
 condition,args=announcement_target(u)

 with db() as c:
  rows=c.execute(
   "SELECT p.id FROM product_announcements p "
   "WHERE p.active=1 AND "+condition,
   args
  ).fetchall()

  timestamp=now()

  c.executemany(
   "INSERT OR IGNORE INTO product_announcement_reads "
   "(announcement_id,user_id,read_at) VALUES(?,?,?)",
   [(r['id'],u['id'],timestamp) for r in rows]
  )

 return {'ok':True}

@app.get('/admin/announcements')
def admin_announcements(u=Depends(admin)):
 with db() as c:
  rows=c.execute(
   "SELECT * FROM product_announcements "
   "ORDER BY created DESC LIMIT 200"
  ).fetchall()

 return [dict(r) for r in rows]

@app.post('/admin/announcements')
def admin_create_announcement(v:ProductAnnouncement,u=Depends(admin)):
 if v.target_type not in ('all','plan','user'):
  raise HTTPException(400,'Destino inválido.')

 if v.target_type!='all' and not v.target_id:
  raise HTTPException(400,'Informe o destino do aviso.')

 announcement_id=create_product_announcement(
  v.title,
  v.body,
  v.kind,
  v.category,
  v.target_type,
  v.target_id
 )

 return {'ok':True,'id':announcement_id}

@app.post('/admin/announcements/{announcement_id}/disable')
def admin_disable_announcement(announcement_id:str,u=Depends(admin)):
 with db() as c:
  cur=c.execute(
   "UPDATE product_announcements SET active=0 WHERE id=?",
   (announcement_id,)
  )

  if cur.rowcount==0:
   raise HTTPException(404,'Aviso não encontrado.')

 return {'ok':True}

# ===== FIM AVISOS / NOVIDADES =====


@app.get('/plans')
def plans():
 with db() as c:return [dict(r) for r in c.execute('SELECT * FROM plans WHERE active=1 ORDER BY price_cents')]
class Plan(BaseModel):
 name:str=Field(min_length=2,max_length=80);price_cents:int=Field(ge=100,le=10000000);days:int=Field(ge=1,le=366);server_limit:int=Field(ge=1,le=1000)
@app.post('/admin/plans')
def plan(v:Plan,u=Depends(admin)):
 with db() as c:c.execute('INSERT INTO plans(id,name,price_cents,days,server_limit) VALUES(?,?,?,?,?)',(uid(),v.name,v.price_cents,v.days,v.server_limit))
 return {'ok':True}
@app.post('/admin/plans/{id}')
def edit_plan(id:str,v:Plan,u=Depends(admin)):
 with db() as c:
  r=c.execute('UPDATE plans SET name=?,price_cents=?,days=?,server_limit=? WHERE id=?',(v.name,v.price_cents,v.days,v.server_limit,id))
  if not r.rowcount:raise HTTPException(404,'Plano não encontrado.')
 return {'ok':True}

PLAN_MENU_KEYS=[
 'servers','import','sources','movies','series','live','history',
 'playlists','mapping','destinations','tools','sports',
 'referrals','clientsettings'
]

class PlanMenus(BaseModel):
 menus:list[str]=Field(default_factory=list,max_length=50)

def plan_menus(c,plan_id):
 if not plan_id:
  return []
 rows=c.execute(
  'SELECT menu_key,enabled FROM plan_menu_permissions WHERE plan_id=?',
  (plan_id,)
 ).fetchall()

 # Compatibilidade: plano nunca configurado recebe todos os recursos.
 if not rows:
  return list(PLAN_MENU_KEYS)

 enabled={r['menu_key'] for r in rows if r['enabled']}
 return [k for k in PLAN_MENU_KEYS if k in enabled]

@app.get('/admin/plans/{id}/menus')
def admin_plan_menus(id:str,u=Depends(admin)):
 with db() as c:
  if not c.execute('SELECT id FROM plans WHERE id=?',(id,)).fetchone():
   raise HTTPException(404,'Plano não encontrado.')
  return {'menus':plan_menus(c,id),'available':PLAN_MENU_KEYS}

@app.post('/admin/plans/{id}/menus')
def admin_plan_menus_save(id:str,v:PlanMenus,u=Depends(admin)):
 invalid=[x for x in v.menus if x not in PLAN_MENU_KEYS]
 if invalid:
  raise HTTPException(400,'Permissão de menu inválida.')

 selected=set(v.menus)

 with db() as c:
  if not c.execute('SELECT id FROM plans WHERE id=?',(id,)).fetchone():
   raise HTTPException(404,'Plano não encontrado.')

  c.execute(
   'DELETE FROM plan_menu_permissions WHERE plan_id=?',
   (id,)
  )

  c.executemany(
   'INSERT INTO plan_menu_permissions(plan_id,menu_key,enabled) VALUES(?,?,?)',
   [(id,k,int(k in selected)) for k in PLAN_MENU_KEYS]
  )

 return {'ok':True,'menus':[k for k in PLAN_MENU_KEYS if k in selected]}

@app.get('/me/menus')
def my_plan_menus(u=Depends(user)):
 if u['role']=='admin':
  return {'menus':PLAN_MENU_KEYS}

 if not allowed(u):
  return {'menus':[]}

 with db() as c:
  return {'menus':plan_menus(c,u.get('plan_id'))}

@app.get('/admin/clients')
def clients(u=Depends(admin)):
 with db() as c:return [{**public_user(r),'active':allowed(r)} for r in c.execute('SELECT * FROM users ORDER BY created DESC')]
class Access(BaseModel):
 plan_id:str;expires:int=Field(ge=0);blocked:bool=False
@app.post('/admin/clients/{id}')
def change_client(id:str,v:Access,u=Depends(admin)):
 with db() as c:
  if not c.execute('SELECT id FROM plans WHERE id=?',(v.plan_id,)).fetchone():raise HTTPException(400,'Plano não encontrado.')
  c.execute("UPDATE users SET plan_id=?,expires=?,blocked=? WHERE id=? AND role='client'",(v.plan_id,v.expires,int(v.blocked),id))
 return {'ok':True}

class Server(BaseModel):name:str=Field(min_length=2,max_length=100)
@app.get('/servers')
def servers(u=Depends(user)):
 with db() as c:return [{**{k:r[k] for k in ['id','name','heartbeat']},'inventory':json.loads(r['inventory'])} for r in c.execute('SELECT * FROM servers WHERE user_id=?',(u['id'],))]
@app.get('/servers/{id}/inventory')
def server_inventory(id:str,u=Depends(user)):
 with db() as c:
  r=owned(c,'servers',id,u)

  try:
   inv=json.loads(
    r['inventory']
    or '{}'
   )
  except Exception:
   inv={}

  return {
   'id':r['id'],
   'heartbeat':r['heartbeat'],
   'inventory':inv
  }

@app.post('/servers')
def add_server(v:Server,u=Depends(active)):
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  if u['role']!='admin':
   p=c.execute('SELECT server_limit FROM plans WHERE id=?',(u['plan_id'],)).fetchone()
   if not p or c.execute('SELECT count(*) FROM servers WHERE user_id=?',(u['id'],)).fetchone()[0]>=p[0]:raise HTTPException(400,'Limite de servidores do plano atingido.')
  id=uid();token=secrets.token_urlsafe(48)
  c.execute('INSERT INTO servers(id,user_id,name,token) VALUES(?,?,?,?)',(id,u['id'],v.name,digest(token)))
 return {'id':id,'token':token,'message':'Salve o token no arquivo local do agente. Ele será exibido uma única vez.'}

@app.delete('/servers/{id}')
def delete_server(id:str,u=Depends(user)):
 with db() as c:
  c.execute('BEGIN IMMEDIATE')

  owned(c,'servers',id,u)

  if c.execute(
   "SELECT 1 FROM jobs "
   "WHERE server_id=? "
   "AND status IN ('running','queued')",
   (id,)
  ).fetchone():
   raise HTTPException(
    409,
    'Este servidor possui uma tarefa em andamento. Aguarde terminar antes de excluir.'
   )

  fontes=c.execute(
   'SELECT count(*) FROM sources WHERE server_id=?',
   (id,)
  ).fetchone()[0]

  historico=c.execute(
   'SELECT count(*) FROM jobs WHERE server_id=?',
   (id,)
  ).fetchone()[0]

  # Primeiro removemos registros dependentes.
  c.execute(
   'DELETE FROM jobs WHERE server_id=?',
   (id,)
  )

  c.execute(
   'DELETE FROM sources WHERE server_id=?',
   (id,)
  )

  # A exclusao também invalida imediatamente o token
  # que o agente utilizava.
  c.execute(
   'DELETE FROM servers WHERE id=?',
   (id,)
  )

 return {
  'ok':True,
  'sources_deleted':fontes,
  'jobs_deleted':historico
 }

class Options(BaseModel):
 content_type:str='auto';direct_source:bool=False;on_demand:bool=True;server_id:int=Field(ge=1);bouquet_ids:list[int]=[];adult_bouquet_ids:list[int]=[];category_id:int|None=None;create_categories:bool=True;use_tmdb:bool=True;allow_duplicates:bool=False;category_mode:str='list';allow_adult:bool=False;interval_hours:int=Field(default=0,ge=0,le=720)
class Source(BaseModel):
 name:str=Field(min_length=2,max_length=100);server_id:str;url:str=Field(max_length=4000);options:Options

class MovieScanRequest(BaseModel):
 server_id:str
 destination_id:int=Field(ge=1)
 urls:list[str]=Field(max_length=10)

class MovieCategoryChoice(BaseModel):
 name:str
 enabled:bool=True
 category_id:int|None=None
 destination_name:str=''

class MovieImportRequest(BaseModel):
 batch_id:str
 categories:list[MovieCategoryChoice]=Field(max_length=2000)
 bouquet_ids:list[int]=[]
 adult_bouquet_ids:list[int]=[]
 allow_duplicates:bool=False
 allow_adult:bool=False

@app.post('/movies/scan')
def movies_scan(v:MovieScanRequest,u=Depends(active)):
 urls=[
  str(x).strip()
  for x in v.urls
  if str(x).strip()
 ]

 if not urls:
  raise HTTPException(
   400,
   'Informe pelo menos uma lista M3U.'
  )

 if len(urls)>10:
  raise HTTPException(
   400,
   'Use no máximo 10 listas por lote.'
  )

 for url in urls:
  p=urlparse(url)

  if (
   p.scheme not in ['http','https']
   or not p.hostname
   or p.username
  ):
   raise HTTPException(
    400,
    'Uma das URLs M3U é inválida.'
   )

 batch=uid()
 fontes=[]
 jobs=[]

 with db() as c:
  c.execute('BEGIN IMMEDIATE')

  owned(
   c,
   'servers',
   v.server_id,
   u
  )

  for i,url in enumerate(urls,1):

   sid=uid()

   opts={
    'content_type':'movie',
    'direct_source':True,
    'on_demand':False,
    'server_id':v.destination_id,
    'bouquet_ids':[],
    'adult_bouquet_ids':[],
    'category_id':None,
    'create_categories':True,
    'use_tmdb':False,
    'allow_duplicates':False,
    'category_mode':'list',
    'allow_adult':False,
    'interval_hours':0,
    'batch_id':batch,
    'selected_categories':[],
    'category_map':{},
    'destination_name_map':{},
    'selected_total':0
   }

   nome=(
    'Filmes '
    +batch[:8]
    +' - Lista '
    +str(i)
   )

   c.execute(
    'INSERT INTO sources'
    '(id,user_id,server_id,name,secret,options,interval_hours) '
    'VALUES(?,?,?,?,?,?,0)',
    (
     sid,
     u['id'],
     v.server_id,
     nome,
     crypt.encrypt(
      url.encode()
     ).decode(),
     pack(opts)
    )
   )

   src=c.execute(
    'SELECT * FROM sources WHERE id=?',
    (sid,)
   ).fetchone()

   jid=enqueue(
    c,
    src,
    'scan_categories'
   )

   fontes.append(sid)
   jobs.append(jid)

 return {
  'ok':True,
  'batch_id':batch,
  'sources':fontes,
  'jobs':jobs
 }

@app.get('/movies/batches/{batch_id}')
def movies_batch(
 batch_id:str,
 u=Depends(user)
):
 with db() as c:

  fontes=[]

  for r in c.execute(
   'SELECT * FROM sources '
   'WHERE user_id=? '
   'ORDER BY rowid DESC',
   (u['id'],)
  ):
   try:
    o=json.loads(
     r['options']
    )
   except Exception:
    continue

   if o.get('batch_id')==batch_id:
    fontes.append(r)

  if not fontes:
   raise HTTPException(
    404,
    'Lote não encontrado.'
   )

  categorias={}
  scans=[]
  imports=[]

  for src in fontes:

   scan=c.execute(
    "SELECT id,status,result,created "
    "FROM jobs "
    "WHERE source_id=? "
    "AND kind='scan_categories' "
    "ORDER BY created DESC LIMIT 1",
    (src['id'],)
   ).fetchone()

   if scan:
    item=dict(scan)

    try:
     item['result']=json.loads(
      item['result']
     )
    except Exception:
     item['result']={}

    scans.append(item)

    for cat in item[
     'result'
    ].get(
     'categories',
     []
    ):
     nome=str(
      cat.get('name','')
     ).strip()

     if not nome:
      continue

     if nome not in categorias:
      categorias[nome]={
       'name':nome,
       'count':0,
       'sources':0
      }

     categorias[nome][
      'count'
     ]+=int(
      cat.get('count',0)
      or 0
     )

     categorias[nome][
      'sources'
     ]+=1

   imp=c.execute(
    "SELECT id,status,result,created "
    "FROM jobs "
    "WHERE source_id=? "
    "AND kind='import_movies_fast' "
    "ORDER BY created DESC LIMIT 1",
    (src['id'],)
   ).fetchone()

   if imp:
    item=dict(imp)

    try:
     item['result']=json.loads(
      item['result']
     )
    except Exception:
     item['result']={}

    imports.append(item)

  return {
   'batch_id':batch_id,
   'scan_jobs':scans,
   'import_jobs':imports,
   'categories':sorted(
    categorias.values(),
    key=lambda x:x['name'].casefold()
   )
  }

@app.post('/movies/import')
def movies_import(
 v:MovieImportRequest,
 u=Depends(active)
):
 escolhidas=[
  x
  for x in v.categories
  if x.enabled
 ]

 if not escolhidas:
  raise HTTPException(
   400,
   'Selecione pelo menos uma categoria.'
  )

 selected=[
  x.name
  for x in escolhidas
 ]

 category_map={
  x.name:(
   int(x.category_id)
   if x.category_id
   else 0
  )
  for x in escolhidas
 }

 destination_name_map={
  x.name:(
   x.destination_name.strip()
   if x.destination_name.strip()
   else x.name
  )
  for x in escolhidas
 }

 job_ids=[]

 with db() as c:
  c.execute('BEGIN IMMEDIATE')

  fontes=[]

  for r in c.execute(
   'SELECT * FROM sources '
   'WHERE user_id=?',
   (u['id'],)
  ):
   try:
    o=json.loads(
     r['options']
    )
   except Exception:
    continue

   if o.get(
    'batch_id'
   )==v.batch_id:
    fontes.append(r)

  if not fontes:
   raise HTTPException(
    404,
    'Lote não encontrado.'
   )

  for src in fontes:

   if c.execute("SELECT 1 FROM jobs WHERE source_id=? AND status IN ('queued','running')",(src['id'],)).fetchone():
    raise HTTPException(409,'Aguarde a tarefa atual deste lote terminar.')

   scan=c.execute(
    "SELECT result "
    "FROM jobs "
    "WHERE source_id=? "
    "AND kind='scan_categories' "
    "AND status='completed' "
    "ORDER BY created DESC LIMIT 1",
    (src['id'],)
   ).fetchone()

   if not scan:
    raise HTTPException(
     409,
     'A leitura de categorias ainda não terminou.'
    )

   sr=json.loads(
    scan['result']
    or '{}'
   )

   total=0

   for cat in sr.get(
    'categories',
    []
   ):
    if cat.get(
     'name'
    ) in selected:
     total+=int(
      cat.get(
       'count',
       0
      )
      or 0
     )

   o=json.loads(
    src['options']
   )

   o.update({
    'content_type':'movie',
    'direct_source':True,
    'on_demand':False,
    'bouquet_ids':v.bouquet_ids,
    'adult_bouquet_ids':
     v.adult_bouquet_ids,
    'create_categories':True,
    'use_tmdb':False,
    'allow_duplicates':
     v.allow_duplicates,
    'category_mode':'list',
    'allow_adult':
     v.allow_adult,
    'selected_categories':
     selected,
    'category_map':
     category_map,
    'destination_name_map':
     destination_name_map,
    'selected_total':
     total
   })

   c.execute(
    'UPDATE sources '
    'SET options=? '
    'WHERE id=?',
    (
     pack(o),
     src['id']
    )
   )

   atual=c.execute(
    'SELECT * FROM sources WHERE id=?',
    (src['id'],)
   ).fetchone()

   jid=enqueue(
    c,
    atual,
    'import_movies_fast'
   )

   job_ids.append(jid)

 return {
  'ok':True,
  'jobs':job_ids
 }

@app.get('/sources')
def sources(u=Depends(user)):
 with db() as c:return [{**{k:r[k] for k in ['id','name','server_id','interval_hours','last_run']},'options':json.loads(r['options'])} for r in c.execute('SELECT * FROM sources WHERE user_id=?',(u['id'],))]
@app.post('/sources')
def add_source(v:Source,u=Depends(active)):
 p=urlparse(v.url)
 if p.scheme not in ['http','https'] or not p.hostname or p.username:raise HTTPException(400,'Use uma URL HTTP/HTTPS válida, sem autenticação embutida antes do domínio.')
 if v.options.content_type not in ['auto','live','movie','series']:raise HTTPException(400,'Tipo inválido.')
 if v.options.category_mode not in ['list','platform']:raise HTTPException(400,'Modo de categoria inválido.')
 if v.options.content_type=='movie':
  v.options.direct_source=True
  v.options.on_demand=False
 if v.options.direct_source and v.options.on_demand:raise HTTPException(400,'Modo direto e on-demand não devem ser ativados juntos neste importador.')
 with db() as c:
  owned(c,'servers',v.server_id,u);id=uid()
  c.execute('INSERT INTO sources(id,user_id,server_id,name,secret,options,interval_hours) VALUES(?,?,?,?,?,?,?)',(id,u['id'],v.server_id,v.name,crypt.encrypt(v.url.encode()).decode(),pack(v.options.model_dump()),v.options.interval_hours))
 return {'id':id}
@app.post('/sources/{id}/run')
def run_source(id:str,u=Depends(active)):
 with db() as c:
  c.execute('BEGIN IMMEDIATE');s=owned(c,'sources',id,u);return {'id':enqueue(c,s)}
@app.delete('/sources/{id}')
def delete_source(id:str,u=Depends(active)):
 with db() as c:
  owned(c,'sources',id,u)
  if c.execute("SELECT 1 FROM jobs WHERE source_id=? AND status IN ('running','queued')",(id,)).fetchone():raise HTTPException(409,'Aguarde a tarefa terminar.')
  c.execute('UPDATE jobs SET source_id=NULL WHERE source_id=?',(id,));c.execute('DELETE FROM sources WHERE id=?',(id,))
 return {'ok':True}
@app.post('/jobs/{id}/cancel')
def cancel_job(id:str,u=Depends(active)):
 with db() as c:
  r=c.execute(
   'SELECT status,result FROM jobs '
   'WHERE id=? AND user_id=?',
   (id,u['id'])
  ).fetchone()

  if not r:
   raise HTTPException(
    404,
    'Envio não encontrado.'
   )

  if r['status'] not in ['queued','running']:
   return {
    'ok':True,
    'status':r['status']
   }

  try:
   result=json.loads(
    r['result'] or '{}'
   )
  except Exception:
   result={}

  result['cancelled']=True
  result['message']='Envio encerrado pelo usuário.'
  result['current_item']=''
  result['stage']='Encerrado'

  c.execute(
   "UPDATE jobs "
   "SET status='cancelled',"
   "result=?,"
   "lease=NULL,"
   "leased_until=0 "
   "WHERE id=? AND user_id=?",
   (
    pack(result),
    id,
    u['id']
   )
  )

 return {
  'ok':True,
  'status':'cancelled'
 }

@app.get('/jobs')
def jobs(u=Depends(user)):
 with db() as c:return [{**dict(r),'result':json.loads(r['result'])} for r in c.execute('SELECT id,source_id,kind,status,result,created,attempts FROM jobs WHERE user_id=? ORDER BY created DESC LIMIT 100',(u['id'],))]



@app.get('/scripts/connect/{bootstrap}.sh')
def agent_install_script(bootstrap:str,req:Request):
 if len(bootstrap)<20 or len(bootstrap)>200:
  raise HTTPException(404,'Comando inválido.')

 with db() as c:
  srv=c.execute(
   'SELECT id FROM servers WHERE token=?',
   (digest(bootstrap),)
  ).fetchone()

 if not srv:
  raise HTTPException(
   404,
   'Comando inválido ou já utilizado.'
  )

 host=req.headers.get('host','')

 permitidos='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-:[]'

 if not host or any(
  ch not in permitidos
  for ch in host
 ):
  raise HTTPException(
   400,
   'Host inválido.'
  )

 base='https://'+host

 from fastapi.responses import PlainTextResponse

 # Canal opt-in: por padrao o gerador entrega o instalador original.
 # Ative na API apenas apos homologar uma instalacao real: WEBSTREAM_INSTALL_CHANNEL=r35.1
 import os
 install_path = ('/install/homologacao-r35-1/install.sh'
                 if os.environ.get('WEBSTREAM_INSTALL_CHANNEL') == 'r35.1'
                 else '/install/install.sh')

 # WEBSTREAM_R354_OPTIN_BEGIN
 # Exclusivamente servidores de teste autorizados, sem alterar outros clientes.
 import os
 test_ids = {x.strip() for x in os.environ.get('WEBSTREAM_R354_TEST_SERVER_IDS','').split(',') if x.strip().isdigit()}
 if str(srv['id']) in test_ids:
  install_path = '/install/homologacao-r35-4/install.sh'
 # WEBSTREAM_R354_OPTIN_END
 script=(
  '#!/bin/sh\n'
  'set -eu\n'
  'LOG="/var/log/webstream-connect.log"\n'
  'umask 077\n'
  ': > "$LOG"\n'
  'if {\n'
  " curl -fsSL '"+base+install_path+"' "
  "| bash -s -- '"+base+"' '"+bootstrap+"'\n"
  " curl -fsSL '"+base+"/install/finalize.sh' "
  "| bash\n"
  '} >>"$LOG" 2>&1; then\n'
  ' echo\n'
  ' echo "WEBSTREAM CONECTADO"\n'
  'else\n'
  ' echo\n'
  ' echo "WEBSTREAM NAO CONECTOU"\n'
  ' echo "Log tecnico: $LOG"\n'
  ' exit 1\n'
  'fi\n'
 )

 return PlainTextResponse(
  script,
  headers={
   'Cache-Control':'no-store'
  }
 )
@app.post('/agent/bootstrap')
def agent_bootstrap(req:Request):
 token=req.headers.get('authorization','').removeprefix('Bearer ')
 if not token:
  raise HTTPException(401,'Token de instalação ausente.')
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  s=c.execute(
   'SELECT * FROM servers WHERE token=?',
   (digest(token),)
  ).fetchone()
  if not s:
   raise HTTPException(
    401,
    'Token de instalação inválido ou já utilizado.'
   )
  u=c.execute(
   'SELECT * FROM users WHERE id=?',
   (s['user_id'],)
  ).fetchone()
  if not allowed(u):
   raise HTTPException(
    402,
    'Assinatura suspensa.'
   )
  novo=secrets.token_urlsafe(48)
  c.execute(
   'UPDATE servers SET token=? WHERE id=?',
   (digest(novo),s['id'])
  )
 return {
  'token':novo,
  'server_id':s['id'],
  'name':s['name']
 }

def agent(req:Request):
 token=req.headers.get('authorization','').removeprefix('Bearer ')
 with db() as c:
  s=c.execute('SELECT * FROM servers WHERE token=?',(digest(token),)).fetchone()
  if not s:raise HTTPException(401,'Agente não autorizado.')
  u=c.execute('SELECT * FROM users WHERE id=?',(s['user_id'],)).fetchone()
  if not allowed(u):raise HTTPException(402,'Assinatura suspensa. O XUI permanece intacto.')
 return dict(s)
@app.get('/agent/update-ready')
def agent_update_ready(s=Depends(agent)):
 with db() as c:
  busy=c.execute("SELECT 1 FROM jobs WHERE server_id=? AND status IN ('queued','running')",(s['id'],)).fetchone()
 return {'ready':not bool(busy)}

class Heartbeat(BaseModel):inventory:dict
@app.post('/agent/heartbeat')
def heartbeat(v:Heartbeat,s=Depends(agent)):
 # Permitir somente inventário; jamais receber credenciais do XUI/TMDB.
 inv={k:v.inventory.get(k) for k in ['servers','categories','bouquets','tmdb_configured','schema_ok','version','activation_configured','extensions','imports_enabled','single_channel_test_enabled','xui_live_catalog','live_streams_truncated']}
 if len(pack(inv))>500000:raise HTTPException(413,'Inventário grande demais.')
 with db() as c:c.execute('UPDATE servers SET heartbeat=?,inventory=? WHERE id=?',(now(),pack(inv),s['id']))
 return {'ok':True}
@app.post('/agent/claim')
def claim(s=Depends(agent)):
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  c.execute("UPDATE jobs SET status='queued',lease=NULL WHERE server_id=? AND status='running' AND leased_until<? AND attempts<5",(s['id'],now()))
  c.execute("UPDATE jobs SET status='failed',result=? WHERE server_id=? AND status='running' AND leased_until<? AND attempts>=5",(pack({'message':'Número máximo de tentativas atingido.'}),s['id'],now()))
  capable=json.loads(s['inventory']).get('extensions',False)
  j=c.execute("SELECT * FROM jobs WHERE server_id=? AND status='queued' AND (kind IN ('import','scan_categories','import_movies_fast') OR ?=1) ORDER BY created LIMIT 1",(s['id'],int(bool(capable)))).fetchone()
  if not j:return {'job':None}
  extra=c.execute('SELECT payload FROM extension_jobs WHERE job_id=?',(j['id'],)).fetchone()
  if extra:
   lease=secrets.token_urlsafe(32);c.execute("UPDATE jobs SET status='running',lease=?,leased_until=?,attempts=attempts+1 WHERE id=?",(lease,now()+600,j['id']))
   return {'job':{**json.loads(crypt.decrypt(extra['payload'].encode())),'id':j['id'],'lease':lease,'kind':j['kind']}}
  src=c.execute('SELECT * FROM sources WHERE id=? AND user_id=?',(j['source_id'],s['user_id'])).fetchone()
  if not src:raise HTTPException(409,'Fonte não disponível.')
  lease=secrets.token_urlsafe(32);c.execute("UPDATE jobs SET status='running',lease=?,leased_until=?,attempts=attempts+1 WHERE id=?",(lease,now()+600,j['id']))
  return {'job':{'id':j['id'],'lease':lease,'kind':j['kind'],'source_id':src['id'],'url':crypt.decrypt(src['secret'].encode()).decode(),'options':json.loads(src['options'])}}
class Result(BaseModel):lease:str;status:str='running';result:dict={}
@app.post('/agent/jobs/{id}')
def result(id:str,v:Result,s=Depends(agent)):
 if v.status not in ['running','completed','review','pending_activation','failed']:raise HTTPException(400,'Status inválido.')
 if len(pack(v.result))>500000:raise HTTPException(413,'Resultado muito grande.')
 with db() as c:
  r=c.execute("UPDATE jobs SET status=?,result=?,leased_until=? WHERE id=? AND server_id=? AND lease=? AND status='running'",(v.status,pack(v.result),now()+600,id,s['id'],v.lease))
  if not r.rowcount:raise HTTPException(409,'A tarefa não pertence a esta execução.')
 return {'ok':True}

@app.get('/invoices')
def invoices(u=Depends(user)):
 with db() as c:return [dict(r) for r in c.execute('SELECT * FROM invoices WHERE user_id=? ORDER BY created DESC LIMIT 100',(u['id'],))]
class Checkout(BaseModel):plan_id:str
@app.post('/invoices')
def invoice(v:Checkout,u=Depends(user)):
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  p=c.execute('SELECT * FROM plans WHERE id=? AND active=1',(v.plan_id,)).fetchone()
  if not p:raise HTTPException(400,'Plano indisponível.')
  old=c.execute("SELECT * FROM invoices WHERE user_id=? AND status='pending'",(u['id'],)).fetchone()
  if old:return dict(old)
  id=uid();c.execute('INSERT INTO invoices(id,user_id,plan_id,amount_cents,days,due,created) VALUES(?,?,?,?,?,?,?)',(id,u['id'],p['id'],p['price_cents'],p['days'],now()+3*86400,now()))
  c.execute('INSERT INTO notices(id,user_id,invoice_id,kind) VALUES(?,?,?,?)',(uid(),u['id'],id,'created'))
 return {'id':id,'status':'pending','message':'Cobrança criada. Configure o provedor para gerar o link de pagamento.'}

@app.get('/referrals')
def referrals(u=Depends(user)):
 with db() as c:
  credits=[dict(r) for r in c.execute('SELECT days,created FROM referral_credits WHERE referrer=? ORDER BY created DESC',(u['id'],))]
  return {'code':u['referral_code'],'count':c.execute('SELECT count(*) FROM users WHERE referrer=?',(u['id'],)).fetchone()[0],'credits':credits}
class ReferralSettings(BaseModel):days:int=Field(ge=0,le=366)
@app.post('/admin/referral')
def referral_settings(v:ReferralSettings,u=Depends(admin)):
 with db() as c:c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',('referral_days',str(v.days)))
 return {'ok':True}
@app.get('/admin/settings')
def settings(u=Depends(admin)):
 with db() as c:
  r=c.execute("SELECT value FROM settings WHERE key='referral_days'").fetchone()
 return {'referral_days':int(r[0]) if r else 0,'payments_configured':bool(os.environ.get('PAYMENT_WEBHOOK_SECRET')),'email_configured':bool(os.environ.get('SMTP_HOST'))}

def settle(c,i,payment_id):
 if i['status']=='paid':return
 if i['status']!='pending':raise HTTPException(409,'Cobrança não está pendente.')
 c.execute("UPDATE invoices SET status='paid',provider_id=?,paid=? WHERE id=?",(payment_id,now(),i['id']))
 u=c.execute('SELECT * FROM users WHERE id=?',(i['user_id'],)).fetchone()
 c.execute('UPDATE users SET expires=?,plan_id=? WHERE id=?',(max(now(),u['expires'])+i['days']*86400,i['plan_id'],u['id']))
 # Bloqueio manual não é removido pelo pagamento.
 r=c.execute("SELECT value FROM settings WHERE key='referral_days'").fetchone();days=int(r[0]) if r else 0
 if u['referrer'] and days:
  inserted=c.execute('INSERT OR IGNORE INTO referral_credits VALUES(?,?,?,?,?,?)',(uid(),u['referrer'],u['id'],i['id'],days,now()))
  if inserted.rowcount:c.execute('UPDATE users SET expires=max(expires,?)+? WHERE id=?',(now(),days*86400,u['referrer']))

@app.post('/payments/confirmed')
async def payment_confirmed(req:Request):
 """Contrato para adaptador de gateway verificado; NÃO expor segredo ao navegador."""
 raw=await req.body();secret=os.environ.get('PAYMENT_WEBHOOK_SECRET','');stamp=req.headers.get('x-timestamp','');sig=req.headers.get('x-signature','')
 if len(raw)>16000:raise HTTPException(413,'Payload grande demais.')
 try:valid_time=abs(now()-int(stamp))<=300
 except ValueError:valid_time=False
 expected=hmac.new(secret.encode(),stamp.encode()+b'.'+raw,hashlib.sha256).hexdigest()
 if not secret or not valid_time or not hmac.compare_digest(sig,expected):raise HTTPException(401,'Assinatura inválida.')
 try:v=json.loads(raw); event=str(v['event_id']); payment_id=str(v['payment_id']);invoice_id=str(v['invoice_id']);amount=int(v['amount_cents'])
 except (ValueError,KeyError,TypeError):raise HTTPException(400,'Evento inválido.')
 if v.get('currency')!='BRL' or v.get('status')!='paid':raise HTTPException(400,'Somente liquidações confirmadas em BRL.')
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  if c.execute('SELECT id FROM events WHERE id=?',(event,)).fetchone():return {'ok':True,'duplicate':True}
  i=c.execute('SELECT * FROM invoices WHERE id=?',(invoice_id,)).fetchone()
  if not i or i['amount_cents']!=amount:raise HTTPException(400,'Cobrança ou valor divergente.')
  try:settle(c,i,payment_id)
  except sqlite3.IntegrityError:raise HTTPException(409,'Pagamento já associado a outra cobrança.')
  c.execute('INSERT INTO events VALUES(?,?)',(event,now()))
 return {'ok':True}

class InvoiceLink(BaseModel):payment_url:str;provider_id:str
@app.post('/admin/invoices/{id}/link')
def invoice_link(id:str,v:InvoiceLink,u=Depends(admin)):
 if not v.payment_url.startswith('https://'):raise HTTPException(400,'O link deve usar HTTPS.')
 with db() as c:c.execute("UPDATE invoices SET payment_url=?,provider_id=? WHERE id=? AND status='pending'",(v.payment_url,v.provider_id,id))
 return {'ok':True}

def tick():
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  for s in c.execute("SELECT s.* FROM sources s JOIN users u ON u.id=s.user_id WHERE interval_hours>0 AND last_run+interval_hours*3600<=? AND (u.role='admin' OR (u.blocked=0 AND u.expires>? AND NOT EXISTS (SELECT 1 FROM financial_holds h WHERE h.user_id=u.id)))",(now(),now())).fetchall():enqueue(c,s)
  for u in c.execute("SELECT * FROM users WHERE role='client' AND blocked=0 AND plan_id IS NOT NULL AND expires<=?",(now()+3*86400,)).fetchall():
   if c.execute("SELECT 1 FROM invoices WHERE user_id=? AND status='pending'",(u['id'],)).fetchone():continue
   p=c.execute('SELECT * FROM plans WHERE id=?',(u['plan_id'],)).fetchone()
   if not p or not p['active']:continue
   id=uid();c.execute('INSERT INTO invoices(id,user_id,plan_id,amount_cents,days,due,created) VALUES(?,?,?,?,?,?,?)',(id,u['id'],p['id'],p['price_cents'],p['days'],max(now(),u['expires']),now()))
   c.execute('INSERT INTO notices(id,user_id,invoice_id,kind) VALUES(?,?,?,?)',(uid(),u['id'],id,'renewal'))
  c.execute('DELETE FROM sessions WHERE expires<?',(now(),))
 sports_tick()
 payment_tick()
 send_notices()

def send_notices():
 with db() as c:rows=c.execute('SELECT n.id,u.email,u.name,i.amount_cents,i.payment_url FROM notices n JOIN users u ON u.id=n.user_id JOIN invoices i ON i.id=n.invoice_id WHERE n.sent=0 AND i.payment_url IS NOT NULL AND i.status=\'pending\' LIMIT 50').fetchall()
 for r in rows:
  msg=EmailMessage();msg['From']=os.environ['SMTP_FROM'];msg['To']=r['email'];msg['Subject']='Sua assinatura — cobrança disponível'
  msg.set_content(f"Olá, {r['name']}.\nSua cobrança de R$ {r['amount_cents']/100:.2f} está disponível.\n{r['payment_url']}\nO acesso ao sistema depende de assinatura vigente.")
  with smtplib.SMTP(os.environ['SMTP_HOST'],int(os.environ.get('SMTP_PORT','587')),timeout=30) as smtp:
   smtp.starttls(context=ssl.create_default_context())
   if os.environ.get('SMTP_USER'):smtp.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
   smtp.send_message(msg)
  with db() as c:c.execute('UPDATE notices SET sent=? WHERE id=?',(now(),r['id']))

# Recebe o próprio módulo também quando executado como CLI (evita uma segunda API).
import sys as _sys
from sports import install as _install_sports
sports_tick=_install_sports(_sys.modules[__name__])
from management import install as _install_management
payment_tick=_install_management(_sys.modules[__name__])
from remote_media_admin import install as _install_remote_media_admin
_install_remote_media_admin(_sys.modules[__name__])
from standings import install as _install_standings
_install_standings(_sys.modules[__name__])

if __name__=='__main__':
 import argparse,getpass
 p=argparse.ArgumentParser();p.add_argument('command',choices=['admin','tick']);args=p.parse_args()
 if args.command=='tick':tick()
 else:
  email=input('E-mail do administrador: ').strip().lower();password=getpass.getpass('Senha (mínimo 12 caracteres): ')
  if len(password)<12:raise SystemExit('Senha curta.')
  with db() as c:c.execute('INSERT INTO users(id,name,email,password,role,referral_code,created) VALUES(?,?,?,?,?,?,?)',(uid(),'Administrador',email,pwd(password),'admin',secrets.token_hex(5),now()))
  print('Administrador criado.')


# ============================================================
# ATUALIZE - ADMIN BOT TELEGRAM
# ============================================================
import sys as _atualize_bot_sys
from bot_admin import install as _install_bot_admin
_install_bot_admin(
    _atualize_bot_sys.modules[__name__]
)

# ============================================================
# ATUALIZE - ADMIN INFOSERVERSBOT
# ============================================================
import sys as _infoserversbot_admin_sys
from infoserversbot_admin import install as _install_infoserversbot_admin
_install_infoserversbot_admin(
    _infoserversbot_admin_sys.modules[__name__]
)


# ============================================================
# ATUALIZE - ADMIN INFOSERVERSBOT MODELOS
# ============================================================
import sys as _atualize_modelos_sys
from infoserversbot_modelos import install as _install_infoserversbot_modelos

_install_infoserversbot_modelos(
    _atualize_modelos_sys.modules[__name__]
)


# ATUALIZE - MODELOS PUBLICOS TEMP
from infoserversbot_modelos_publicos import install as _install_infoserversbot_modelos_publicos
_install_infoserversbot_modelos_publicos(
    _sys.modules[__name__]
)


# ============================================================
# ATUALIZE - ADMIN INFOSERVERSBOT MODELOS BULK
# ============================================================
import sys as _infoserversbot_bulk_sys
from infoserversbot_modelos_bulk import install as _install_infoserversbot_bulk
_install_infoserversbot_bulk(
    _infoserversbot_bulk_sys.modules[__name__]
)

# WEBSTREAM_R24_API_HOOK
import sys as _webstream_r24_sys
from webstream_r24_api import install as _webstream_r24_install
_webstream_r24_install(_webstream_r24_sys.modules[__name__])
