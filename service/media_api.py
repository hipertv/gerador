import json,re,shutil,threading,time
from datetime import date,datetime,timedelta
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo
from fastapi import Depends,HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from football_media import LEAGUES,fetch_games,fetch_leagues,sanitize_logo,ProviderError


# ATUALIZE RESOLVE VISUAL ESCOLHIDO V1

CATALOGO_MODELOS=Path(
    "/opt/infoserversbot/conteudos/catalogo_modelos.json"
)

RAIZ_MODELOS=Path(
    "/opt/infoserversbot/conteudos"
).resolve()


def _ler_catalogo_modelos():

    try:

        dados=json.loads(
            CATALOGO_MODELOS.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(
            dados,
            dict
        ):
            raise ValueError(
                "catálogo inválido"
            )

        return dados

    except Exception as exc:

        raise HTTPException(
            500,
            "Não foi possível ler a biblioteca de layouts."
        ) from exc


def _item_visual(
    categoria,
    item_id
):

    if item_id is None:

        raise HTTPException(
            400,
            "Escolha uma capa e um modelo antes de gerar."
        )

    dados=_ler_catalogo_modelos()

    for item in dados.get(
        categoria,
        []
    ):

        try:
            mesmo_id=(
                int(item.get("id"))
                ==
                int(item_id)
            )
        except Exception:
            mesmo_id=False

        if (
            mesmo_id
            and
            bool(
                item.get(
                    "ativo",
                    1
                )
            )
        ):

            caminho=Path(
                item.get(
                    "caminho"
                )
                or
                item.get(
                    "preview"
                )
                or
                ""
            )

            try:

                real=caminho.resolve()

            except Exception:

                raise HTTPException(
                    400,
                    "Arquivo do modelo inválido."
                )

            if (
                real != RAIZ_MODELOS
                and
                RAIZ_MODELOS not in real.parents
            ):

                raise HTTPException(
                    403,
                    "Modelo fora da biblioteca permitida."
                )

            if not real.is_file():

                raise HTTPException(
                    400,
                    "O modelo escolhido não existe mais. "
                    "Escolha outro modelo."
                )

            return {
                "id":
                    int(item["id"]),

                "nome":
                    str(
                        item.get(
                            "nome",
                            real.stem
                        )
                    ),

                "caminho":
                    str(real),

                "categoria":
                    categoria,
            }

    raise HTTPException(
        400,
        "O modelo escolhido não está mais disponível."
    )


def resolver_visual_escolhido(
    conf
):

    conteudo=conf.get(
        "selected_content",
        "football"
    )

    layout=conf.get(
        "layout",
        "rivalidade"
    )

    if layout in (
        "individual",
    ):
        layout="rivalidade"

    if layout in (
        "agenda",
    ):
        layout="mix5"

    if conteudo=="ufc":

        capa_categoria="capas_ufc"

        modelo_categoria=(
            "banners_ufc_mix5"
            if layout=="mix5"
            else
            "banners_ufc_rivalidade"
        )

    else:

        capa_categoria="capas_futebol"

        modelo_categoria=(
            "banners_futebol_mix5"
            if layout=="mix5"
            else
            "banners_futebol_rivalidade"
        )

    capa=_item_visual(
        capa_categoria,
        conf.get(
            "selected_capa_id"
        )
    )

    modelo=_item_visual(
        modelo_categoria,
        conf.get(
            "selected_model_id"
        )
    )

    return {
        "_capa_path":
            capa["caminho"],

        "_capa_nome":
            capa["nome"],

        "_capa_categoria":
            capa_categoria,

        "_modelo_path":
            modelo["caminho"],

        "_modelo_nome":
            modelo["nome"],

        "_modelo_categoria":
            modelo_categoria,
    }


class MediaConfig(BaseModel):
 api_key:str=Field(default='',max_length=200)
 leagues:list[int]=Field(default_factory=lambda:list(LEAGUES),min_length=1,max_length=1247)
 timezone:str='America/Sao_Paulo'
 brand:str=Field(default='ATUALIZE',min_length=1,max_length=60)
 title:str=Field(default='Jogos do dia',min_length=1,max_length=60)
 footer:str=Field(default='Confira a programação no aplicativo',max_length=120)
 accent:str=Field(default='#24CFA6',pattern=r'^#[0-9a-fA-F]{6}$')
 background:str=Field(default='#091526',pattern=r'^#[0-9a-fA-F]{6}$')
 logo:str=Field(default='',max_length=3000000)
 remove_logo:bool=False
 format:Literal['story','feed','square','landscape']='story'
 layout:Literal['agenda','individual','rivalidade','mix5']='rivalidade'
 selected_content:Literal['football','ufc']='football'
 selected_capa_id:int|None=None
 selected_model_id:int|None=None
 output_mode:Literal['both','banner','video']='both'
 audio_mode:Literal['none','own','library']='none'
 audio_library_id:str=Field(default='',max_length=180)
 send_telegram_after:bool=False
 video:bool=True
 team_logos:bool=True
 seconds_per_page:int=Field(default=4,ge=3,le=10)
 auto_sync:bool=True
 auto_render:bool=False
 schedule:str=Field(default='06:00',pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')

 # Postagens automáticas pelo @meinformebot.
 telegram_daily_today:bool=False
 telegram_daily_tomorrow:bool=False

 football_preset:Literal['arena','neon','brasil','editorial']='arena'
 football_overlay:bool=True
 football_lighting:Literal['stadium','neon','soft']='stadium'
 football_match_style:Literal['versus','split','scoreboard']='versus'
 football_show_date:bool=True
 football_show_time:bool=True
class MediaProfileSave(BaseModel):
 name:str=Field(min_length=1,max_length=80)

class MediaProfileDate(BaseModel):
 day:date

class ProviderConfig(BaseModel):
 api_key:str=Field(min_length=1,max_length=200)

class EnabledLeaguesConfig(BaseModel):
 leagues:list[int]=Field(default_factory=list,max_length=1247)

class Sync(BaseModel):day:date
class Generate(Sync):
 fixture_ids:list[int]=Field(default_factory=list,max_length=160)

 # ATUALIZE GENERATION SNAPSHOT V2
 # A geração leva explicitamente a seleção atual da tela.
 selected_content:Literal['football','ufc']|None=None
 layout:Literal['agenda','individual','rivalidade','mix5']|None=None
 selected_capa_id:int|None=None
 selected_model_id:int|None=None

 output_mode:Literal['both','banner','video']|None=None
 audio_mode:Literal['none','own','library']|None=None
 audio_library_id:str|None=None
 send_telegram_after:bool|None=None

 video:bool|None=None
 team_logos:bool|None=None
 seconds_per_page:int|None=Field(default=None,ge=3,le=10)
 format:Literal['story','feed','square','landscape']|None=None

SCHEMA='''CREATE TABLE IF NOT EXISTS media_jobs(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),day TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'queued',secret TEXT NOT NULL,result TEXT NOT NULL DEFAULT '{}',created INTEGER NOT NULL,updated INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS media_provider(id INTEGER PRIMARY KEY CHECK(id=1),secret TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS media_jobs_user ON media_jobs(user_id,created);
CREATE TABLE IF NOT EXISTS media_profiles(
 id TEXT PRIMARY KEY,
 user_id TEXT NOT NULL REFERENCES users(id),
 name TEXT NOT NULL,
 config TEXT NOT NULL,
 created INTEGER NOT NULL,
 updated INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS media_profiles_user
 ON media_profiles(user_id,updated);
CREATE TABLE IF NOT EXISTS media_daily(user_id TEXT NOT NULL,day TEXT NOT NULL,job_id TEXT NOT NULL,PRIMARY KEY(user_id,day));
CREATE TABLE IF NOT EXISTS media_telegram_schedule_runs(
 user_id TEXT NOT NULL,
 run_type TEXT NOT NULL,
 run_day TEXT NOT NULL,
 target_day TEXT NOT NULL,
 job_id TEXT NOT NULL DEFAULT '',
 created INTEGER NOT NULL,
 PRIMARY KEY(user_id,run_type,run_day)
);'''

def install(a,get,save,all_docs):
 # ATUALIZE CLIENT MEDIA ASSETS
 from media_client_assets import install as install_client_assets
 install_client_assets(a)
 app=a.app;root=a.DATA/'media';root.mkdir(exist_ok=True,mode=0o700)
 with a.db() as c:c.executescript(SCHEMA)
 def cleanup_media_jobs():
  # ATUALIZE CLEANUP MIDNIGHT V3
  #
  # Regra:
  # ontem e anteriores -> APAGA
  # hoje               -> MANTÉM
  # futuro             -> MANTÉM
  #
  # A limpeza roda pelo worker e também
  # sempre que o cliente abre Meus Arquivos.

  hoje=datetime.now(
   ZoneInfo(
    'America/Sao_Paulo'
   )
  ).date().isoformat()

  with a.db() as c:

   antigos=c.execute(
    "SELECT id,user_id "
    "FROM media_jobs "
    "WHERE status IN ('failed','completed') "
    "AND day<?",
    (
     hoje,
    )
   ).fetchall()

   for r in antigos:

    shutil.rmtree(
     root
     / r['user_id']
     / r['id'],
     ignore_errors=True
    )

    c.execute(
     "DELETE FROM media_jobs "
     "WHERE id=?",
     (
      r['id'],
     )
    )

  return len(
   antigos
  )


 def provider_key(c):
  row=c.execute('SELECT secret FROM media_provider WHERE id=1').fetchone()
  return a.crypt.decrypt(row['secret'].encode()).decode() if row else ''
 def set_provider(c,key):
  secret=a.crypt.encrypt(key.encode()).decode()
  c.execute('INSERT INTO media_provider(id,secret) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET secret=excluded.secret',(secret,))
 def enabled_league_ids(c):
  row=c.execute(
   "SELECT value FROM settings WHERE key='media_enabled_leagues'"
  ).fetchone()

  if not row:
   return list(LEAGUES)

  try:
   ids=json.loads(row['value'])
   if not isinstance(ids,list):
    raise ValueError()
   return sorted({int(x) for x in ids if int(x)>0})
  except Exception:
   return list(LEAGUES)

 def set_enabled_league_ids(c,ids):
  value=json.dumps(
   sorted({int(x) for x in ids if int(x)>0}),
   separators=(',',':')
  )
  c.execute(
   "INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",
   ('media_enabled_leagues',value)
  )


 def league_catalog(c):
  row=c.execute(
   "SELECT value FROM settings WHERE key='media_league_catalog'"
  ).fetchone()

  if not row:
   return []

  try:
   data=json.loads(row['value'])
   if not isinstance(data,list):
    return []
   return data
  except Exception:
   return []

 def set_league_catalog(c,catalog):
  value=json.dumps(
   catalog,
   ensure_ascii=False,
   separators=(',',':')
  )
  c.execute(
   "INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",
   ('media_league_catalog',value)
  )

 def config(c,u):
  result={**MediaConfig().model_dump(),**get(c,u,'football_config','default',{})}
  result['api_key']=provider_key(c)

  enabled=enabled_league_ids(c)
  enabled_set=set(enabled)

  selected=[
   int(x)
   for x in result.get('leagues',[])
   if int(x) in enabled_set
  ]

  # Se a configuração antiga do cliente não possuir mais nenhuma
  # liga permitida, usa as ligas atualmente habilitadas pelo ADM.
  result['leagues']=selected or enabled

  return result
 def save_config(c,u,conf):
  save(c,u,'football_config','default',{k:v for k,v in conf.items() if k!='api_key'})
 @app.get('/admin/media/provider')
 def provider_settings(u=Depends(a.admin)):
  with a.db() as c:return {'configured':bool(provider_key(c))}
 @app.post('/admin/media/provider')
 def provider_save(v:ProviderConfig,u=Depends(a.admin)):
  key=v.api_key.strip()
  if not key:raise HTTPException(400,'Informe a chave da API-Football.')
  with a.db() as c:set_provider(c,key)
  return {'ok':True,'configured':True}

 @app.get('/admin/media/leagues')
 def admin_media_leagues(u=Depends(a.admin)):
  with a.db() as c:
   key=provider_key(c)
   enabled=enabled_league_ids(c)
   leagues=league_catalog(c)

  if not key:
   raise HTTPException(400,'Configure primeiro a chave da API-Football.')

  if not leagues:
   try:
    leagues=fetch_leagues(key)
   except ProviderError as e:
    raise HTTPException(400,str(e))

   with a.db() as c:
    set_league_catalog(c,leagues)

  return {
   'count':len(leagues),
   'enabled':enabled,
   'leagues':leagues
  }

 @app.post('/admin/media/leagues')
 def admin_media_leagues_save(v:EnabledLeaguesConfig,u=Depends(a.admin)):
  if not v.leagues:
   raise HTTPException(400,'Habilite pelo menos uma liga.')

  with a.db() as c:
   key=provider_key(c)
   catalog=league_catalog(c)

  if not key:
   raise HTTPException(400,'Configure primeiro a chave da API-Football.')

  if not catalog:
   raise HTTPException(400,'Carregue primeiro o catálogo de ligas da API-Football.')

  valid={x['id'] for x in catalog}
  selected=set(v.leagues)

  if not selected<=valid:
   raise HTTPException(400,'A seleção contém liga inexistente no catálogo da API-Football.')

  with a.db() as c:
   set_enabled_league_ids(c,selected)

  return {
   'ok':True,
   'enabled_count':len(selected)
  }

 def public(conf):
  with a.db() as c:
   enabled=set(enabled_league_ids(c))
   catalog=league_catalog(c)

  if catalog:
   available={
    int(item['id']):str(item.get('name') or ('Liga '+str(item['id'])))
    for item in catalog
    if int(item.get('id',0)) in enabled
   }
  else:
   available={
    int(lid):name
    for lid,name in LEAGUES.items()
    if int(lid) in enabled
   }

  return {
   **{k:v for k,v in conf.items() if k not in ('api_key','logo','last_attempt')},
   'configured':bool(conf.get('api_key')),
   'has_logo':bool(conf.get('logo')),
   'available_leagues':available,
  }
 def sync(u,day):
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE');conf=config(c,u)
   if not conf.get('api_key'):raise HTTPException(400,'O administrador precisa configurar a API-Football.')
   if conf.get('last_attempt',0)>a.now()-90:raise HTTPException(429,'Aguarde 90 segundos entre consultas para preservar sua cota.')
   conf['last_attempt']=a.now();save_config(c,u,conf)
  try:games,quota=fetch_games(conf['api_key'],day,conf['timezone'],conf['leagues'])
  except ProviderError as e:raise HTTPException(400,str(e))
  with a.db() as c:
   # Guarda canais preenchidos pelo cliente, pois fixtures não informa a transmissão de TV.
   old=get(c,u,'program',day,{'games':[]})['games'];channels={g['id']:g.get('channels',[]) for g in old}
   for g in games:g['channels']=channels.get(g['id'],[])
   save(c,u,'program',day,{'games':games,'provider':'api-football','updated':a.now()})
   save(c,u,'football_games',day,{'games':games,'updated':a.now(),'quota_remaining':quota})
   latest=config(c,u);latest['last_sync']=a.now();latest['last_error']='';latest['quota_remaining']=quota;save_config(c,u,latest)
  return {'count':len(games),'games':games,'quota_remaining':quota}
 def queue(c,u,day,fixture_ids,overrides=None):
  conf=config(c,u)

  # ATUALIZE GENERATION SNAPSHOT V2
  # O que veio no clique de Gerar tem prioridade
  # sobre configuração antiga/perfil anteriormente ativado.
  if overrides:

   permitidos={
    'selected_content',
    'layout',
    'selected_capa_id',
    'selected_model_id',
    'output_mode',
    'audio_mode',
    'audio_library_id',
    'send_telegram_after',
    'video',
    'team_logos',
    'seconds_per_page',
    'format',
   }

   atuais={
    k:v
    for k,v in overrides.items()
    if k in permitidos
    and v is not None
   }

   conf={
    **conf,
    **atuais,
   }

  doc=get(
   c,
   u,
   'football_games',
   day,
   {'games':[]}
  )

  allowed=set(conf.get('leagues',[]))
  games=[g for g in doc['games'] if g['league_id'] in allowed and (not fixture_ids or g['fixture_id'] in fixture_ids)]
  if not games:raise HTTPException(400,'Não há jogos das ligas selecionadas nesta data. Busque a programação primeiro.')
  if len(games)>160:raise HTTPException(400,'Selecione no máximo 160 jogos por geração.')
  if c.execute("SELECT count(*) FROM media_jobs WHERE user_id=? AND status IN ('queued','running')",(u,)).fetchone()[0]>=2:raise HTTPException(409,'Aguarde suas gerações pendentes terminarem.')
  id=a.uid();snapshot={k:v for k,v in conf.items() if k not in ('api_key','last_attempt')}

  snapshot['_user_id']=u

  # O job leva uma fotografia exata da capa/modelo
  # escolhidos no momento da geração.
  snapshot.update(
   resolver_visual_escolhido(
    snapshot
   )
  )

  print(
   '[MEDIA_QUEUE] '
   f'selected_model_id={snapshot.get("selected_model_id")} '
   f'modelo={snapshot.get("_modelo_nome")} '
   f'categoria={snapshot.get("_modelo_categoria")} '
   f'layout={snapshot.get("layout")}',
   flush=True
  )

  if snapshot.get('audio_mode')=='library':
   nome=Path(
    str(
     snapshot.get(
      'audio_library_id',
      ''
     )
    )
   ).name

   if nome:
    p=Path(
     '/opt/infoserversbot/conteudos/audio_biblioteca'
    )/nome

    if p.is_file():
     snapshot['_audio_path']=str(p)

  elif snapshot.get('audio_mode')=='own':

   pasta=a.DATA/'media-client-assets'/str(u)

   if pasta.exists():
    encontrados=[
     p
     for p in pasta.glob('audio.*')
     if p.is_file()
    ]

    if encontrados:
     snapshot['_audio_path']=str(
      encontrados[0]
     )
  c.execute('INSERT INTO media_jobs(id,user_id,day,secret,created,updated) VALUES(?,?,?,?,?,?)',(id,u,day,a.crypt.encrypt(a.pack({'games':games,'config':snapshot}).encode()).decode(),a.now(),a.now()))
  return {'id':id,'games':len(games),'status':'queued'}
 @app.get('/media/config')
 def settings(u=Depends(a.active)):
  with a.db() as c:return public(config(c,u['id']))
 @app.post('/media/config')
 def settings_save(v:MediaConfig,u=Depends(a.active)):
  if v.api_key and u['role']!='admin':raise HTTPException(403,'Somente o administrador pode configurar a API-Football.')
  with a.db() as c:
   enabled=set(enabled_league_ids(c))
  if not set(v.leagues)<=enabled:raise HTTPException(400,'Escolha somente as ligas habilitadas pelo administrador.')
  try:ZoneInfo(v.timezone)
  except Exception:raise HTTPException(400,'Fuso inválido.')
  try:logo=sanitize_logo(v.logo) if v.logo else ''
  except ValueError as e:raise HTTPException(400,str(e))
  with a.db() as c:
   if v.api_key.strip():set_provider(c,v.api_key.strip())
   old=config(c,u['id']);new={**v.model_dump(),'api_key':v.api_key.strip() or old.get('api_key',''),'logo':logo or ('' if v.remove_logo else old.get('logo',''))}
   for k in ('last_attempt','last_sync','quota_remaining'):new[k]=old.get(k,0)
   save_config(c,u['id'],new)
  return {'ok':True,'configured':bool(new['api_key'])}
 @app.post('/media/sync')
 def sync_now(v:Sync,u=Depends(a.active)):return sync(u['id'],v.day.isoformat())
 @app.get('/media/games/{day}')
 def games(day:date,u=Depends(a.active)):
  with a.db() as c:
   conf=config(c,u['id']);doc=get(c,u['id'],'football_games',day.isoformat(),{'games':[]})
   return {**doc,'games':[g for g in doc['games'] if g['league_id'] in set(conf.get('leagues',[]))]}
 @app.post('/media/generate')
 def generate(v:Generate,u=Depends(a.active)):
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE')

   overrides=v.model_dump(
    exclude={
     'day',
     'fixture_ids',
    },
    exclude_none=True
   )

   return queue(
    c,
    u['id'],
    v.day.isoformat(),
    v.fixture_ids,
    overrides
   )

 @app.get('/media/profiles')
 def media_profiles(u=Depends(a.active)):
  with a.db() as c:
   rows=c.execute(
    'SELECT id,name,config,created,updated '
    'FROM media_profiles WHERE user_id=? '
    'ORDER BY updated DESC',
    (u['id'],)
   ).fetchall()

  saida=[]

  for r in rows:
   try:
    conf=json.loads(r['config'])
   except Exception:
    conf={}

   saida.append({
    'id':r['id'],
    'name':r['name'],
    'config':public({
     **MediaConfig().model_dump(),
     **conf,
     'api_key':'',
    }),
    'created':r['created'],
    'updated':r['updated'],
   })

  return saida

 @app.post('/media/profiles')
 def media_profile_save(v:MediaProfileSave,u=Depends(a.active)):
  with a.db() as c:
   conf=config(c,u['id'])

   snapshot={
    k:value
    for k,value in conf.items()
    if k not in (
     'api_key',
     'last_attempt',
     'last_sync',
     'last_error',
     'quota_remaining',
     'logo',
    )
   }

   pid=a.uid()

   c.execute(
    'INSERT INTO media_profiles('
    'id,user_id,name,config,created,updated'
    ') VALUES(?,?,?,?,?,?)',
    (
     pid,
     u['id'],
     v.name.strip(),
     json.dumps(snapshot,ensure_ascii=False),
     a.now(),
     a.now(),
    )
   )

  return {
   'ok':True,
   'id':pid,
   'name':v.name.strip(),
  }

 @app.post('/media/profiles/{profile_id}/activate')
 def media_profile_activate(
  profile_id:str,
  u=Depends(a.active)
 ):
  with a.db() as c:
   row=c.execute(
    'SELECT config FROM media_profiles '
    'WHERE id=? AND user_id=?',
    (
     profile_id,
     u['id'],
    )
   ).fetchone()

   if not row:
    raise HTTPException(
     404,
     'Configuração salva não encontrada.'
    )

   try:
    profile=json.loads(
     row['config']
    )
   except Exception:
    raise HTTPException(
     500,
     'Configuração salva inválida.'
    )

   atual=config(
    c,
    u['id']
   )

   novo={
    **atual,
    **profile,
   }

   save_config(
    c,
    u['id'],
    novo
   )

  return public(
   novo
  )

 @app.post('/media/profiles/{profile_id}/update')
 def media_profile_update(
  profile_id:str,
  v:MediaProfileSave,
  u=Depends(a.active)
 ):

  with a.db() as c:

   existe=c.execute(
    'SELECT id FROM media_profiles '
    'WHERE id=? AND user_id=?',
    (
     profile_id,
     u['id'],
    )
   ).fetchone()

   if not existe:

    raise HTTPException(
     404,
     'Configuração salva não encontrada.'
    )

   conf=config(
    c,
    u['id']
   )

   snapshot={
    k:value
    for k,value in conf.items()
    if k not in (
     'api_key',
     'last_attempt',
     'last_sync',
     'last_error',
     'quota_remaining',
     'logo',
    )
   }

   # Não permitir valores antigos no fluxo novo.
   if snapshot.get('layout') in (
    'agenda',
    'individual',
   ):
    snapshot['layout']='rivalidade'

   c.execute(
    """
    UPDATE media_profiles
    SET
     name=?,
     config=?,
     updated=?
    WHERE id=? AND user_id=?
    """,
    (
     v.name.strip(),
     json.dumps(
      snapshot,
      ensure_ascii=False
     ),
     a.now(),
     profile_id,
     u['id'],
    )
   )

  return {
   'ok':True,
   'id':profile_id,
   'name':v.name.strip(),
  }


 @app.delete('/media/profiles/{profile_id}')
 def media_profile_delete(
  profile_id:str,
  u=Depends(a.active)
 ):
  with a.db() as c:
   cur=c.execute(
    'DELETE FROM media_profiles '
    'WHERE id=? AND user_id=?',
    (
     profile_id,
     u['id'],
    )
   )

  if not cur.rowcount:
   raise HTTPException(
    404,
    'Configuração não encontrada.'
   )

  return {
   'ok':True
  }
 @app.get('/media/jobs')
 def jobs(u=Depends(a.active)):

  cleanup_media_jobs()

  with a.db() as c:

   return [
    {
     **dict(r),
     'result':
      json.loads(
       r['result']
      )
    }
    for r in c.execute(
     'SELECT id,day,status,result,created '
     'FROM media_jobs '
     'WHERE user_id=? '
     'ORDER BY created DESC '
     'LIMIT 100',
     (
      u['id'],
     )
    )
   ]
 @app.delete('/media/jobs/{id}')
 def delete_job(
  id:str,
  u=Depends(a.active)
 ):

  with a.db() as c:

   row=c.execute(
    'SELECT id,user_id '
    'FROM media_jobs '
    'WHERE id=? AND user_id=?',
    (
     id,
     u['id'],
    )
   ).fetchone()

   if not row:

    raise HTTPException(
     404,
     'Geração não encontrada.'
    )

   c.execute(
    'DELETE FROM media_jobs '
    'WHERE id=? AND user_id=?',
    (
     id,
     u['id'],
    )
   )

  shutil.rmtree(
   root
   / u['id']
   / id,
   ignore_errors=True
  )

  return {
   'ok':True
  }


 @app.get('/media/jobs/{id}/file/{filename}')
 def file(id:str,filename:str,u=Depends(a.active)):
  with a.db() as c:r=c.execute("SELECT result FROM media_jobs WHERE id=? AND user_id=? AND status='completed'",(id,u['id'])).fetchone()
  if not r or filename not in json.loads(r['result']).get('files',[]) or Path(filename).name!=filename:raise HTTPException(404,'Arquivo não encontrado.')
  p=root/u['id']/id/filename
  if not p.is_file():raise HTTPException(404,'Arquivo expirado.')
  return FileResponse(p,media_type='application/zip' if filename.endswith('.zip') else 'video/mp4' if filename.endswith('.mp4') else 'image/png',filename=filename,headers={'Cache-Control':'private, no-store'})


 def _telegram_send_generated(user_id,out,files):
  """
  Envia arquivos gerados usando o bot central @meinformebot.
  Uma falha aqui nunca deve invalidar o render.
  """
  import os
  import uuid
  import mimetypes
  import http.client

  token=os.environ.get(
   'MEDIA_TELEGRAM_BOT_TOKEN',
   ''
  ).strip()

  if not token:
   return False,'bot central não configurado'

  with a.db() as c:
   row_tg=c.execute(
    "SELECT chat_id FROM media_telegram_client "
    "WHERE user_id=?",
    (user_id,)
   ).fetchone()

  if not row_tg or not str(row_tg['chat_id']).strip():
   return False,'destino Telegram não configurado'

  chat_id=str(row_tg['chat_id']).strip()
  enviados=0

  for name in files:
   name=str(name)

   # Nunca envia o pacote ZIP.
   if name.lower().endswith('.zip'):
    continue

   path=out/name

   if not path.is_file():
    continue

   ext=path.suffix.lower()

   if ext in ('.png','.jpg','.jpeg','.webp'):
    method='sendPhoto'
    field='photo'
   elif ext=='.mp4':
    method='sendVideo'
    field='video'
   else:
    continue

   boundary='----Atualize'+uuid.uuid4().hex
   mime=mimetypes.guess_type(path.name)[0] or 'application/octet-stream'

   parts=[]

   parts.append(
    (
     '--'+boundary+'\r\n'
     'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
     +chat_id+'\r\n'
    ).encode()
   )

   parts.append(
    (
     '--'+boundary+'\r\n'
     'Content-Disposition: form-data; '
     f'name="{field}"; filename="{path.name}"\r\n'
     f'Content-Type: {mime}\r\n\r\n'
    ).encode()
   )

   parts.append(path.read_bytes())
   parts.append(b'\r\n')
   parts.append(
    ('--'+boundary+'--\r\n').encode()
   )

   payload=b''.join(parts)

   conn=http.client.HTTPSConnection(
    'api.telegram.org',
    timeout=120
   )

   try:
    conn.request(
     'POST',
     f'/bot{token}/{method}',
     body=payload,
     headers={
      'Content-Type':
       'multipart/form-data; boundary='+boundary,
      'Content-Length':
       str(len(payload))
     }
    )

    resp=conn.getresponse()
    raw=resp.read()

    try:
     resposta=json.loads(
      raw.decode('utf-8','replace')
     )
    except Exception:
     resposta={}

    if resp.status!=200 or not resposta.get('ok'):
     return False,str(
      resposta.get(
       'description',
       'erro HTTP '+str(resp.status)
      )
     )

    enviados+=1

   except Exception as e:
    return False,str(e)

   finally:
    conn.close()

  if enviados==0:
   return False,'nenhum arquivo compatível para enviar'

  return True,f'{enviados} arquivo(s) enviado(s)'

 def _telegram_schedule_queue(
  user_id,
  conf,
  run_type,
  run_day,
  target_day
 ):
  # Reserva primeiro a execução para impedir duplicidade,
  # pois o worker roda a cada poucos segundos.
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE')

   existe=c.execute(
    'SELECT 1 FROM media_telegram_schedule_runs '
    'WHERE user_id=? AND run_type=? AND run_day=?',
    (
     user_id,
     run_type,
     run_day,
    )
   ).fetchone()

   if existe:
    return

   c.execute(
    'INSERT INTO media_telegram_schedule_runs'
    '(user_id,run_type,run_day,target_day,job_id,created) '
    'VALUES(?,?,?,?,?,?)',
    (
     user_id,
     run_type,
     run_day,
     target_day,
     '',
     a.now(),
    )
   )

  try:
   # Busca a programação da data antes de gerar.
   sync(
    user_id,
    target_day
   )

   with a.db() as c:
    c.execute('BEGIN IMMEDIATE')

    result=queue(
     c,
     user_id,
     target_day,
     [],
     {
      'send_telegram_after':True
     }
    )

    c.execute(
     'UPDATE media_telegram_schedule_runs '
     'SET job_id=? '
     'WHERE user_id=? AND run_type=? AND run_day=?',
     (
      result['id'],
      user_id,
      run_type,
      run_day,
     )
    )

   print(
    '[TELEGRAM_SCHEDULE] '
    +run_type
    +' user='
    +str(user_id)
    +' target='
    +target_day
    +' job='
    +str(result['id']),
    flush=True
   )

  except HTTPException as exc:
   detalhe=str(exc.detail)

   # Se a programação foi sincronizada corretamente,
   # mas não existem jogos, considera o horário concluído.
   sem_jogos=(
    exc.status_code==400
    and detalhe.startswith(
     'Não há jogos das ligas selecionadas nesta data.'
    )
   )

   # 429, falha da API, configuração temporariamente inválida
   # etc. liberam a reserva para nova tentativa do worker.
   if not sem_jogos:
    with a.db() as c:
     c.execute(
      'DELETE FROM media_telegram_schedule_runs '
      'WHERE user_id=? AND run_type=? AND run_day=? '
      "AND job_id=''",
      (
       user_id,
       run_type,
       run_day,
      )
     )

   print(
    '[TELEGRAM_SCHEDULE] '
    +run_type
    +' user='
    +str(user_id)
    +' target='
    +target_day
    +(' sem_jogos=' if sem_jogos else ' tentativa_adiada=')
    +detalhe,
    flush=True
   )

  except Exception as exc:
   # Erro inesperado também deve permitir nova tentativa.
   with a.db() as c:
    c.execute(
     'DELETE FROM media_telegram_schedule_runs '
     'WHERE user_id=? AND run_type=? AND run_day=? '
     "AND job_id=''",
     (
      user_id,
      run_type,
      run_day,
     )
    )

   print(
    '[TELEGRAM_SCHEDULE] '
    +run_type
    +' user='
    +str(user_id)
    +' target='
    +target_day
    +' tentativa_adiada='
    +type(exc).__name__,
    flush=True
   )


 def tick():

  cleanup_media_jobs()
  # WORKER CLEANUP

  # Apenas o worker de mídia chama este método; processamento separado das cobranças e envios.
  with a.db() as c:users=[dict(r) for r in c.execute("SELECT * FROM users WHERE role='admin' OR (blocked=0 AND expires>? AND NOT EXISTS (SELECT 1 FROM financial_holds h WHERE h.user_id=users.id))",(a.now(),))]
  for u in users:
   with a.db() as c:conf=config(c,u['id'])
   if not conf.get('api_key'):continue
   agora_cliente=datetime.now(
    ZoneInfo(conf['timezone'])
   )

   day=agora_cliente.date().isoformat()
   hora=agora_cliente.strftime('%H:%M')

   # 08:00 - publica os jogos do próprio dia.
   if (
    conf.get('telegram_daily_today')
    and hora>='08:00'
   ):
    _telegram_schedule_queue(
     u['id'],
     conf,
     'today_0800',
     day,
     day
    )

   # 19:00 - publica antecipadamente os jogos de amanhã.
   if (
    conf.get('telegram_daily_tomorrow')
    and hora>='19:00'
   ):
    amanha=(
     agora_cliente.date()
     +timedelta(days=1)
    ).isoformat()

    _telegram_schedule_queue(
     u['id'],
     conf,
     'tomorrow_1900',
     day,
     amanha
    )

   if conf.get('auto_sync') and conf.get('last_attempt',0)<=a.now()-3600:
    try:sync(u['id'],day)
    except Exception:
     with a.db() as c:
      conf=config(c,u['id']);conf['last_error']='Não foi possível atualizar a API-Football. Confira chave, cota e plano.';save_config(c,u['id'],conf)
   if conf.get('auto_render') and datetime.now(ZoneInfo(conf['timezone'])).strftime('%H:%M')>=conf['schedule']:
    with a.db() as c:
     c.execute('BEGIN IMMEDIATE')
     if not c.execute('SELECT 1 FROM media_daily WHERE user_id=? AND day=?',(u['id'],day)).fetchone():
      try:
       result=queue(c,u['id'],day,[]);c.execute('INSERT INTO media_daily VALUES(?,?,?)',(u['id'],day,result['id']))
      except HTTPException:pass
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE')
   # Workers encerrados não deixam a fila travada; tarefa incompleta vira falha, sem servir arquivo parcial.
   c.execute("UPDATE media_jobs SET status='failed',result=? WHERE status='running' AND updated<?",(a.pack({'message':'Processamento interrompido. Solicite uma nova geração.'}),a.now()-1800))
   row=c.execute("SELECT m.* FROM media_jobs m JOIN users u ON u.id=m.user_id WHERE m.status='queued' AND (u.role='admin' OR (u.blocked=0 AND u.expires>? AND NOT EXISTS (SELECT 1 FROM financial_holds h WHERE h.user_id=u.id))) ORDER BY m.created LIMIT 1",(a.now(),)).fetchone()
   if row:c.execute("UPDATE media_jobs SET status='running',updated=? WHERE id=?",(a.now(),row['id']))
  if row:
   out=root/row['user_id']/row['id']
   try:
    from media_render import render
    data=json.loads(a.crypt.decrypt(row['secret'].encode()))
    def progress(n):
     with a.db() as c:c.execute('UPDATE media_jobs SET updated=?,result=? WHERE id=?',(a.now(),a.pack({'steps':n,'message':'Renderizando banners e vídeos…'}),row['id']))
    if 'studio' in data:
     from studio_render import render as render_studio
     from studio import Document
     with a.db() as c:resources=a.studio_resolve(c,row['user_id'],Document.model_validate(data['studio']))
     files=render_studio(data['studio'],out,resources,progress)
    else:
     conf_job=data['config']

     if not conf_job.get('_modelo_path'):
      raise RuntimeError(
       'Job sem modelo selecionado. '
       'Renderização genérica bloqueada.'
      )

     # CANVA: canais automaticos antes da renderizacao.
     if conf_job.get("_modelo_categoria") in ("banners_futebol_rivalidade", "banners_futebol_mix5"):
      import subprocess as _canva_subprocess
      try:
       processo = _canva_subprocess.run(
        ["/usr/bin/python3",
         "/opt/xui-gestor-teste/xui-gestor/service/canva_channel_adapter.py"],
        input=json.dumps({
         "date": row["day"],
         "games": data["games"]
        }),
        text=True,
        capture_output=True,
        timeout=110,
        check=True
       )
       resposta = json.loads(processo.stdout)
       encontrados = resposta["games"]

       if len(encontrados) != len(data["games"]):
        raise ValueError("Quantidade de jogos divergente")

       for jogo, resultado in zip(data["games"], encontrados):
        if not jogo.get("channels"):
         jogo["channels"] = resultado.get("channels", [])

       print("[CANVA_CHANNELS] consulta concluida", flush=True)
      except Exception as exc:
       print(
        "[CANVA_CHANNELS] consulta indisponivel:",
        type(exc).__name__,
        flush=True
       )

     files=render(
      data['games'],
      conf_job,
      row['day'],
      out,
      root/'badge-cache',
      progress
     )
    import zipfile
    with zipfile.ZipFile(out/'pacote.zip','w',zipfile.ZIP_STORED) as z:
     for name in files:z.write(out/name,name)
    files.append('pacote.zip')

    telegram_ok=None
    telegram_info=None

    if (
     'studio' not in data
     and conf_job.get('send_telegram_after')
    ):
     try:
      telegram_ok,telegram_info=_telegram_send_generated(
       row['user_id'],
       out,
       files
      )
     except Exception as e:
      telegram_ok=False
      telegram_info=str(e)

    resultado={
     'files':files,
     'games':len(data.get('games',[])),
     'message':'Arquivos prontos para baixar.'
    }

    if telegram_ok is True:
     resultado['telegram_sent']=True
     resultado['telegram_message']=telegram_info
    elif telegram_ok is False:
     resultado['telegram_sent']=False
     resultado['telegram_message']=telegram_info

    with a.db() as c:
     c.execute(
      "UPDATE media_jobs SET status='completed',result=?,updated=? WHERE id=?",
      (
       a.pack(resultado),
       a.now(),
       row['id']
      )
     )
   except Exception as exc:
    print(
     "[MEDIA_JOB_ERROR]",
     type(exc).__name__,
     str(exc)[:800],
     flush=True
    )
    shutil.rmtree(out,ignore_errors=True)
    with a.db() as c:c.execute("UPDATE media_jobs SET status='failed',result=?,updated=? WHERE id=?",(a.pack({'message':'Não foi possível renderizar. Confira o serviço de mídia, dependências e espaço em disco.'}),a.now(),row['id']))
  # ATUALIZE CLEANUP DIARIO V2
  # Mantém hoje e conteúdos futuros.
  # Remove trabalhos concluídos/falhos cuja DATA DO CONTEÚDO já passou.
  hoje_limpeza=datetime.now(
   ZoneInfo('America/Sao_Paulo')
  ).date().isoformat()

  with a.db() as c:
   old=c.execute(
    "SELECT id,user_id FROM media_jobs "
    "WHERE status IN ('failed','completed') "
    "AND day<?",
    (hoje_limpeza,)
   ).fetchall()

   for r in old:
    shutil.rmtree(
     root/r['user_id']/r['id'],
     ignore_errors=True
    )
    c.execute(
     'DELETE FROM media_jobs WHERE id=?',
     (r['id'],)
    )
 from studio import install as install_studio
 install_studio(a,get,save)
 return tick
