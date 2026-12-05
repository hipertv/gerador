"""Endpoints seguros para jobs com IDs reais do XUI, isolados por locatário."""
import json, re
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

class Channel(BaseModel):
    source_id:int=Field(ge=1)
    name:str=Field(min_length=5,max_length=100)

class Request(BaseModel):
    server_id:str=Field(min_length=1)
    xui_server_id:int=Field(ge=1)
    category_id:int=Field(ge=1)
    day:str
    mode:str
    qualities:list[str]=Field(min_length=1,max_length=4)
    bouquet_ids:list[int]=Field(default_factory=list,max_length=50)
    channels:list[Channel]=Field(min_length=1,max_length=200)
    image_url:str=Field(default='',max_length=2048)
    confirm_replace:bool=False


def validate(v):
    from datetime import date
    try: day=date.fromisoformat(v.day)
    except ValueError: raise HTTPException(422,'Data inválida')
    if day.isoformat()!=datetime.now(ZoneInfo('America/Sao_Paulo')).date().isoformat():
        raise HTTPException(409,'Só é permitido agendar jogos da própria data')
    if v.mode not in ('live','direct'):
        raise HTTPException(422,'Modo inválido')
    if len(set(v.qualities))!=len(v.qualities) or not set(v.qualities)<={'SD','HD','FHD','4K'}:
        raise HTTPException(422,'Qualidades inválidas')
    if any(b<=0 for b in v.bouquet_ids):raise HTTPException(422,'Bouquet inválido')
    if v.image_url and not v.image_url.startswith('https://'):
        raise HTTPException(422,'Imagem deve usar HTTPS')
    rx=re.compile(r'^[\wÀ-ÿ ]{2,18} x [\wÀ-ÿ ]{2,18} - (?:[01]?\d|2[0-3])h[0-5]\d - (?:SD|HD|FHD|4K)$')
    if any(not rx.fullmatch(ch.name) or ch.name.rsplit(' - ',1)[-1] not in v.qualities for ch in v.channels):
        raise HTTPException(422,'Nome ou qualidade inválida')
    if len({x.name for x in v.channels})!=len(v.channels):
        raise HTTPException(422,'Nomes repetidos')


def install(a):
    @a.app.post('/sports/xui/real/preview')
    def preview(v:Request,u=Depends(a.active)):
        validate(v)
        with a.db() as c:
            s=a.owned(c,'servers',v.server_id,u)
            inv=json.loads(s['inventory'] or '{}')
            if not any(int(x.get('id',0))==v.xui_server_id for x in inv.get('servers',[])):
                raise HTTPException(409,'Servidor interno ausente do inventário')
            j=a.uid()
            c.execute('INSERT INTO jobs(id,user_id,server_id,kind,created) VALUES(?,?,?,?,?)',(j,u['id'],v.server_id,'games_xui_preview',a.now()))
            payload={'day':v.day,'server_id':v.xui_server_id,'category_id':v.category_id,
                     'mode':v.mode,'qualities':v.qualities,'bouquet_ids':v.bouquet_ids,
                     'image_url':v.image_url,'channels':[x.model_dump() for x in v.channels]}
            c.execute('INSERT INTO extension_jobs VALUES(?,?)',(j,a.crypt.encrypt(a.pack({'payload':payload}).encode()).decode()))
        return {'job_id':j,'status':'queued','message':'Prévia solicitada; nenhuma stream será alterada'}

    @a.app.post('/sports/xui/real/stage')
    def stage(v:Request,u=Depends(a.active)):
        # Deliberadamente BLOQUEADO: staging ainda não conecta ativação/bouquets.
        raise HTTPException(409,'Staging de canais aguarda homologação de ativação e bouquets no XUI')
