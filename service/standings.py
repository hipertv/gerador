"""Classificação oficial da API-Football com cache e artes por grupo/página."""

# WEBSTREAM / INFORMATIVOS - JANELA API-FOOTBALL R17
def _r17_horario_football_permitido(agora=None):
    from datetime import datetime as _datetime
    from zoneinfo import ZoneInfo as _ZoneInfo
    if agora is None:
        agora = _datetime.now(_ZoneInfo("America/Sao_Paulo"))
    return agora.astimezone(_ZoneInfo("America/Sao_Paulo")).hour >= 6

def _r17_exigir_horario_football():
    if not _r17_horario_football_permitido():
        raise RuntimeError("API-Football fora do horario permitido: 00:00-05:59 (Brasilia)")
    import sys as _r18_sys
    import inspect as _r18_inspect
    if '/opt/atualiza-api-football-r18' not in _r18_sys.path:
        _r18_sys.path.insert(0, '/opt/atualiza-api-football-r18')
    from api_football_guard_r18 import check as _r18_proteger_consulta_football
    _r18_proteger_consulta_football(__file__, _r18_inspect.currentframe().f_back)
# FIM JANELA R17

import json
from datetime import datetime,timezone
import httpx
from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from football_media import API,LEAGUES,ProviderError
from studio import Document,Scene,text_layer

def normalize(data,league):
 if data.get('errors'):raise ProviderError('Consulta recusada pela API-Football. Confira cobertura e cota.')
 groups=[]
 for response in data.get('response',[]):
  l=response.get('league',{})
  if l.get('id')!=league:continue
  for group in l.get('standings',[]):
   rows=[]
   for r in group:
    try:
     all=r['all'];team=r['team'];row={'rank':int(r['rank']),'team_id':int(team['id']),'team':str(team['name']),'points':int(r['points']),'played':int(all['played']),'win':int(all['win']),'draw':int(all['draw']),'lose':int(all['lose']),'gd':int(r['goalsDiff']),'updated':r.get('update','')}
    except (ValueError,KeyError,TypeError):raise ProviderError('Classificação incompleta. Não foi gerada uma tabela parcial.')
    rows.append(row)
   if rows:groups.append({'name':str(group[0].get('group') or LEAGUES[league]),'rows':sorted(rows,key=lambda r:r['rank'])})
 if not groups:raise ProviderError('Não há classificação disponível para esta competição e temporada.')
 return groups
class Query(BaseModel):
 league:int
 season:int=Field(ge=2000,le=2100)
class Art(Query):
 group:int=Field(default=0,ge=0,le=100)
 brand:str=Field(default='WEBSTREAM',max_length=60)

def make_document(groups,league,season,group,brand):
 rows=groups[group]['rows'];scenes=[];size=12
 for start in range(0,len(rows),size):
  layers=[text_layer('brand',brand,5,4,size=30,color='#6731cb'),text_layer('title','TABELA\nDE PONTOS',5,11,h=16,size=88,color='#23104e'),text_layer('league',LEAGUES[league]+' • '+str(season),5,29,h=5,size=30,color='#44267d'),text_layer('group',groups[group]['name'],5,35,h=4,size=22,color='#44267d')]
  layers.append(dict(id='header',kind='box',x=4,y=41,w=92,h=4,color='#6024bc'))
  columns=[('POS',6,5),('TIME',14,35),('PTS',51,7),('J',60,5),('V',67,5),('E',74,5),('D',81,5),('SG',88,6)]
  for i,(text,x,w) in enumerate(columns):layers.append(text_layer('head'+str(i),text,x,42,w,2,size=19))
  for i,r in enumerate(rows[start:start+size]):
   y=46+i*3.2;layers.append(dict(id='row'+str(i),kind='box',x=4,y=y,w=92,h=3,color='#ffffff' if i%2==0 else '#eee8f9'))
   vals=[r['rank'],r['team'],r['points'],r['played'],r['win'],r['draw'],r['lose'],r['gd']]
   for j,((_,x,w),value) in enumerate(zip(columns,vals)):layers.append(text_layer(f'r{i}c{j}',str(value),x,y+.65,w,1.9,size=18,color='#281744'))
  stamp=datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M UTC')
  layers.extend([text_layer('date','Consulta: '+stamp,5,88,w=78,h=3,size=20,color='#492783'),text_layer('page',f'{start//size+1}/{(len(rows)+size-1)//size}',85,88,w=10,h=3,size=20,color='#492783'),text_layer('footer','ASSISTA ONDE QUISER',5,94,w=90,h=4,size=30,color='#281744',align='center')])
  scenes.append(Scene(background='#f6f2fd',accent='#9349e8',style='minimal',layers=layers))
 return Document(name='Tabela de pontos — '+LEAGUES[league],category='custom',scenes=scenes)
def install(a):
 with a.db() as c:c.execute('CREATE TABLE IF NOT EXISTS standings_cache(key TEXT PRIMARY KEY,body TEXT NOT NULL,updated INTEGER NOT NULL,attempt INTEGER NOT NULL DEFAULT 0)')
 def fetch(v):
  if v.league not in LEAGUES:raise HTTPException(400,'Competição fora da lista habilitada.')
  key=f'{v.league}:{v.season}'
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM standings_cache WHERE key=?',(key,)).fetchone()
   if r and r['body'] and r['updated']>a.now()-900:return json.loads(r['body'])
   if r and r['attempt']>a.now()-90:raise HTTPException(429,'Consulta em andamento ou recente. Aguarde 90 segundos.')
   p=c.execute('SELECT secret FROM media_provider WHERE id=1').fetchone()
   if not p:raise HTTPException(409,'API-Football ainda não configurada pelo administrador.')
   token=a.crypt.decrypt(p['secret'].encode()).decode()
   c.execute("INSERT INTO standings_cache(key,body,updated,attempt) VALUES(?,'',0,?) ON CONFLICT(key) DO UPDATE SET attempt=excluded.attempt",(key,a.now()))
  try:
   _r17_exigir_horario_football()
   with httpx.Client(timeout=25,follow_redirects=False,trust_env=False) as client:
    with client.stream('GET',API+'/standings',params={'league':v.league,'season':v.season},headers={'x-apisports-key':token}) as r:
     r.raise_for_status();raw=bytearray()
     for b in r.iter_bytes():
      raw.extend(b)
      if len(raw)>4*1024*1024:raise ProviderError('Resposta grande demais.')
   groups=normalize(json.loads(raw),v.league)
  except ProviderError as e:raise HTTPException(400,str(e))
  except Exception:raise HTTPException(502,'Não foi possível consultar a classificação.')
  with a.db() as c:c.execute('UPDATE standings_cache SET body=?,updated=? WHERE key=?',(a.pack(groups),a.now(),key))
  return groups
 @a.app.post('/studio/standings')
 def standings(v:Query,u=Depends(a.active)):return {'groups':fetch(v)}
 @a.app.post('/studio/standings/template')
 def template(v:Art,u=Depends(a.active)):
  groups=fetch(v)
  if v.group>=len(groups):raise HTTPException(400,'Grupo não encontrado.')
  return make_document(groups,v.league,v.season,v.group,v.brand).model_dump()
