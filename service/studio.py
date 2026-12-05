"""Estúdio WEBSTREAM: documentos editáveis, recursos privados e fila de exportação."""
import base64,io,json,re,subprocess,tempfile
from pathlib import Path
from typing import Literal
from datetime import datetime,timezone
from fastapi import Depends,HTTPException,Request,Response
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field,ConfigDict
from PIL import Image,ImageOps
import httpx
from media_render import FORMATS

class Layer(BaseModel):
 model_config=ConfigDict(extra='forbid')
 id:str=Field(max_length=60)
 kind:Literal['text','image','box','badge']='text'
 team_id:int=Field(default=0,ge=0,le=10000000)
 text:str=Field(default='',max_length=1000)
 asset:str=Field(default='',pattern=r'^(?:[a-f0-9]{32})?$')
 x:float=Field(default=8,ge=0,le=100);y:float=Field(default=8,ge=0,le=100)
 w:float=Field(default=84,ge=1,le=100);h:float=Field(default=10,ge=1,le=100)
 size:int=Field(default=48,ge=12,le=200)
 color:str=Field(default='#ffffff',pattern=r'^#[a-fA-F0-9]{6}$')
 font:Literal['sans','bold','serif','mono']='bold'
 align:Literal['left','center','right']='left'
 opacity:float=Field(default=1,ge=0,le=1)
 fit:Literal['cover','contain']='contain'
class Scene(BaseModel):
 model_config=ConfigDict(extra='forbid')
 background:str=Field(default='#091526',pattern=r'^#[a-fA-F0-9]{6}$')
 accent:str=Field(default='#32dbca',pattern=r'^#[a-fA-F0-9]{6}$')
 style:Literal['arena','cinema','fight','minimal']='arena'
 background_asset:str=Field(default='',pattern=r'^(?:[a-f0-9]{32})?$')
 clip:str=Field(default='',pattern=r'^(?:[a-f0-9]{32})?$')
 clip_start:float=Field(default=0,ge=0,le=55)
 duration:int=Field(default=5,ge=2,le=15)
 transition:Literal['fade','none']='fade'
 layers:list[Layer]=Field(default_factory=list,max_length=160)
class Document(BaseModel):
 model_config=ConfigDict(extra='forbid')
 name:str=Field(default='Minha arte',min_length=1,max_length=80)
 category:Literal['football','movie','ufc','custom']='custom'
 format:Literal['story','feed','square','landscape']='story'
 video:bool=True
 audio:str=Field(default='',pattern=r'^(?:[a-f0-9]{32})?$')
 volume:float=Field(default=0.5,ge=0,le=1)
 intro:str=Field(default='',pattern=r'^(?:[a-f0-9]{32})?$')
 intro_duration:int=Field(default=5,ge=2,le=15)
 logo:str=Field(default='',pattern=r'^(?:[a-f0-9]{32})?$')
 scenes:list[Scene]=Field(min_length=1,max_length=12)
class SaveDocument(BaseModel):
 document:Document
 revision:int=Field(default=0,ge=0)
class TemplateRequest(BaseModel):
 category:Literal['football','movie','ufc','custom']='football'
 layout:Literal['cards','list','duel']='cards'
 theme:Literal['arena','cinema','fight','minimal']='arena'
 title:str=Field(default='',max_length=150)
 subtitle:str=Field(default='',max_length=300)
 brand:str=Field(default='WEBSTREAM',max_length=70)
 contact:str=Field(default='ASSINE E ACOMPANHE',max_length=100)
 day:str=Field(default='',max_length=10)
 fixture_ids:list[int]=Field(default_factory=list,max_length=48)
 movie_id:int|None=Field(default=None,ge=1)
class Preview(BaseModel):
 document:Document
 scene:int=Field(default=0,ge=0,le=11)
SCHEMA='''CREATE TABLE IF NOT EXISTS studio_documents(id TEXT PRIMARY KEY,user_id TEXT NOT NULL,name TEXT NOT NULL,secret TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1,updated INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS studio_assets(id TEXT PRIMARY KEY,user_id TEXT NOT NULL,name TEXT NOT NULL,kind TEXT NOT NULL,size INTEGER NOT NULL,created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS studio_exports(job_id TEXT PRIMARY KEY,document_id TEXT NOT NULL,user_id TEXT NOT NULL);
'''
def text_layer(id,text,x,y,w=84,h=10,size=48,color='#ffffff',font='bold',align='left'):
 return dict(id=id,kind='text',text=text,x=x,y=y,w=w,h=h,size=size,color=color,font=font,align=align)
def make_template(v,games=None):
 accent={'arena':'#34d9f2','cinema':'#e9b65b','fight':'#ef3f56','minimal':'#8b6fff'}[v.theme]
 scenes=[];per_page={'cards':4,'list':8,'duel':1}[v.layout];groups=[(games or [])[i:i+per_page] for i in range(0,min(len(games or []),per_page*12),per_page)] or [[]]
 for group in groups:
  layers=[text_layer('brand',v.brand,7,4,size=30,color=accent),text_layer('title',v.title or {'football':'JOGOS DO DIA','movie':'SESSÃO CINEMA','ufc':'FIGHT NIGHT','custom':'SUA PRÓXIMA IDEIA'}[v.category],7,12,h=14,size=76),text_layer('subtitle',v.subtitle or v.day,7,27,h=8,size=28),dict(id='footer-bg',kind='box',x=0,y=89,w=100,h=11,color='#080c18',opacity=.94),text_layer('contact',v.contact,7,93,h=5,size=28,color=accent)]
  if group:
   layers=[text_layer('brand',v.brand,7,4,size=30,color=accent),text_layer('title',v.title or ('DUELO DO DIA' if v.layout=='duel' else 'JOGOS DO DIA'),7,12,h=12,size=92),text_layer('subtitle',v.subtitle or v.day,7,26,h=4,size=32,color=accent),dict(id='footer-bg',kind='box',x=0,y=89,w=100,h=11,color='#080c18'),text_layer('contact',v.contact,7,92,h=4,size=28,color=accent,align='center')]
   for i,g in enumerate(group):
    y=35+i*(12.5 if v.layout=='cards' else 6.5);height=11.5 if v.layout=='cards' else 6
    if v.layout=='duel':
     layers.extend([text_layer('league',g['league'],7,34,h=5,size=36,color=accent,align='center'),dict(id='home-badge',kind='badge',team_id=(g.get('home_id') or 0),x=8,y=43,w=32,h=21),dict(id='away-badge',kind='badge',team_id=(g.get('away_id') or 0),x=60,y=43,w=32,h=21),text_layer('vs','VS',42,51,w=16,h=7,size=76,align='center'),text_layer('home',g['home'],5,68,w=40,h=8,size=39,align='center'),text_layer('away',g['away'],55,68,w=40,h=8,size=39,align='center'),text_layer('time',g['time'],7,79,h=6,size=56,color=accent,align='center')])
    else:
     layers.append(dict(id=f'card-{i}',kind='box',x=5,y=y,w=90,h=height,color='#f3f6ff'))
     bw=12 if v.layout=='cards' else 7;bh=6 if v.layout=='cards' else 3.5;by=y+(2.6 if v.layout=='cards' else 1.2)
     layers.extend([dict(id=f'home-badge-{i}',kind='badge',team_id=(g.get('home_id') or 0),x=8,y=by,w=bw,h=bh),dict(id=f'away-badge-{i}',kind='badge',team_id=(g.get('away_id') or 0),x=92-bw,y=by,w=bw,h=bh),text_layer(f'league-{i}',g['league']+' • '+g['time'],22 if v.layout=='cards' else 17,y+.7,w=56 if v.layout=='cards' else 66,h=2.3,size=23,color='#6539b6',align='center'),text_layer(f'match-{i}',g['home']+'  ×  '+g['away'],22 if v.layout=='cards' else 17,y+(3.2 if v.layout=='cards' else 2.7),w=56 if v.layout=='cards' else 66,h=4 if v.layout=='cards' else 2.5,size=31 if v.layout=='cards' else 23,color='#17213a',align='center')])
     if v.layout=='cards':layers.append(text_layer(f'channel-{i}',' • '.join(g.get('channels',[])) or 'HORÁRIO DE BRASÍLIA',22,y+8.5,w=56,h=2,size=18,color='#4c5870',align='center'))
  elif v.category=='ufc':
   layers.extend([text_layer('fighters','LUTADOR 1\n×\nLUTADOR 2',8,43,h=32,size=74,align='center'),text_layer('event','EDITE DATA, HORÁRIO E CATEGORIA',8,79,h=5,size=22,color=accent,align='center')])
  elif v.category=='movie':
   layers.extend([dict(id='poster-placeholder',kind='box',x=12,y=38,w=76,h=46,color='#1f2940'),text_layer('poster-label','ADICIONE A CAPA DO FILME',17,59,w=66,h=9,size=32,align='center')])
  else:layers.append(text_layer('main','SUA ARTE.\nSUA MARCA.',8,45,h=30,size=92))
  scenes.append(dict(style=v.theme,accent=accent,layers=layers))
 return Document(name=v.title or 'Nova arte',category=v.category,scenes=scenes)

def install(a,get,save):
 root=a.DATA/'studio-assets';root.mkdir(exist_ok=True,mode=0o700)
 with a.db() as c:
  c.executescript(SCHEMA)
  if 'shared' not in {r[1] for r in c.execute('PRAGMA table_info(studio_assets)')}:c.execute('ALTER TABLE studio_assets ADD COLUMN shared INTEGER NOT NULL DEFAULT 0')
 def asset(c,u,id):
  row=c.execute('SELECT * FROM studio_assets WHERE id=? AND (user_id=? OR shared=1)',(id,u)).fetchone()
  if not row:raise HTTPException(404,'Arquivo não encontrado nesta conta.')
  return dict(row)
 def validate(c,u,d):
  if sum(s.duration for s in d.scenes)+(d.intro_duration if d.intro and d.video else 0)>120:raise HTTPException(400,'O vídeo deve ter até 120 segundos.')
  ids=[(d.audio,'audio')] if d.audio else []
  if d.intro:ids.append((d.intro,'video'))
  if d.logo:ids.append((d.logo,'image'))
  for s in d.scenes:
   if s.background_asset:ids.append((s.background_asset,'image'))
   if s.clip:ids.append((s.clip,'video'))
   for l in s.layers:
    if l.asset:ids.append((l.asset,'image'))
  resolved={"__cache__":root.parent/"badge-cache"}
  for id,kind in ids:
   row=asset(c,u,id)
   if row['kind']!=kind:raise HTTPException(400,'Tipo de arquivo incompatível.')
   resolved[id]=root/row['user_id']/id
  return resolved
 a.studio_resolve=validate
 def private_path(u,id):return root/u/id
 class Poster(BaseModel):
  path:str=Field(pattern=r'^/[A-Za-z0-9_-]+\.(?:jpg|png)$',max_length=150)
 @a.app.post('/studio/movie-poster')
 def movie_poster(v:Poster,u=Depends(a.active)):
  with a.db() as c:
   total=c.execute('SELECT count(*),coalesce(sum(size),0) FROM studio_assets WHERE user_id=?',(u['id'],)).fetchone()
   if total[0]>=100 or total[1]>=500*1024*1024:raise HTTPException(409,'Biblioteca cheia.')
  try:
   raw=bytearray()
   with httpx.Client(timeout=20,follow_redirects=False,trust_env=False) as client:
    with client.stream('GET','https://image.tmdb.org/t/p/w780'+v.path) as response:
     response.raise_for_status()
     for part in response.iter_bytes():
      raw.extend(part)
      if len(raw)>8*1024*1024:raise ValueError('large')
   with Image.open(io.BytesIO(raw)) as source:
    if source.width*source.height>20000000:raise ValueError('dimensions')
    im=source.convert('RGBA');im.thumbnail((1920,1920))
   id=a.uid();folder=root/u['id'];folder.mkdir(exist_ok=True,mode=0o700);target=folder/id;im.save(target,'PNG');target.chmod(0o600)
   with a.db() as c:c.execute('INSERT INTO studio_assets VALUES(?,?,?,?,?,?,?)',(id,u['id'],'Capa TMDB','image',target.stat().st_size,a.now(),0))
   return {'id':id}
  except (httpx.HTTPError,ValueError,OSError):raise HTTPException(502,'Não foi possível obter esta capa. Você pode enviar sua imagem.')
 @a.app.get('/studio/assets')
 def assets(u=Depends(a.active)):
  with a.db() as c:return [dict(r) for r in c.execute('SELECT id,name,kind,size,shared,user_id FROM studio_assets WHERE user_id=? OR shared=1 ORDER BY created DESC',(u['id'],))]
 @a.app.post('/studio/assets')
 async def upload(req:Request,kind:Literal['image','video','audio']='image',name:str='Arquivo',shared:bool=False,u=Depends(a.active)):
  if shared and u['role']!='admin':raise HTTPException(403,'Somente o administrador publica na biblioteca.')
  if len(name)>100:raise HTTPException(400,'Nome muito longo.')
  with a.db() as c:
   total=c.execute('SELECT coalesce(sum(size),0),count(*) FROM studio_assets WHERE user_id=?',(u['id'],)).fetchone()
   if total[0]>500*1024*1024 or total[1]>=100:raise HTTPException(409,'Limite de 100 arquivos ou 500 MB atingido.')
  cap=(8 if kind=='image' else 60)*1024*1024
  raw=bytearray()
  async for b in req.stream():
   raw.extend(b)
   if len(raw)>cap:raise HTTPException(413,'Arquivo acima do limite de tamanho.')
  id=a.uid();folder=root/u['id'];folder.mkdir(exist_ok=True,mode=0o700);target=folder/id
  try:
   if kind=='image':
    with Image.open(io.BytesIO(raw)) as im:
     if im.format not in ('PNG','JPEG','WEBP') or im.width*im.height>20000000:raise ValueError()
     im=ImageOps.exif_transpose(im).convert('RGBA');im.thumbnail((1920,1920));im.save(target,'PNG')
   else:
    # Recursos de mídia são normalizados para impedir dependências externas em playlists.
    import imageio_ffmpeg
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
     src=Path(tmp)/'upload';src.write_bytes(raw);out=Path(tmp)/('asset.mp4' if kind=='video' else 'asset.m4a')
     args=[imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-y','-v','error','-protocol_whitelist','file,pipe','-i',str(src),'-t','60']
     args+=['-vf','scale=1280:1280:force_original_aspect_ratio=decrease:force_divisible_by=2','-an','-c:v','libx264','-preset','veryfast','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart'] if kind=='video' else ['-vn','-c:a','aac','-ac','2','-ar','44100']
     subprocess.run(args+[str(out)],check=True,timeout=90,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);out.replace(target)
   target.chmod(0o600)
   with a.db() as c:c.execute('INSERT INTO studio_assets VALUES(?,?,?,?,?,?,?)',(id,u['id'],name,kind,target.stat().st_size,a.now(),int(shared)))
  except Exception:
   target.unlink(missing_ok=True);raise HTTPException(400,'Arquivo inválido. Use PNG/JPG/WebP, vídeo MP4 ou áudio MP3/M4A.')
  return {'id':id,'name':name,'kind':kind}
 @a.app.get('/studio/assets/{id}')
 def download_asset(id:str,u=Depends(a.active)):
  with a.db() as c:r=asset(c,u['id'],id)
  return FileResponse(private_path(r['user_id'],id),media_type={'image':'image/png','video':'video/mp4','audio':'audio/mp4'}[r['kind']],headers={'Cache-Control':'private, no-store'})
 @a.app.delete('/studio/assets/{id}')
 def delete_asset(id:str,u=Depends(a.active)):
  with a.db() as c:
   owner=asset(c,u['id'],id)
   if owner['user_id']!=u['id']:raise HTTPException(403,'Arquivo da biblioteca administrativa.')
   if owner['shared']:raise HTTPException(409,'Despublique o arquivo antes de removê-lo.')
   # Não permite remover recursos usados por projetos ou exportações pendentes.
   for row in c.execute('SELECT secret FROM studio_documents',()):
    if id in a.crypt.decrypt(row['secret'].encode()).decode():raise HTTPException(409,'Arquivo usado em um projeto salvo.')
   if c.execute("SELECT 1 FROM media_jobs WHERE user_id=? AND status IN ('queued','running')",(u['id'],)).fetchone():raise HTTPException(409,'Aguarde as exportações terminarem.')
   c.execute('DELETE FROM studio_assets WHERE id=?',(id,))
  private_path(u['id'],id).unlink(missing_ok=True);return {'ok':True}
 @a.app.post('/admin/studio/assets/{id}/sharing')
 def sharing(id:str,shared:bool,u=Depends(a.admin)):
  with a.db() as c:
   row=asset(c,u['id'],id)
   if row['user_id']!=u['id']:raise HTTPException(403,'Arquivo de outro administrador.')
   if not shared:
    for project in c.execute('SELECT secret FROM studio_documents WHERE user_id<>?',(u['id'],)):
     if id in a.crypt.decrypt(project['secret'].encode()).decode():raise HTTPException(409,'Arquivo usado por um cliente. Mantenha-o disponível.')
    if c.execute("SELECT 1 FROM media_jobs WHERE status IN ('queued','running')").fetchone():raise HTTPException(409,'Aguarde as exportações terminarem antes de despublicar.')
   c.execute('UPDATE studio_assets SET shared=? WHERE id=?',(int(shared),id))
  return {'ok':True}
 @a.app.get('/studio/documents')
 def documents(u=Depends(a.active)):
  with a.db() as c:return [dict(r) for r in c.execute('SELECT id,name,revision,updated FROM studio_documents WHERE user_id=? ORDER BY updated DESC',(u['id'],))]
 @a.app.get('/studio/documents/{id}')
 def document(id:str,u=Depends(a.active)):
  with a.db() as c:r=c.execute('SELECT * FROM studio_documents WHERE id=? AND user_id=?',(id,u['id'])).fetchone()
  if not r:raise HTTPException(404,'Projeto não encontrado.')
  return {'id':id,'revision':r['revision'],'document':json.loads(a.crypt.decrypt(r['secret'].encode()))}
 @a.app.post('/studio/documents/{id}')
 def save_document(id:str,v:SaveDocument,u=Depends(a.active)):
  if id!='new' and not re.fullmatch('[a-f0-9]{32}',id):raise HTTPException(400,'Identificador inválido.')
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE');validate(c,u['id'],v.document)
   if id=='new':
    if c.execute('SELECT count(*) FROM studio_documents WHERE user_id=?',(u['id'],)).fetchone()[0]>=100:raise HTTPException(409,'Limite de 100 projetos por conta.')
    id=a.uid();rev=1
    c.execute('INSERT INTO studio_documents VALUES(?,?,?,?,?,?)',(id,u['id'],v.document.name,a.crypt.encrypt(v.document.model_dump_json().encode()).decode(),rev,a.now()))
   else:
    rev=v.revision+1
    result=c.execute('UPDATE studio_documents SET name=?,secret=?,revision=?,updated=? WHERE id=? AND user_id=? AND revision=?',(v.document.name,a.crypt.encrypt(v.document.model_dump_json().encode()).decode(),rev,a.now(),id,u['id'],v.revision))
    if not result.rowcount:raise HTTPException(409,'Projeto alterado em outra aba ou indisponível. Reabra antes de salvar.')
  return {'id':id,'revision':rev}
 @a.app.delete('/studio/documents/{id}')
 def remove_document(id:str,u=Depends(a.active)):
  with a.db() as c:c.execute('DELETE FROM studio_documents WHERE id=? AND user_id=?',(id,u['id']))
  return {'ok':True}
 @a.app.post('/studio/template')
 def template(v:TemplateRequest,u=Depends(a.active)):
  games=[]
  if v.category=='football' and v.day:
   with a.db() as c:games=get(c,u['id'],'football_games',v.day,{'games':[]})['games']
   games=[g for g in games if not v.fixture_ids or g['fixture_id'] in v.fixture_ids][:48]
   if not games:raise HTTPException(409,'Nenhum jogo encontrado nesta data e seleção. Consulte os jogos antes de criar o modelo.')
  return make_template(v,games).model_dump()
 @a.app.post('/studio/preview')
 def preview(v:Preview,u=Depends(a.active)):
  with a.db() as c:resolved=validate(c,u['id'],v.document)
  if v.scene>=len(v.document.scenes):raise HTTPException(400,'Cena inválida.')
  from studio_render import compose
  im=compose(v.document,v.scene,resolved,preview=True);buf=io.BytesIO();im.save(buf,'PNG');return Response(buf.getvalue(),media_type='image/png',headers={'Cache-Control':'no-store'})
 @a.app.post('/studio/export/{id}')
 def export(id:str,u=Depends(a.active)):
  with a.db() as c:
   c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT secret FROM studio_documents WHERE id=? AND user_id=?',(id,u['id'])).fetchone()
   if not row:raise HTTPException(404,'Salve o projeto primeiro.')
   doc=Document.model_validate_json(a.crypt.decrypt(row['secret'].encode()));validate(c,u['id'],doc)
   if c.execute("SELECT count(*) FROM media_jobs WHERE user_id=? AND status IN ('queued','running')",(u['id'],)).fetchone()[0]>=2:raise HTTPException(409,'Aguarde suas exportações pendentes.')
   job=a.uid();payload={'studio':doc.model_dump(),'games':[],'config':{}}
   c.execute('INSERT INTO media_jobs(id,user_id,day,secret,created,updated) VALUES(?,?,?,?,?,?)',(job,u['id'],datetime.now(timezone.utc).date().isoformat(),a.crypt.encrypt(a.pack(payload).encode()).decode(),a.now(),a.now()))
   c.execute('INSERT INTO studio_exports VALUES(?,?,?)',(job,id,u['id']))
  return {'id':job,'status':'queued'}
