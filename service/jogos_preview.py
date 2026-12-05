"""WEBSTREAM R5: seleção de partidas e qualidades, somente prévia, sem rede ou escrita XUI."""
import hashlib
import re
import unicodedata
from collections import defaultdict

QUALIDADES = ('4K', 'FHD', 'HD', 'SD')
SIGLAS = {'fluminense':'FLU','coritiba':'CFC','flamengo':'FLA','palmeiras':'PAL','corinthians':'COR','sao paulo':'SAO','santos':'SAN','gremio':'GRE','internacional':'INT','atletico mineiro':'CAM','cruzeiro':'CRU','botafogo':'BOT','vasco':'VAS','athletico paranaense':'CAP','bahia':'BAH','fortaleza':'FOR','ceara':'CEA'}

def ascii_text(s):
    return unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode()

def canonical(s):
    return re.sub('[^a-z0-9]', '', ascii_text(s).lower())

def category_id(categories, wanted='JOGOS DO DIA'):
    """Reutiliza categoria existente inclusive se possuir emoji; se ausente retorna None.
    Nunca escolhe silenciosamente entre registros com nomes equivalentes.
    """
    matches=[c for c in categories if canonical(c.get('category_name',c.get('name','')))==canonical(wanted)
             and str(c.get('category_type','live')).lower() in ('live','1')]
    if len(matches)>1:raise ValueError('Mais de uma categoria equivalente: revisar IDs antes de criar')
    return matches[0]['id'] if matches else None

def quality_of(name):
    s=ascii_text(name).upper()
    for quality,pattern in [('4K',r'4K|UHD|2160P'),('FHD',r'FHD|FULL\s*HD|1080P'),('HD',r'HD|720P'),('SD',r'SD|480P')]:
        if re.search(r'(?<![A-Z0-9])(?:'+pattern+r')(?![A-Z0-9])',s):return quality
    return None

def channel_base(name):
    s=ascii_text(name).upper()
    s=re.sub(r'(?<![A-Z0-9])(?:4K|UHD|2160P|FHD|FULL\s*HD|1080P|HD|720P|SD|480P|HEVC|H265)(?![A-Z0-9])',' ',s)
    return canonical(s)

def short(team, aliases=None):
    key=' '.join(ascii_text(team).lower().split())
    lookup={**SIGLAS,**(aliases or {})}
    if key in lookup:return str(lookup[key]).upper()
    # Qualquer time desconhecido requer uma sigla explícita na configuração;
    # não inventar códigos para publicações reais.
    raise ValueError('Sigla do time não cadastrada: '+str(team))

def clock(raw):
    s=str(raw).strip()
    m=re.fullmatch(r'([01]?\d|2[0-3])[:h]([0-5]\d)',s,re.I)
    if not m:raise ValueError('Horário inválido, esperado HH:MM: '+s)
    return str(int(m.group(1)))+'h'+m.group(2)

def preview(games,channels,categories,selection,aliases=None,default_image='',name_prefix=''):
    """selection: {game_id: {'qualities':['FHD','HD'], 'image': 'https://...'}}.
    channels: lista lida do XUI (id, name, opcionais stream_icon, category_id).
    Não copiar credenciais nem gerar SQL nesta etapa.
    """
    if not isinstance(selection,dict):raise ValueError('Seleção inválida')
    if not isinstance(name_prefix,str) or len(name_prefix)>60 or any(ord(c)<32 for c in name_prefix):raise ValueError('Prefixo inválido')
    cid=category_id(categories)
    result=[];missing=[];review=[];seen=set()
    for game in games:
        gid=str(game.get('id',''))
        if gid not in selection:continue
        conf=selection[gid]
        qs=conf.get('qualities',[])
        if not isinstance(qs,list) or not qs or any(q not in QUALIDADES for q in qs):raise ValueError('Qualidades inválidas no jogo '+gid)
        broadcasts=game.get('channels',[])
        if not isinstance(broadcasts,list) or not broadcasts:
            review.append({'game_id':gid,'reason':'partida_sem_emissora_na_api'});continue
        for q in QUALIDADES:
            if q not in qs:continue
            matches=[]
            for source in channels:
                if quality_of(source.get('name',''))!=q:continue
                if channel_base(source.get('name','')) in {channel_base(b) for b in broadcasts}:
                    matches.append(source)
            if not matches:
                missing.append({'game_id':gid,'quality':q,'reason':'canal_nao_encontrado'});continue
            if len(matches)>1:
                review.append({'game_id':gid,'quality':q,'reason':'multiplos_canais_possiveis','candidate_ids':[m.get('id') for m in matches]});continue
            source=matches[0]
            title=f"{short(game.get('home',''),aliases)} x {short(game.get('away',''),aliases)} - {clock(game.get('time',''))} - {q}"
            if name_prefix.strip():title=name_prefix.strip()+' '+title
            ident=hashlib.sha256(f'{gid}|{q}|{source.get("id")}'.encode()).hexdigest()[:24]
            if ident in seen:continue
            seen.add(ident)
            result.append({'preview_id':ident,'game_id':gid,'name':title,'quality':q,
                           'source_stream_id':source.get('id'),'source_name':source.get('name'),
                           'destination_category_id':cid,
                           'category_action':'reuse' if cid is not None else 'create_if_missing',
                           'image':conf.get('image') or default_image or source.get('stream_icon') or '',
                           'status':'PREVIEW_ONLY'})
    return {'mode':'PREVIEW_ONLY','entries':result,'missing':missing,'review':review,
            'category_id':cid,'category_action':'reuse' if cid is not None else 'create_if_missing',
            'can_apply':bool(result) and not missing and not review,'total':len(result)}
