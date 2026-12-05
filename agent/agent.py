"""Agente local XUI. Credenciais de MySQL e TMDB nunca saem do servidor."""
import hashlib,ipaddress,json,os,re,socket,sqlite3,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlparse
import httpx,pymysql
from pymysql.cursors import DictCursor
from m3u import parse,normalize

class Review(Exception):pass
class Agent:
 def __init__(self,config):
  self.cfg=config;self.api=config['api_url'].rstrip('/');self.http=httpx.Client(timeout=45,follow_redirects=False,trust_env=False)
  if not self.api.startswith('https://') and not config.get('allow_local_http',False):raise ValueError('A API deve usar HTTPS.')
  self.headers={'Authorization':'Bearer '+config['token']};self.report_at=0
 def connect(self):return pymysql.connect(**self.cfg['mysql'],charset='utf8mb4',cursorclass=DictCursor,autocommit=False)
 def post(self,path,payload=None):
  r=self.http.post(self.api+path,headers=self.headers,json=payload or {});r.raise_for_status();return r.json()
 def inventory(self):
  with self.connect() as c:
   with c.cursor() as q:
    q.execute('SELECT id,server_name FROM servers');servers=q.fetchall()
    q.execute('SELECT id,category_name,category_type FROM streams_categories');categories=q.fetchall()
    q.execute('SELECT id,bouquet_name FROM bouquets');bouquets=q.fetchall()
    q.execute('SELECT tmdb_api_key,tmdb_language FROM settings LIMIT 1');settings=q.fetchone() or {}
    self.key=settings.get('tmdb_api_key') or '';self.language=settings.get('tmdb_language') or 'pt-BR'
    q.execute('SELECT type_id,type_key FROM streams_types');self.types={r['type_key']:r['type_id'] for r in q.fetchall()}
    expected={'streams':{'id','type','stream_source','direct_source','notes','category_id'},'streams_servers':{'stream_id','server_id','on_demand'},'streams_episodes':{'series_id','stream_id','season_num','episode_num'}}
    for table,fields in expected.items():
     q.execute('SHOW COLUMNS FROM '+table)
     if not fields.issubset({r['Field'] for r in q.fetchall()}):raise ValueError('Estrutura XUI incompatível: '+table)
  if not all(k in self.types for k in ['live','movie','series']):raise ValueError('Tipos XUI ausentes.')
  self.inv={'servers':servers,'categories':categories,'bouquets':bouquets,'tmdb_configured':bool(self.key),'schema_ok':True,'version':'0.2.0','extensions':True,'imports_enabled':bool(self.cfg.get('apply_imports',False)),'activation_configured':bool(self.cfg.get('post_import_command'))}
  self.tmdb_cache={};self.post('/agent/heartbeat',{'inventory':self.inv})
 def tmdb(self,item,need_providers=False):
  kind='tv' if item['type']=='series' else 'movie'
  title=item.get('series_title',item['name'])

  year=re.search(
   r'\b(19\d{2}|20\d{2})\b',
   title
  )

  clean=re.sub(
   r'\b(19\d{2}|20\d{2}|1080p|720p|2160p|4K|FHD|HD|DUBLADO|LEGENDADO)\b',
   '',
   title,
   flags=re.I
  ).strip(' ()[]- ')

  cachekey=(
   kind,
   clean,
   item.get('tmdb_id','')
  )

  if cachekey in self.tmdb_cache:
   return self.tmdb_cache[cachekey]

  # A chave TMDB vem do proprio XUI:
  # tabela settings -> tmdb_api_key
  if not self.key:
   raise Review(
    'Chave TMDB ausente no XUI.'
   )

  headers={}
  auth={}

  if len(self.key)>64:
   headers['Authorization']='Bearer '+self.key
  else:
   auth['api_key']=self.key

  explicit=item.get('tmdb_id','')

  if explicit.isdigit():
   id=int(explicit)

  else:
   params={
    **auth,
    'language':self.language,
    'query':clean,
    'include_adult':'true'
   }

   if year:
    params[
     'year'
     if kind=='movie'
     else 'first_air_date_year'
    ]=year[0]

   r=self.http.get(
    'https://api.themoviedb.org/3/search/'+kind,
    params=params,
    headers=headers
   )

   r.raise_for_status()

   matches=[
    x
    for x in r.json().get('results',[])
    if
    normalize(
     x.get(
      'title',
      x.get('name','')
     )
    )==normalize(clean)
    or
    normalize(
     x.get(
      'original_title',
      x.get('original_name','')
     )
    )==normalize(clean)
   ]

   if len(matches)!=1:
    raise Review(
     'TMDB sem correspondência única. '
     'Informe tmdb-id na lista ou revise o nome.'
    )

   id=matches[0]['id']

  r=self.http.get(
   f'https://api.themoviedb.org/3/{kind}/{id}',
   params={
    **auth,
    'language':self.language
   },
   headers=headers
  )

  r.raise_for_status()

  v=r.json()

  providers=[]

  if kind=='movie' and need_providers:

   pr=self.http.get(
    f'https://api.themoviedb.org/3/movie/{id}/watch/providers',
    params=auth,
    headers=headers
   )

   pr.raise_for_status()

   br=(
    pr.json()
    .get('results',{})
    .get('BR',{})
   )

   aliases={
    'Amazon Prime Video':'Prime Video',
    'Prime Video':'Prime Video',
    'Netflix':'Netflix',
    'Globoplay':'Globoplay',
    'Disney Plus':'Disney+',
    'Disney+':'Disney+',
    'Max':'Max',
    'HBO Max':'Max',
    'Paramount Plus':'Paramount+',
    'Paramount+':'Paramount+',
    'Apple TV Plus':'Apple TV+',
    'Apple TV':'Apple TV+',
   }

   for x in br.get('flatrate',[]) or []:

    name=(
     x.get('provider_name')
     or ''
    ).strip()

    if not name:
     continue

    name=aliases.get(
     name,
     name
    )

    if name not in providers:
     providers.append(name)

  out={
   'id':id,
   'plot':v.get('overview',''),
   'genre':', '.join(
    g['name']
    for g in v.get('genres',[])
   ),
   'poster':(
    'https://image.tmdb.org/t/p/w500'
    + v['poster_path']
    if v.get('poster_path')
    else ''
   ),
   'rating':v.get('vote_average',0),
   'release_date':v.get(
    'release_date',
    v.get('first_air_date','')
   ),
   'runtime':v.get('runtime',0),
   'adult':bool(
    v.get('adult',False)
   ),
   'providers':providers,
  }

  self.tmdb_cache[cachekey]=out

  return out
 def safe_lines(self,url):
  # Conexão usa IP público previamente validado, mantendo Host/SNI: evita DNS rebinding.
  for _ in range(4):
   p=urlparse(url)
   if p.scheme not in ['http','https'] or not p.hostname or p.username:raise ValueError('URL inválida.')
   port=p.port or (443 if p.scheme=='https' else 80)
   ips=list({v[4][0] for v in socket.getaddrinfo(p.hostname,port,type=socket.SOCK_STREAM)})
   if not ips or any(not ipaddress.ip_address(x).is_global for x in ips):raise ValueError('A fonte precisa usar endereço público.')
   ip=ips[0];host='['+ip+']' if ':' in ip else ip
   pinned=p._replace(netloc=f'{host}:{port}').geturl()
   hostheader=p.hostname+((':'+str(p.port)) if p.port else '')
   with self.http.stream('GET',pinned,headers={'Host':hostheader},extensions={'sni_hostname':p.hostname.encode()}) as r:
    if r.status_code in [301,302,303,307,308]:
     from urllib.parse import urljoin
     url=urljoin(url,r.headers['location']);continue
    r.raise_for_status();size=0
    for line in r.iter_lines():
     size+=len(line.encode())
     if size>100*1024*1024 or len(line)>65536:raise ValueError('Lista excede limite de tamanho.')
     yield line
    return
  raise ValueError('Redirecionamentos em excesso.')
 def progress(self,j,result,status='running'):
  if status!='running' or time.time()-self.report_at>1:
   self.post('/agent/jobs/'+j['id'],{'lease':j['lease'],'status':status,'result':result});self.report_at=time.time()
 def validate_options(self,o):
  valid_servers={
   s['id']
   for s in self.inv['servers']
  }

  valid_bouquets={
   b['id']
   for b in self.inv['bouquets']
  }

  if o['server_id'] not in valid_servers:
   raise ValueError(
    'Servidor de destino não existe no XUI.'
   )

  todos=(
   (o.get('bouquet_ids') or [])
   +
   (o.get('adult_bouquet_ids') or [])
  )

  if any(
   x not in valid_bouquets
   for x in todos
  ):
   raise ValueError(
    'Bouquet não existe no XUI.'
   )

  if (
   o['direct_source']
   and o['on_demand']
  ):
   raise ValueError(
    'Modo direto incompatível com on-demand.'
   )

  if (
   o.get('category_id')
   and
   o['category_id'] not in {
    c['id']
    for c in self.inv['categories']
   }
  ):
   raise ValueError(
    'Categoria inexistente.'
   )

  if o.get(
   'category_mode',
   'list'
  ) not in [
   'list',
   'platform'
  ]:
   raise ValueError(
    'Modo de categoria inválido.'
   )

 def is_adult_item(self,item,meta):

  if bool(
   meta.get('adult',False)
  ):
   return True

  group=normalize(
   item.get('group','')
  )

  name=normalize(
   item.get('name','')
  )

  palavras_grupo=[
   'adulto',
   'adultos',
   'adulta',
   'adultas',
   'xxx',
   'porn',
   'porno',
   'pornografia',
   'erotico',
   'erotica',
   'eroticos',
   'eroticas',
   'hentai',
   '18'
  ]

  palavras_nome=[
   'xxx',
   'porn',
   'porno',
   'pornografia',
   'hentai'
  ]

  tokens_group=set(
   group.split()
  )

  tokens_name=set(
   name.split()
  )

  if any(
   x in tokens_group
   for x in palavras_grupo
  ):
   return True

  if any(
   x in tokens_name
   for x in palavras_nome
  ):
   return True

  return False

 def category_names(self,item,meta,adult,o):

  if (
   o.get(
    'category_mode',
    'list'
   )=='platform'
   and item['type']=='movie'
  ):
   names=list(
    meta.get('providers')
    or []
   )

   if not names:
    names=[
     'Outras plataformas'
    ]

  else:
   names=[
    item.get('group')
    or 'Sem categoria'
   ]

  out=[]

  for name in names:

   name=(
    str(name).strip()
    or 'Sem categoria'
   )

   if (
    adult
    and not name.startswith('18+ | ')
   ):
    name='18+ | '+name

   if name not in out:
    out.append(name)

  return out

 def ensure_category(
  self,
  q,
  name,
  category_type,
  adult,
  create
 ):

  q.execute(
   'SELECT id,is_adult '
   'FROM streams_categories '
   'WHERE category_name=%s '
   'AND category_type=%s '
   'ORDER BY id',
   (
    name,
    category_type
   )
  )

  rows=q.fetchall()

  compat=[
   r
   for r in rows
   if int(
    r.get('is_adult')
    or 0
   )==int(adult)
  ]

  if compat:
   return compat[0]['id']

  if not create:
   raise Review(
    'Categoria ausente: '+name
   )

  q.execute(
   'INSERT INTO streams_categories'
   '(category_name,category_type,is_adult,parent_id) '
   'VALUES(%s,%s,%s,0)',
   (
    name,
    category_type,
    int(adult)
   )
  )

  return q.lastrowid

 def duplicate_movie(
  self,
  item,
  meta
 ):

  tmdb=meta.get('id')

  if (
   tmdb
   and str(tmdb)
   in self.movie_tmdb
  ):
   return True

  name=normalize(
   item.get('name','')
  )

  if (
   name
   and name in self.movie_names
  ):
   return True

  return False

 def remember_movie(
  self,
  item,
  meta
 ):

  tmdb=meta.get('id')

  if tmdb:
   self.movie_tmdb.add(
    str(tmdb)
   )

  name=normalize(
   item.get('name','')
  )

  if name:
   self.movie_names.add(name)

 def inspect_item(
  self,
  item,
  j,
  meta
 ):

  o=j['options']

  adult=self.is_adult_item(
   item,
   meta
  )

  duplicate=False

  if item['type']=='movie':
   duplicate=self.duplicate_movie(
    item,
    meta
   )

  categories=self.category_names(
   item,
   meta,
   adult,
   o
  )

  return {
   'adult':adult,
   'duplicate':duplicate,
   'categories':categories,
  }

 def upsert(self,c,item,j,meta):

  o=j['options']
  kind=item['type']

  category_type={
   'live':'live',
   'movie':'movie',
   'series':'series'
  }[kind]

  marker=(
   'XUIGESTOR:'
   +j['source_id']
   +':'
   +item['key']
  )

  adult=self.is_adult_item(
   item,
   meta
  )

  with c.cursor() as q:

   q.execute(
    'SELECT id '
    'FROM streams '
    'WHERE notes=%s '
    'FOR UPDATE',
    (marker,)
   )

   existing=q.fetchall()

   if len(existing)>1:
    raise Review(
     'Identificador duplicado no XUI.'
    )

   if (
    adult
    and not o.get(
     'allow_adult',
     False
    )
   ):
    return 'adult_skipped'

   if (
    kind=='movie'
    and not existing
    and
    self.duplicate_movie(
     item,
     meta
    )
    and not o.get(
     'allow_duplicates',
     False
    )
   ):
    return 'skipped'

   cat_ids=[]

   fixed=o.get(
    'category_id'
   )

   if (
    fixed
    and not adult
    and o.get(
     'category_mode',
     'list'
    )=='list'
   ):

    q.execute(
     'SELECT category_type,is_adult '
     'FROM streams_categories '
     'WHERE id=%s',
     (fixed,)
    )

    row=q.fetchone()

    if (
     not row
     or
     row['category_type']
     != category_type
    ):
     raise Review(
      'Categoria escolhida não corresponde ao conteúdo.'
     )

    if int(
     row.get('is_adult')
     or 0
    ):
     raise Review(
      'Categoria adulta não pode ser usada como normal.'
     )

    cat_ids=[fixed]

   else:

    names=self.category_names(
     item,
     meta,
     adult,
     o
    )

    for name in names:

     cid=self.ensure_category(
      q,
      name,
      category_type,
      adult,
      o.get(
       'create_categories',
       True
      )
     )

     if cid not in cat_ids:
      cat_ids.append(cid)

   props={
    'name':item['name'],
    'plot':meta.get('plot',''),
    'genre':meta.get('genre',''),
    'movie_image':(
     meta.get('poster')
     or item['icon']
    ),
    'rating':meta.get(
     'rating',
     0
    ),
    'releasedate':meta.get(
     'release_date',
     ''
    ),
    'duration_secs':(
     int(
      meta.get('runtime',0)
      or 0
     )
     *60
    )
   }

   values={
    'type':self.types[kind],
    'category_id':json.dumps(
     cat_ids
    ),
    'stream_display_name':item['name'],
    'stream_source':json.dumps(
     [item['url']]
    ),
    'stream_icon':(
     meta.get('poster')
     or item['icon']
    ),
    'notes':marker,
    'direct_source':int(
     True
     if kind=='movie'
     else o['direct_source']
    ),
    'channel_id':item['tvg_id'],
    'tmdb_id':meta.get('id'),
    'tmdb_language':(
     self.language
     if meta
     else None
    )
   }

   if kind!='live':
    values[
     'movie_properties'
    ]=json.dumps(
     props,
     ensure_ascii=False
    )

   if existing:

    id=existing[0]['id']

    q.execute(
     'UPDATE streams SET '
     +','.join(
      '`'+k+'`=%s'
      for k in values
     )
     +' WHERE id=%s',
     tuple(
      values.values()
     )+(id,)
    )

   else:

    values['added']=int(
     time.time()
    )

    q.execute(
     'INSERT INTO streams ('
     +','.join(
      '`'+k+'`'
      for k in values
     )
     +') VALUES('
     +','.join(
      ['%s']*len(values)
     )
     +')',
     tuple(
      values.values()
     )
    )

    id=q.lastrowid

   q.execute(
    'INSERT INTO streams_servers'
    '(stream_id,server_id,on_demand) '
    'VALUES(%s,%s,%s) '
    'ON DUPLICATE KEY UPDATE '
    'on_demand=VALUES(on_demand)',
    (
     id,
     o['server_id'],
     int(
      o['on_demand']
      if kind=='live'
      else False
     )
    )
   )

   bouquet_item=id

   bouquet_col={
    'live':'bouquet_channels',
    'movie':'bouquet_movies',
    'series':'bouquet_series'
   }[kind]

   if kind=='series':

    primary_cat=cat_ids[0]

    q.execute(
     'SELECT id '
     'FROM streams_series '
     'WHERE title=%s '
     'AND category_id=%s '
     'ORDER BY id '
     'FOR UPDATE',
     (
      item['series_title'],
      json.dumps(
       [primary_cat]
      )
     )
    )

    rows=q.fetchall()

    if len(rows)>1:
     raise Review(
      'Série duplicada no XUI.'
     )

    if rows:
     series_id=rows[0]['id']

    else:

     q.execute(
      'INSERT INTO streams_series'
      '(title,category_id,cover,plot,genre,tmdb_id,last_modified) '
      'VALUES(%s,%s,%s,%s,%s,%s,%s)',
      (
       item['series_title'],
       json.dumps(
        [primary_cat]
       ),
       (
        meta.get('poster')
        or item['icon']
       ),
       meta.get('plot',''),
       meta.get('genre',''),
       meta.get('id'),
       int(time.time())
      )
     )

     series_id=q.lastrowid

    q.execute(
     'SELECT id,stream_id '
     'FROM streams_episodes '
     'WHERE series_id=%s '
     'AND season_num=%s '
     'AND episode_num=%s '
     'FOR UPDATE',
     (
      series_id,
      item['season'],
      item['episode']
     )
    )

    eps=q.fetchall()

    if eps and (
     len(eps)>1
     or eps[0]['stream_id']!=id
    ):
     raise Review(
      'Episódio já existe.'
     )

    if not eps:

     q.execute(
      'INSERT INTO streams_episodes'
      '(season_num,episode_num,series_id,stream_id) '
      'VALUES(%s,%s,%s,%s)',
      (
       item['season'],
       item['episode'],
       series_id,
       id
      )
     )

    q.execute(
     'UPDATE streams '
     'SET series_no=%s '
     'WHERE id=%s',
     (
      item['episode'],
      id
     )
    )

    q.execute(
     'UPDATE streams_series '
     'SET last_modified=%s '
     'WHERE id=%s',
     (
      int(time.time()),
      series_id
     )
    )

    bouquet_item=series_id

   destino_bouquets=(
    o.get(
     'adult_bouquet_ids'
    )
    or []
    if adult
    else
    o.get(
     'bouquet_ids'
    )
    or []
   )

   if (
    adult
    and o.get(
     'allow_adult',
     False
    )
    and not destino_bouquets
   ):
    raise Review(
     'Conteúdo adulto identificado, '
     'mas nenhum bouquet adulto foi selecionado.'
    )

   for bid in destino_bouquets:

    q.execute(
     'SELECT '
     +bouquet_col+
     ' AS items '
     'FROM bouquets '
     'WHERE id=%s '
     'FOR UPDATE',
     (bid,)
    )

    r=q.fetchone()

    if not r:
     raise Review(
      'Bouquet não encontrado.'
     )

    arr=json.loads(
     r['items']
     or '[]'
    )

    if not isinstance(
     arr,
     list
    ):
     raise Review(
      'Bouquet incompatível.'
     )

    if bouquet_item not in arr:

     arr.append(
      bouquet_item
     )

     q.execute(
      'UPDATE bouquets SET '
      +bouquet_col+
      '=%s WHERE id=%s',
      (
       json.dumps(arr),
       bid
      )
     )

  if kind=='movie':
   self.remember_movie(
    item,
    meta
   )

  return (
   'updated'
   if existing
   else 'created'
  )

 def scan_movie_categories(self,j):
  result={
   'content_type':'movie',
   'mode':'scan_categories',
   'batch_id':
    j['options'].get(
     'batch_id',
     ''
    ),
   'checked':0,
   'total':0,
   'categories':[],
   'errors':0,
   'message':'Lendo categorias da lista...'
  }

  counts={}

  for item in parse(
   self.safe_lines(
    j['url']
   ),
   'movie'
  ):

   result['checked']+=1

   if 'error' in item:
    result['errors']+=1
    continue

   nome=(
    item.get('group')
    or 'Sem categoria'
   ).strip()

   counts[nome]=(
    counts.get(
     nome,
     0
    )
    +1
   )

   result['total']+=1

   if result['checked']%500==0:
    self.progress(
     j,
     result
    )

  result['categories']=[
   {
    'name':nome,
    'count':qtd
   }
   for nome,qtd
   in sorted(
    counts.items(),
    key=lambda x:x[0].casefold()
   )
  ]

  result['message']=(
   'Categorias lidas. '
   'Nenhum conteúdo foi enviado ao XUI.'
  )

  self.progress(
   j,
   result,
   'completed'
  )

 def import_movies_fast(self,j):
  from fast_movies import execute
  return execute(self,j)

 def execute(self,j):
  if j.get('kind') in ('games','maintenance'):
   from extensions import execute_extension
   return execute_extension(self,j)
  if j.get('kind')=='scan_categories':
   return self.scan_movie_categories(j)
  if j.get('kind')=='import_movies_fast':
   return self.import_movies_fast(j)
  # Tela antiga: filmes sem enriquecimento TMDB também usam lotes.
  if j.get('options',{}).get('content_type')=='movie' and not j['options'].get('use_tmdb',True):
   return self.import_movies_fast(j)
  self.validate_options(
   j['options']
  )

  apply=bool(
   self.cfg.get(
    'apply_imports',
    False
   )
  )

  o=j['options']

  result={
   'content_type':o.get(
    'content_type',
    'auto'
   ),
   'mode':(
    'apply'
    if apply
    else 'dry_run'
   ),
   'stage':'Lendo lista',
   'total':0,
   'checked':0,
   'metadata_ready':0,
   'created':0,
   'updated':0,
   'skipped':0,
   'adult_skipped':0,
   'review':0,
   'adult_found':0,
   'duplicates_found':0,
   'new_found':0,
   'current_item':'',
   'current_category':'',
   'planned_categories':[],
   'recent_items':[],
   'issues':[],
  }

  seen=set()

  self.movie_tmdb=set()
  self.movie_names=set()

  with self.connect() as c:

   with c.cursor() as q:

    q.execute(
     "SELECT GET_LOCK("
     "'xui_gestor_import',5"
     ") AS locked"
    )

    if not q.fetchone()['locked']:
     raise ValueError(
      'Outra importação está em execução.'
     )

    q.execute(
     'SELECT tmdb_id,stream_display_name '
     'FROM streams WHERE type=%s',
     (
      self.types['movie'],
     )
    )

    for row in q.fetchall():

     if row.get('tmdb_id'):
      self.movie_tmdb.add(
       str(row['tmdb_id'])
      )

     nome=normalize(
      row.get(
       'stream_display_name'
      )
      or ''
     )

     if nome:
      self.movie_names.add(nome)

   try:

    # -------------------------------------------------
    # 1. LER A LISTA COMPLETA
    # -------------------------------------------------

    items=list(
     parse(
      self.safe_lines(
       j['url']
      ),
      o.get(
       'content_type',
       'auto'
      )
     )
    )

    result['total']=len(items)
    result['stage']='Preparando filmes'

    self.progress(
     j,
     result
    )

    if not items:
     result['message']='Nenhum filme compatível encontrado.'
     self.progress(
      j,
      result,
      'review'
     )
     return

    # -------------------------------------------------
    # 2. TMDB PARALELO
    # -------------------------------------------------

    metas=[
     {}
     for _ in items
    ]

    meta_errors={}

    if o.get(
     'use_tmdb',
     True
    ):

     result['stage']='Consultando TMDB em modo Turbo'

     from concurrent.futures import (
      ThreadPoolExecutor,
      as_completed
     )

     need_providers=(
      o.get(
       'category_mode',
       'list'
      )=='platform'
     )

     def buscar(par):

      idx,item=par

      if (
       'error' in item
       or
       item.get('type')=='live'
      ):
       return idx,{},None

      ultimo=None

      for tentativa in range(3):

       try:

        meta=self.tmdb(
         item,
         need_providers=need_providers
        )

        return idx,meta,None

       except Review as e:
        return idx,{},e

       except httpx.HTTPStatusError as e:

        ultimo=e

        status=(
         e.response.status_code
         if e.response is not None
         else 0
        )

        if status in [
         429,
         500,
         502,
         503,
         504
        ]:
         time.sleep(
          0.4*(tentativa+1)
         )
         continue

        return idx,{},Review(
         'TMDB não respondeu para este filme.'
        )

       except httpx.HTTPError as e:

        ultimo=e

        time.sleep(
         0.4*(tentativa+1)
        )

      return idx,{},Review(
       'TMDB temporariamente indisponível.'
      )

     workers=min(
      8,
      max(
       1,
       len(items)
      )
     )

     with ThreadPoolExecutor(
      max_workers=workers
     ) as executor:

      futuros=[
       executor.submit(
        buscar,
        (idx,item)
       )
       for idx,item
       in enumerate(items)
      ]

      for futuro in as_completed(
       futuros
      ):

       idx,meta,erro=futuro.result()

       if erro:
        meta_errors[idx]=erro
       else:
        metas[idx]=meta

       result[
        'metadata_ready'
       ]+=1

       result[
        'current_item'
       ]=items[idx].get(
        'name',
        ''
       )

       self.progress(
        j,
        result
       )

    else:

     result[
      'metadata_ready'
     ]=len(items)

    # -------------------------------------------------
    # 3. ENVIAR PARA O XUI
    # -------------------------------------------------

    result['stage']=(
     'Enviando filmes'
     if apply
     else 'Analisando filmes'
    )

    result['current_item']=''

    pendentes_commit=0

    for idx,item in enumerate(items):

     result[
      'current_item'
     ]=item.get(
      'name',
      ''
     )

     result[
      'current_category'
     ]=item.get(
      'group',
      ''
     )

     # Se o usuário clicar em Encerrar, a API
     # muda o job para cancelled. O próximo
     # relatório recebe 409 e o agente para.
     try:
      self.progress(
       j,
       result
      )

     except httpx.HTTPStatusError:

      if apply and pendentes_commit:
       c.commit()

      raise

     savepoint=False

     try:

      if apply:

       with c.cursor() as q:
        q.execute(
         'SAVEPOINT webstream_item'
        )

       savepoint=True

      if 'error' in item:
       raise Review(
        item['error']
       )

      if item['key'] in seen:
       raise Review(
        'Item repetido nesta lista.'
       )

      seen.add(
       item['key']
      )

      if idx in meta_errors:
       raise meta_errors[idx]

      meta=metas[idx]

      info=self.inspect_item(
       item,
       j,
       meta
      )

      if info['adult']:
       result[
        'adult_found'
       ]+=1

      if info['duplicate']:
       result[
        'duplicates_found'
       ]+=1

      else:
       result[
        'new_found'
       ]+=1

      for cname in info[
       'categories'
      ]:

       if (
        cname
        not in result[
         'planned_categories'
        ]
        and
        len(
         result[
          'planned_categories'
         ]
        )<100
       ):
        result[
         'planned_categories'
        ].append(
         cname
        )

      if apply:

       outcome=self.upsert(
        c,
        item,
        j,
        meta
       )

       with c.cursor() as q:
        q.execute(
         'RELEASE SAVEPOINT webstream_item'
        )

       savepoint=False

       result[
        outcome
       ]+=1

       pendentes_commit+=1

       # Muito mais rápido do que commit
       # individual, sem criar uma transação
       # gigantesca.
       if pendentes_commit>=25:
        c.commit()
        pendentes_commit=0

       nomes={
        'created':'Enviado',
        'updated':'Atualizado',
        'skipped':'Duplicado ignorado',
        'adult_skipped':'Adulto ignorado'
       }

       estado=nomes.get(
        outcome,
        outcome
       )

      else:

       estado='Analisado'

      result[
       'recent_items'
      ].append({
       'name':item.get(
        'name',
        ''
       ),
       'category':item.get(
        'group',
        ''
       ),
       'status':estado
      })

      result[
       'recent_items'
      ]=result[
       'recent_items'
      ][-15:]

     except Review as e:

      if apply and savepoint:

       with c.cursor() as q:

        q.execute(
         'ROLLBACK TO SAVEPOINT webstream_item'
        )

        q.execute(
         'RELEASE SAVEPOINT webstream_item'
        )

      result[
       'review'
      ]+=1

      result[
       'recent_items'
      ].append({
       'name':item.get(
        'name',
        ''
       ),
       'category':item.get(
        'group',
        ''
       ),
       'status':'Revisar'
      })

      result[
       'recent_items'
      ]=result[
       'recent_items'
      ][-15:]

      if len(
       result['issues']
      )<50:

       result[
        'issues'
       ].append({
        'name':item.get(
         'name',
         ''
        ),
        'reason':str(e)
       })

     except (
      httpx.HTTPError,
      pymysql.MySQLError
     ):

      c.rollback()
      raise

     result['checked']+=1

     self.progress(
      j,
      result
     )

    if apply and pendentes_commit:
     c.commit()

    result['current_item']=''
    result['current_category']=''

    # -------------------------------------------------
    # 4. FINAL
    # -------------------------------------------------

    if not apply:

     status='review'

     result['stage']='Análise concluída'

     result['message']=(
      'Análise concluída. '
      'Nenhuma tabela do XUI foi alterada.'
     )

    elif self.cfg.get(
     'post_import_command'
    ):

     result['stage']='Finalizando XUI'

     self.progress(
      j,
      result
     )

     subprocess.run(
      self.cfg[
       'post_import_command'
      ],
      check=True,
      timeout=300,
      stdout=subprocess.DEVNULL,
      stderr=subprocess.DEVNULL
     )

     status=(
      'review'
      if result['review']
      else 'completed'
     )

     result['stage']='Concluído'

     result['message']='Envio concluído.'

    else:

     status='pending_activation'

     result['stage']='Conteúdo enviado'

     result['message']=(
      'Filmes gravados no XUI. '
      'Atualização final do XUI ainda '
      'está em validação.'
     )

    self.progress(
     j,
     result,
     status
    )

   finally:

    with c.cursor() as q:

     q.execute(
      "SELECT RELEASE_LOCK("
      "'xui_gestor_import'"
      ")"
     )
 def run(self):
  inventory_at=0.0
  while True:
   job=None
   try:
    if time.monotonic()>=inventory_at:
     self.inventory();inventory_at=time.monotonic()+30
    job=self.post('/agent/claim')['job']
    if job:self.execute(job)
   except Exception as e:
    # Erros HTTP/SQL podem conter URLs ou credenciais; enviar somente classe.
    print('Falha:',type(e).__name__,flush=True)
    if job:
     try:self.progress(job,{'message':'Falha na execução: '+type(e).__name__+'. Consulte o servidor; não foram enviados dados sensíveis.'},'failed')
     except Exception:pass
   time.sleep(2)
if __name__=='__main__':
 config=Path(sys.argv[1] if len(sys.argv)>1 else '/etc/xui-gestor/agent.json')
 if os.name=='posix' and config.stat().st_mode & 0o077:raise SystemExit('Use chmod 600 no arquivo de configuração.')
 Agent(json.loads(config.read_text())).run()
