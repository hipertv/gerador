"""Planejador puro de Jogos do Dia: fonte M3U/Xtream -> XUI de destino.
Nao acessa banco nem realiza escrita, exclusao, deploy ou chamadas externas.
"""
import re
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

QUALITIES=('SD','HD','FHD','4K')

def quality(name):
    s=str(name).upper()
    for q,pat in [('4K',r'(?<!\w)(?:4K|UHD|2160P)(?!\w)'),('FHD',r'(?<!\w)(?:FHD|FULL[ -]?HD|1080P)(?!\w)'),('HD',r'(?<!\w)(?:HD|720P)(?!\w)'),('SD',r'(?<!\w)(?:SD|480P)(?!\w)')]:
        if re.search(pat,s): return q
    return None

def canonical(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower()
    return re.sub('[^a-z0-9]','',s)

def find_category(rows):
    matches=[r for r in rows if canonical(r.get('category_name',r.get('name',''))) == 'jogosdodia' and str(r.get('category_type','live')).lower() in ('live','1')]
    if len(matches)>1: raise ValueError('Categorias Jogos do Dia duplicadas: confirmar qual usar')
    return matches[0]['id'] if matches else None

def title(game,q):
    for field in ('home_code','away_code'):
        if not re.fullmatch(r'[A-Z0-9]{2,6}',str(game.get(field,''))): raise ValueError('Sigla de time ausente ou invalida')
    t=str(game.get('time',''))
    if not re.fullmatch(r'(?:[01]?\d|2[0-3]):[0-5]\d',t): raise ValueError('Horario invalido')
    return f"{game['home_code']} x {game['away_code']} - {int(t.split(':')[0])}h{t.split(':')[1]} - {q}"

def plan(games,source_entries,categories,*,qualities=('HD','FHD'),mapping=None,global_logo='',xui_server_id=1,mode='live'):
    """Mapping explicito: mapping[game_id][quality] = entry_id da fonte.
    Entradas sao da playlist e devem ter id, name e url. Id nao e do XUI.
    Se emissora faltar ou houver ambiguidade, gerar revisao sem inventar canal.
    """
    if mode not in ('live','direct') or not isinstance(xui_server_id,int) or xui_server_id<=0: raise ValueError('Servidor/modo invalido')
    if not qualities or len(set(qualities))!=len(qualities) or not set(qualities).issubset(QUALITIES):raise ValueError('Qualidades invalidas')
    mapping=mapping or {}
    sources={str(e['id']):e for e in source_entries}
    result=[]; review=[]
    for game in games:
        gid=str(game['id']); broadcasters=game.get('channels') or []
        for q in qualities:
            chosen=mapping.get(gid,{}).get(q)
            if chosen is not None:
                e=sources.get(str(chosen))
                if not e or quality(e.get('name'))!=q:
                    review.append({'game_id':gid,'quality':q,'reason':'mapeamento_invalido'});continue
            else:
                if not broadcasters:
                    review.append({'game_id':gid,'quality':q,'reason':'selecionar_emissora_da_fonte'});continue
                wanted={canonical(re.sub(r'\b(?:FHD|FULL HD|HD|SD|4K|UHD|1080P|720P)\b','',b,flags=re.I)) for b in broadcasters}
                candidates=[e for e in source_entries if quality(e.get('name',''))==q and canonical(re.sub(r'\b(?:FHD|FULL HD|HD|SD|4K|UHD|1080P|720P)\b','',e['name'],flags=re.I)) in wanted]
                if len(candidates)!=1:
                    review.append({'game_id':gid,'quality':q,'reason':'sem_correspondencia' if not candidates else 'canais_ambiguos','candidate_source_ids':[c['id'] for c in candidates]});continue
                e=candidates[0]
            if not str(e.get('url','')).startswith(('http://','https://')):
                review.append({'game_id':gid,'quality':q,'reason':'url_da_fonte_invalida'});continue
            result.append({'game_id':gid,'quality':q,'name':title(game,q),'source_entry_id':str(e['id']), 'source_url':e['url'], 'image':global_logo or e.get('icon',''), 'xui_server_id':xui_server_id,'stream_mode':mode})
    cid=find_category(categories)
    return {'category_id':cid,'category_action':'reuse' if cid is not None else 'create_after_authorization','entries':result,'review':review,'ready_to_stage':bool(result), 'may_delete':False, 'skipped_count':len(review), 'confirmed_count':len(result)}

def renewal_allowed(prepared,validated_active_count,existing_count,*,authorized=False,backup_complete=False):
    """Nao remove nada sem nova grade completamente validada e backup.
    A exclusao real necessita de executor XUI homologado separado.
    """
    return bool(authorized and backup_complete and prepared.get('ready_to_stage') and validated_active_count==len(prepared['entries']) and validated_active_count>0 and existing_count>=0)
