"""Módulos do gerador adaptados ao SaaS; todos os documentos são por cliente."""
import io,json,re,zipfile
from datetime import datetime,timedelta,date
from zoneinfo import ZoneInfo
from typing import Literal
from pathlib import Path
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from sports_core import fetch_public,read_m3u,m3u,parse_games,generate,safe_url
from jogos_preview import preview as jogos_preview_r5
from fonte_jogos import plan
from jogos_preview import short

class Playlist(BaseModel):
    name:str=Field(min_length=2,max_length=100)
    url:str=Field(default='',max_length=4000)
    text:str=Field(default='',max_length=20*1024*1024)
class Mapping(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    aliases:list[str]=Field(default_factory=list,max_length=50)
    entry_ids:list[str]=Field(max_length=30)
class Destination(BaseModel):
    name:str=Field(min_length=2,max_length=100)
    server_id:str
    xui_server_id:int=Field(ge=1)
    bouquet_ids:list[int]=Field(default_factory=list,max_length=50)
    playlist_ids:list[str]=Field(min_length=1,max_length=10)
    category:str=Field(default='Jogos do Dia',min_length=1,max_length=100)
    logo:str=Field(default='',max_length=4000)
    max_channels:int=Field(default=3,ge=1,le=10)
    quality:Literal['AUTO','FHD','HD','SD']='FHD'
    leagues:list[str]=Field(default_factory=list,max_length=100)
    teams:list[str]=Field(default_factory=list,max_length=100)
    direct_source:bool=False
    on_demand:bool=True
    enabled:bool=False
    schedule:str=Field(default='00:30',pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')
    tomorrow:bool=False
    timezone:str='America/Sao_Paulo'
    feed_url:str=Field(default='',max_length=4000)
    require_all_channels:bool=True
class Program(BaseModel):
    day:date
    text:str=Field(default='',max_length=4*1024*1024)
    url:str=Field(default='',max_length=4000)
class JogosPreviewRequest(BaseModel):
    server_id:str=Field(min_length=1,max_length=100)
    day:date
    playlist_ids:list[str]=Field(min_length=1,max_length=10)
    qualities:list[Literal['4K','FHD','HD','SD']]=Field(default_factory=list,max_length=4)
    name_prefix:str=Field(default='',max_length=60)
    aliases:dict[str,str]=Field(default_factory=dict)
    default_image:str=Field(default='',max_length=4000)


# R27: configuração persistida por cliente, separada dos destinos antigos.
class JogosFonteConfig(BaseModel):
    server_id:str=Field(min_length=1,max_length=100)
    playlist_id:str=Field(min_length=1,max_length=100)
    xui_server_id:int=Field(ge=1)
    bouquet_ids:list[int]=Field(min_length=1,max_length=50)
    mode:Literal['live','direct']='live'
    qualities:list[Literal['SD','HD','FHD','4K']]=Field(min_length=1,max_length=4)
    global_logo:str=Field(default='',max_length=4000)
    mapping:dict[str,dict[str,str]]=Field(default_factory=dict)
    aliases:dict[str,str]=Field(default_factory=dict)
    enabled:bool=False
    schedule:str='00:30'
    timezone:str='America/Sao_Paulo'


# R29: teste real isolado, um canal por confirmação. Nunca substitui jogos anteriores.
class R29Single(BaseModel):
    config:JogosFonteConfig
    day:date
    game_id:str=Field(min_length=1,max_length=120)
    quality:Literal['SD','HD','FHD','4K']
    confirmed:bool=False

class ToolJob(BaseModel):
    server_id:str
    operation:Literal['search','rename','logos','domain','source_order','epg','empty_categories','restore','top_movies']
    ids:list[int]=Field(default_factory=list,max_length=300)
    query:str=Field(default='',max_length=100)
    find:str=Field(default='',max_length=4000)
    replace:str=Field(default='',max_length=4000)
    epg_id:int=Field(default=0,ge=0)
    channel_id:str=Field(default='',max_length=255)
    bouquet_id:int=Field(default=0,ge=0)
    preview_job_id:str=''
    apply:bool=False


# R30: fallback apenas de SIGLA, não infere emissora ou URL de transmissão.
def _r30_team_code(team,aliases):
    try:
        return short(team,aliases)
    except ValueError:
        return _r30_abbreviation(team)

def _r30_abbreviation(team):
    import re,unicodedata
    name=unicodedata.normalize('NFKD',str(team or '')).encode('ascii','ignore').decode().upper()
    tokens=re.findall(r'[A-Z0-9]+',name)
    ignore={'FC','SC','AC','CF','EC','AFC','CLUB','CLUBE','FOOTBALL','FUTEBOL','DE','DA','DO','DOS','THE'}
    words=[x for x in tokens if x not in ignore] or tokens
    if not words:raise ValueError('Time sem nome: revisar partida')
    result=(words[0][:3] if len(words[0])>=3 else ''.join(w[0] for w in words[:4]))
    result=re.sub('[^A-Z0-9]','',result)
    if len(result)<2:result=(''.join(words))[:3]
    if len(result)<2:raise ValueError('Nome de time insuficiente para sigla: '+str(team))
    return result[:6]

def install(a):
    app=a.app
    with a.db() as c:c.executescript(Path(__file__).with_name('sports_schema.sql').read_text())
    def get(c,u,kind,id,default=None):
        r=c.execute('SELECT secret FROM sports_docs WHERE user_id=? AND kind=? AND id=?',(u,kind,id)).fetchone()
        if r:return json.loads(a.crypt.decrypt(r['secret'].encode()))
        if default is not None:return default
        raise HTTPException(404,'Registro não encontrado.')
    def save(c,u,kind,id,value):
        c.execute('INSERT INTO sports_docs VALUES(?,?,?,?,?) ON CONFLICT(user_id,kind,id) DO UPDATE SET secret=excluded.secret,updated=excluded.updated',(u,kind,id,a.crypt.encrypt(a.pack(value).encode()).decode(),a.now()))
    def all_docs(c,u,kind):
        return [{'id':r['id'],**json.loads(a.crypt.decrypt(r['secret'].encode()))} for r in c.execute('SELECT * FROM sports_docs WHERE user_id=? AND kind=? ORDER BY updated DESC',(u,kind))]
    def entries(c,u,ids):
        out=[]
        for id in ids:out.extend(get(c,u,'playlist',id)['entries'])
        return out
    def enqueue(c,u,server,kind,payload):
        a.owned(c,'servers',server,{'id':u})
        j=a.uid();c.execute('INSERT INTO jobs(id,user_id,server_id,kind,created) VALUES(?,?,?,?,?)',(j,u,server,kind,a.now()))
        c.execute('INSERT INTO extension_jobs VALUES(?,?)',(j,a.crypt.encrypt(a.pack(payload).encode()).decode()))
        return j
    def preview(c,u,d,day):
        games=get(c,u,'program',day)['games']
        items,missing=generate(games,entries(c,u,d['playlist_ids']),all_docs(c,u,'mapping'),d)
        return {'entries':items,'missing':missing,'total':len(items),'text':'\n'.join(f'{g["time"]} • {g["home"]} x {g["away"]} | {g["league"]} | {", ".join(g["channels"])}' for g in games),'m3u':m3u(items)}
    def send(c,u,d,day):
        r=preview(c,u,d,day)
        if not r['entries']:raise HTTPException(409,'Nenhum canal mapeado. Confira a prévia.')
        if r['missing'] and d['require_all_channels']:raise HTTPException(409,'Há jogos sem canais. Complete os mapeamentos ou permita envio parcial no destino.')
        pending=c.execute("SELECT j.id FROM jobs j JOIN extension_jobs e ON e.job_id=j.id WHERE j.user_id=? AND j.server_id=? AND j.kind='games' AND j.status IN ('queued','running')",(u,d['server_id'])).fetchone()
        if pending:raise HTTPException(409,'Já existe um envio de jogos pendente neste servidor.')
        payload={'source_id':'games-'+d['id']+'-'+day,'destination_id':d['id'],'day':day,'entries':r['entries'],'options':{'server_id':d['xui_server_id'],'bouquet_ids':d['bouquet_ids'],'direct_source':d['direct_source'],'on_demand':d['on_demand'],'content_type':'live','create_categories':True,'use_tmdb':False,'allow_adult':False}}
        j=enqueue(c,u,d['server_id'],'games',payload)
        save(c,u,'history',j,{'day':day,'destination':d['name'],'total':r['total'],'m3u':r['m3u'],'created':a.now()})
        # Limita o histórico cifrado. Jobs seguem o histórico normal do Gestor.
        old=c.execute("SELECT id FROM sports_docs WHERE user_id=? AND kind='history' ORDER BY updated DESC LIMIT -1 OFFSET 100",(u,)).fetchall()
        for row in old:c.execute("DELETE FROM sports_docs WHERE user_id=? AND kind='history' AND id=?",(u,row['id']))
        return {'id':j,'total':r['total']}
    def source_text(text,url):
        if text:return text
        if not url:raise HTTPException(400,'Envie o arquivo/conteúdo ou informe a URL da fonte.')
        try:return fetch_public(url)
        except Exception:raise HTTPException(400,'Não foi possível ler a fonte pública. Confira a URL e o formato.')

    @app.get('/sports/playlists')
    def playlists(u=Depends(a.active)):
        with a.db() as c:return [{'id':x['id'],'name':x['name'],'count':len(x['entries']),'groups':sorted({e['group'] for e in x['entries']}),'remote':bool(x['url'])} for x in all_docs(c,u['id'],'playlist')]
    @app.post('/sports/playlists')
    def add_playlist(v:Playlist,u=Depends(a.active)):
        try:es=read_m3u(source_text(v.text,v.url))
        except ValueError as e:raise HTTPException(400,str(e))
        with a.db() as c:
            if c.execute("SELECT count(*) FROM sports_docs WHERE user_id=? AND kind='playlist'",(u['id'],)).fetchone()[0]>=20:raise HTTPException(400,'Limite de 20 listas por conta; remova uma lista antes de adicionar.')
            id=a.uid();save(c,u['id'],'playlist',id,{'name':v.name,'url':v.url,'entries':es})
        return {'id':id,'count':len(es)}
    @app.post('/sports/playlists/{id}/refresh')
    def refresh(id:str,u=Depends(a.active)):
        with a.db() as c:p=get(c,u['id'],'playlist',id)
        try:p['entries']=read_m3u(source_text('',p['url']))
        except ValueError as e:raise HTTPException(400,str(e))
        with a.db() as c:
            get(c,u['id'],'playlist',id);save(c,u['id'],'playlist',id,p)
        return {'count':len(p['entries'])}
    @app.get('/sports/playlists/{id}/entries')
    def list_entries(id:str,q:str='',u=Depends(a.active)):
        with a.db() as c:p=get(c,u['id'],'playlist',id)
        return [{k:v for k,v in e.items() if k!='url'} for e in p['entries'] if q.casefold() in (e['name']+' '+e['group']).casefold()][:300]
    @app.post('/sports/playlists/{id}/export')
    def export(id:str,groups:list[str],u=Depends(a.active)):
        with a.db() as c:p=get(c,u['id'],'playlist',id)
        es=[e for e in p['entries'] if not groups or e['group'] in groups]
        return {'m3u':m3u(es),'groups':{g:m3u([e for e in es if e['group']==g]) for g in sorted({e['group'] for e in es})}}
    @app.delete('/sports/playlists/{id}')
    def delete_playlist(id:str,u=Depends(a.active)):
        with a.db() as c:
            get(c,u['id'],'playlist',id)
            if any(id in d['playlist_ids'] for d in all_docs(c,u['id'],'destination')):raise HTTPException(409,'A lista está vinculada a um destino. Edite ou remova o destino primeiro.')
            c.execute("DELETE FROM sports_docs WHERE user_id=? AND kind='playlist' AND id=?",(u['id'],id))
        return {'ok':True}
    @app.get('/sports/mappings')
    def mappings(u=Depends(a.active)):
        with a.db() as c:return all_docs(c,u['id'],'mapping')
    @app.post('/sports/mappings')
    def map_channel(v:Mapping,u=Depends(a.active)):
        with a.db() as c:
            valid={e['id'] for p in all_docs(c,u['id'],'playlist') for e in p['entries']}
            if not set(v.entry_ids)<=valid:raise HTTPException(400,'Selecione canais das suas listas.')
            id=a.digest(v.name.casefold());save(c,u['id'],'mapping',id,v.model_dump())
        return {'id':id}
    @app.delete('/sports/mappings/{id}')
    def delete_map(id:str,u=Depends(a.active)):
        with a.db() as c:
            get(c,u['id'],'mapping',id);c.execute("DELETE FROM sports_docs WHERE user_id=? AND kind='mapping' AND id=?",(u['id'],id))
        return {'ok':True}
    @app.post('/sports/program')
    def program(v:Program,u=Depends(a.active)):
        try:games=parse_games(source_text(v.text,v.url),v.day.isoformat())
        except ValueError as e:raise HTTPException(400,str(e))
        with a.db() as c:save(c,u['id'],'program',v.day.isoformat(),{'games':games})
        return {'count':len(games)}
    # R28: busca opcional de emissoras no gerador de capas.
    @app.post('/sports/jogos/emissoras/consultar/{day}')
    def consultar_emissoras(day:date,u=Depends(a.active)):
        import subprocess,sys
        with a.db() as c:
            stored=get(c,u['id'],'program',day.isoformat(),{'games':[]})
            games=stored.get('games',[])
        if not games:raise HTTPException(409,'Importe a programação de jogos desta data primeiro.')
        if len(games)>120:raise HTTPException(400,'Limite de 120 jogos por consulta.')
        safe=[{'id':str(g.get('id','')),'casa':g.get('home',''),'fora':g.get('away',''),
               'horario':g.get('time',''),'canais':g.get('channels',[]),
               'home':g.get('home',''),'away':g.get('away',''),'time':g.get('time',''),
               'channels':g.get('channels',[])} for g in games]
        script=Path(__file__).with_name('emissoras_runner.py')
        try:
            out=subprocess.run([sys.executable,str(script),day.isoformat()],input=json.dumps(safe),text=True,
                               capture_output=True,timeout=65,check=True)
            found=json.loads(out.stdout)
        except subprocess.TimeoutExpired:
            raise HTTPException(504,'Consulta demorou demais. Tente novamente mais tarde ou use o mapeamento manual.')
        except Exception:
            raise HTTPException(503,'Serviço de emissoras indisponível. Mapeamento manual permanece disponível.')
        if len(found)!=len(games):raise HTTPException(503,'Resultado incompleto; programação preservada.')
        enriched=0
        for game,new in zip(games,found):
            before=list(game.get('channels') or [])
            extra=new.get('canais') or new.get('channels') or []
            if not isinstance(extra,list):continue
            clean=[str(ch).strip()[:120] for ch in extra if isinstance(ch,str) and str(ch).strip()][:8]
            merged=list(dict.fromkeys(before+clean))
            if merged!=before:
                game['channels']=merged
                game['channel_source']='gerador_capas'
                enriched+=1
        if enriched:
            with a.db() as c:
                save(c,u['id'],'program',day.isoformat(),{'games':games})
        return {'day':day.isoformat(),'total_games':len(games),'enriched':enriched,
                'games':games,'notice':'Emissoras identificadas. Confira fontes HD/FHD antes de gerar a prévia.'}

    @app.get('/sports/program/{day}')
    def read_program(day:date,u=Depends(a.active)):
        with a.db() as c:return get(c,u['id'],'program',day.isoformat(),{'games':[]})
    @app.post('/sports/jogos/preview')
    def jogos_preview(v:JogosPreviewRequest,u=Depends(a.active)):
        # Somente leitura: não cria jobs, streams nem categorias no XUI.
        with a.db() as c:
            srv=a.owned(c,'servers',v.server_id,u)
            try: inv=json.loads(srv['inventory'] or '{}')
            except (ValueError,TypeError): inv={}
            games=get(c,u['id'],'program',v.day.isoformat(),{'games':[]})['games']
            if not games:raise HTTPException(409,'Nenhuma programação cadastrada para esta data. Importe sua programação da API primeiro.')
            sources=entries(c,u['id'],v.playlist_ids)
            # São entradas da lista M3U cadastrada, NÃO são IDs de streams do banco XUI.
            channels=[{'id':item['id'],'name':item['name'],'stream_icon':item.get('icon','')} for item in sources]
            categories=inv.get('categories',[])
            if not isinstance(categories,list): categories=[]
            if len(v.qualities)!=len(set(v.qualities)):
                raise HTTPException(400,'Qualidades repetidas.')
            if not v.qualities:
                raise HTTPException(400,'Selecione pelo menos uma qualidade.')
            selection={str(g.get('id','')):{'qualities':v.qualities} for g in games}
            try: result=jogos_preview_r5(games,channels,categories,selection,v.aliases,v.default_image,v.name_prefix)
            except ValueError as exc:raise HTTPException(400,str(exc))
            result['source_type']='playlist_m3u'
            result['can_apply']=False  # Bloqueado até existir inventário real e duplicação segura pelo agente.
            result['notice']='Prévia baseada nas listas M3U do usuário. IDs de origem NÃO correspondem aos IDs de streams do XUI. Nenhum canal será criado nesta versão.'
            return result

    # R27: fonte M3U/Xtream é a origem, XUI é destino.
    def _r27_validate(c,u,v):
        srv=a.owned(c,'servers',v.server_id,u)
        try:inv=json.loads(srv['inventory'] or '{}')
        except (ValueError,TypeError):inv={}
        if v.schedule!='00:30' or v.timezone!='America/Sao_Paulo':
            raise HTTPException(400,'Agendamento disponível: 00:30 horário de Brasília.')
        if len(v.qualities)!=len(set(v.qualities)):
            raise HTTPException(400,'Qualidades repetidas.')
        server_ids={int(x['id']) for x in inv.get('servers',[]) if str(x.get('id','')).isdigit()}
        bouquet_ids={int(x['id']) for x in inv.get('bouquets',[]) if str(x.get('id','')).isdigit()}
        if v.xui_server_id not in server_ids:raise HTTPException(409,'LB não consta no inventário do XUI; sincronize o agente.')
        if not set(v.bouquet_ids)<=bouquet_ids:raise HTTPException(409,'Bouquet não consta no inventário do XUI.')
        src=get(c,u['id'],'playlist',v.playlist_id)
        if not src.get('entries'):raise HTTPException(409,'Fonte sem canais disponíveis.')
        if len(v.mapping)>3000:raise HTTPException(400,'Mapeamentos excedem o limite.')
        return srv, inv, src

    @app.get('/sports/jogos/fonte/config')
    def jogos_fonte_config(u=Depends(a.active)):
        with a.db() as c:return get(c,u['id'],'jogos_fonte_config','default',{})

    @app.post('/sports/jogos/fonte/config')
    def save_jogos_fonte(v:JogosFonteConfig,u=Depends(a.active)):
        with a.db() as c:
            _r27_validate(c,u,v)
            conf=v.model_dump()
            # Configuração de origem, mapeamentos e destino cifrados, por cliente.
            save(c,u['id'],'jogos_fonte_config','default',conf)
        return {'ok':True,'saved':True,'automatic_execution_enabled':False}

    @app.post('/sports/jogos/fonte/preview')
    def jogos_fonte_preview(v:JogosFonteConfig,day:date,u=Depends(a.active)):
        with a.db() as c:
            _,inv,src=_r27_validate(c,u,v)
            games=get(c,u['id'],'program',day.isoformat(),{'games':[]}).get('games',[])
            if not games:raise HTTPException(409,'Sem programação nesta data. Importe os jogos primeiro.')
            prepared=[]
            for g in games:
                ident=str(g['id'])
                home=_r30_team_code(g['home'],v.aliases)
                away=_r30_team_code(g['away'],v.aliases)
                prepared.append({'id':ident,'home_code':home,'away_code':away,'time':g['time'],'channels':g.get('channels',[]),
                                 'home':g['home'],'away':g['away']})
            try:result=plan(prepared,src['entries'],inv.get('categories',[]),
                           qualities=tuple(v.qualities),mapping=v.mapping,global_logo=v.global_logo,
                           xui_server_id=v.xui_server_id,mode=v.mode)
            except ValueError as exc:raise HTTPException(400,str(exc))
            # Não expor links IPTV/credenciais ao navegador na prévia.
            public=[{k:value for k,value in row.items() if k!='source_url'} for row in result['entries']]
            counts={q:sum(e['quality']==q for e in public) for q in v.qualities}
            return {'day':day.isoformat(),'total_games':len(prepared),'total_channels':len(public),
                    'by_quality':counts,'entries':public,'review':result['review'],
                    'category_id':result['category_id'],'category_action':result['category_action'],
                    'mode':v.mode,'server_id':v.server_id,'xui_server_id':v.xui_server_id,
                    'bouquet_ids':v.bouquet_ids,'can_apply':False,
                    'notice':'Prévia real da fonte cadastrada. Envio ainda bloqueado até executor XUI homologado.'}

    @app.post('/sports/jogos/fonte/teste-um-canal')
    def r29_single(v:R29Single,u=Depends(a.active)):
        if not v.confirmed:raise HTTPException(400,'Confirme o envio real de UM canal.')
        with a.db() as c:
            c.execute('BEGIN IMMEDIATE')
            srv,inv,src=_r27_validate(c,u,v.config)
            if not inv.get('extensions') or not inv.get('schema_ok'):
                raise HTTPException(409,'Agente ainda não tem executor games ativo; sincronize o agente.')
            if not inv.get('single_channel_test_enabled'):
                raise HTTPException(409,'Agente ainda não suporta autorização de UM canal pelo painel. Aguarde o upgrade assinado R35.2; não habilite importações em massa.')
            # O executor pode gravar sem ativar o processo de reprodução.
            if not inv.get('activation_configured'):
                raise HTTPException(409,'Ativação das transmissões não configurada no agente. Não vamos criar canal inativo sem aviso.')
            game_docs=get(c,u['id'],'program',v.day.isoformat(),{'games':[]}).get('games',[])
            games=[]
            for g in game_docs:
                home=_r30_team_code(g['home'],v.config.aliases)
                away=_r30_team_code(g['away'],v.config.aliases)
                games.append({'id':str(g['id']),'home_code':home,'away_code':away,
                              'time':g['time'],'channels':g.get('channels',[]),
                              'home':g['home'],'away':g['away']})
            games=[g for g in games if g['id']==v.game_id]
            if len(games)!=1:raise HTTPException(404,'Jogo selecionado não está na programação salva.')
            try:
                prepared=plan(games,src['entries'],inv.get('categories',[]),
                          qualities=tuple(v.config.qualities),mapping=v.config.mapping,
                          global_logo=v.config.global_logo,xui_server_id=v.config.xui_server_id,
                          mode=v.config.mode)
            except ValueError as exc:raise HTTPException(409,str(exc))
            matched=[e for e in prepared['entries'] if str(e['game_id'])==v.game_id and e['quality']==v.quality]
            if len(matched)!=1:raise HTTPException(409,'Canal de teste ausente ou ambíguo na prévia; gere novamente.')
            cid=prepared['category_id']
            if cid is None:raise HTTPException(409,'Crie a categoria Jogos do Dia antes do teste de um canal.')
            # Um job por servidor. Evita corrida com importações e renovações.
            if c.execute("SELECT 1 FROM jobs WHERE server_id=? AND status IN ('queued','running') LIMIT 1",(v.config.server_id,)).fetchone():
                raise HTTPException(409,'Já existe uma tarefa pendente no servidor; aguarde.')
            e=matched[0]
            import hashlib
            job_id=a.uid()
            src_id='r29-single-'+job_id
            # Apenas o ID da URL M3U é usado para localizar a fonte. Novo ID XUI será criado pelo agente.
            entry={'id':src_id,'key':hashlib.sha256(src_id.encode()).hexdigest(),
                   'type':'live','name':e['name'],'url':e['source_url'],
                   'group':'⚽ JOGOS DO DIA','icon':e['image'] or '', 'tvg_id':''}
            payload={'single_channel_test':True,'source_id':src_id,'destination_id':'r29-'+job_id,
                     'day':v.day.isoformat(),'entries':[entry],
                     'options':{'server_id':v.config.xui_server_id,
                                'bouquet_ids':v.config.bouquet_ids,
                                'direct_source':v.config.mode=='direct',
                                'on_demand':False,'content_type':'live',
                                'category_id':int(cid),'category_mode':'list',
                                'create_categories':False,'use_tmdb':False,'allow_adult':False}}
            c.execute('INSERT INTO jobs(id,user_id,server_id,kind,created) VALUES(?,?,?,?,?)',
                      (job_id,u['id'],v.config.server_id,'games',a.now()))
            c.execute('INSERT INTO extension_jobs(job_id,payload) VALUES(?,?)',
                      (job_id,a.crypt.encrypt(a.pack(payload).encode()).decode()))
        return {'job_id':job_id,'status':'queued','requested':1,
                'message':'Tarefa de UM canal enfileirada. Consulte Jobs para confirmar resultado e ativação. Nenhum canal anterior será removido.'}

    @app.get('/sports/jogos/fonte/options/{server_id}')
    def jogos_fonte_options(server_id:str,u=Depends(a.active)):
        with a.db() as c:
            srv=a.owned(c,'servers',server_id,u)
            try:inv=json.loads(srv['inventory'] or '{}')
            except (ValueError,TypeError):inv={}
        return {'servers':[{'id':x['id'],'name':x.get('name',str(x['id']))} for x in inv.get('servers',[])],
                'bouquets':[{'id':x['id'],'name':x.get('bouquet_name',x.get('name',str(x['id'])))} for x in inv.get('bouquets',[])]}

    @app.get('/sports/destinations')
    def destinations(u=Depends(a.active)):
        with a.db() as c:return all_docs(c,u['id'],'destination')
    @app.post('/sports/destinations/{id}')
    def destination(id:str,v:Destination,u=Depends(a.active)):
        if not re.fullmatch(r'[a-zA-Z0-9-]{1,64}',id):raise HTTPException(400,'Identificador inválido.')
        if v.direct_source and v.on_demand:raise HTTPException(400,'Direto e on-demand são exclusivos.')
        try:ZoneInfo(v.timezone)
        except Exception:raise HTTPException(400,'Fuso horário inválido.')
        if v.feed_url:
            try:safe_url(v.feed_url.replace('{date}','2026-01-01'))
            except ValueError as e:raise HTTPException(400,str(e))
        with a.db() as c:
            srv=a.owned(c,'servers',v.server_id,u);inv=json.loads(srv['inventory'])
            if v.xui_server_id not in {x['id'] for x in inv.get('servers',[])}:raise HTTPException(400,'Conecte o agente e selecione um destino XUI válido.')
            if not set(v.bouquet_ids)<={b['id'] for b in inv.get('bouquets',[])}:raise HTTPException(400,'Bouquet inválido.')
            entries(c,u['id'],v.playlist_ids)
            save(c,u['id'],'destination',id,v.model_dump())
        return {'id':id}
    @app.delete('/sports/destinations/{id}')
    def delete_destination(id:str,u=Depends(a.active)):
        with a.db() as c:
            get(c,u['id'],'destination',id);c.execute("DELETE FROM sports_docs WHERE user_id=? AND kind='destination' AND id=?",(u['id'],id))
        return {'ok':True}
    @app.get('/sports/destinations/{id}/preview/{day}')
    def preview_destination(id:str,day:date,u=Depends(a.active)):
        with a.db() as c:return preview(c,u['id'],get(c,u['id'],'destination',id),day.isoformat())
    @app.post('/sports/destinations/{id}/send/{day}')
    def send_destination(id:str,day:date,u=Depends(a.active)):
        with a.db() as c:
            c.execute('BEGIN IMMEDIATE');return send(c,u['id'],{'id':id,**get(c,u['id'],'destination',id)},day.isoformat())
    @app.get('/sports/history')
    def history(u=Depends(a.active)):
        with a.db() as c:return [{k:v for k,v in d.items() if k!='m3u'} for d in all_docs(c,u['id'],'history')]
    @app.get('/sports/history/{id}')
    def download_history(id:str,u=Depends(a.active)):
        with a.db() as c:return get(c,u['id'],'history',id)
    @app.get('/sports/automation')
    def automation(u=Depends(a.active)):
        with a.db() as c:return [dict(r) for r in c.execute('SELECT destination_id,day,status,job_id,error FROM sports_runs WHERE user_id=? ORDER BY day DESC LIMIT 100',(u['id'],))]
    @app.post('/tools/jobs')
    def tool_job(v:ToolJob,u=Depends(a.active)):
        with a.db() as c:
            c.execute('BEGIN IMMEDIATE');a.owned(c,'servers',v.server_id,u)
            if v.apply:
                if v.operation=='search':raise HTTPException(400,'Busca não altera dados.')
                j=a.owned(c,'jobs',v.preview_job_id,u)
                if j['server_id']!=v.server_id or j['kind']!='maintenance' or j['status']!='completed':raise HTTPException(409,'Execute a prévia neste servidor primeiro.')
                p=c.execute('SELECT payload FROM extension_jobs WHERE job_id=?',(j['id'],)).fetchone()
                before=json.loads(a.crypt.decrypt(p['payload'].encode())) if p else {}
                current=v.model_dump();expected={**before,'apply':True,'preview_job_id':v.preview_job_id}
                if current!=expected or before.get('apply'):raise HTTPException(409,'As opções mudaram. Gere outra prévia.')
                result=json.loads(j['result'])
                if not result.get('preview_token'):raise HTTPException(409,'Prévia indisponível ou incompatível.')
                current['preview_token']=result['preview_token']
            else:current=v.model_dump()
            return {'id':enqueue(c,u['id'],v.server_id,'maintenance',current)}

    def tick():
        with a.db() as c:
            users=[dict(u) for u in c.execute("SELECT * FROM users WHERE role='admin' OR (blocked=0 AND expires>? AND NOT EXISTS (SELECT 1 FROM financial_holds h WHERE h.user_id=users.id))",(a.now(),))]
        for u in users:
            with a.db() as c:ds=all_docs(c,u['id'],'destination')
            for d in ds:
                if not d['enabled']:continue
                local=datetime.now(ZoneInfo(d['timezone']));today=local.date().isoformat()
                if local.strftime('%H:%M')<d['schedule']:continue
                with a.db() as c:
                    c.execute('BEGIN IMMEDIATE')
                    row=c.execute('SELECT * FROM sports_runs WHERE user_id=? AND destination_id=? AND day=?',(u['id'],d['id'],today)).fetchone()
                    if row and (row['status']=='queued' or row['lease_until']>a.now()):continue
                    c.execute('INSERT INTO sports_runs(user_id,destination_id,day,status,lease_until) VALUES(?,?,?,?,?) ON CONFLICT(user_id,destination_id,day) DO UPDATE SET status=excluded.status,lease_until=excluded.lease_until',(u['id'],d['id'],today,'preparing',a.now()+1800))
                try:
                    day=local.date().isoformat()
                    fresh={}
                    with a.db() as c:ps=[(id,get(c,u['id'],'playlist',id)) for id in d['playlist_ids']]
                    for id,p in ps:
                        if p['url']:fresh[id]={**p,'entries':read_m3u(fetch_public(p['url']))}
                    games=parse_games(fetch_public(d['feed_url'].replace('{date}',day)),day) if d['feed_url'] else None
                    with a.db() as c:
                        c.execute('BEGIN IMMEDIATE')
                        # Revalida a assinatura imediatamente antes de criar o job.
                        current=c.execute('SELECT * FROM users WHERE id=?',(u['id'],)).fetchone()
                        if not a.allowed(current):raise ValueError('Acesso suspenso.')
                        for id,p in fresh.items():save(c,u['id'],'playlist',id,p)
                        if games is not None:save(c,u['id'],'program',day,{'games':games})
                        j=send(c,u['id'],d,day)
                        c.execute("UPDATE sports_runs SET status='queued',job_id=?,error=NULL WHERE user_id=? AND destination_id=? AND day=?",(j['id'],u['id'],d['id'],today))
                except Exception:
                    with a.db() as c:c.execute("UPDATE sports_runs SET status='error',error=? WHERE user_id=? AND destination_id=? AND day=?",('Não foi possível gerar/envia​r. Confira programação, listas, mapeamento e tarefas pendentes. Nova tentativa em 30 minutos.',u['id'],d['id'],today))
    from media_api import install as install_media
    a.media_tick=install_media(a,get,save,all_docs)
    return tick
