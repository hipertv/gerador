"""API-Football v3: whitelist de ligas, cliente autenticado e normalização."""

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

import base64,hashlib,io,json,re
from datetime import datetime
from zoneinfo import ZoneInfo
import httpx

LEAGUES={71:'Brasileirão Série A',72:'Brasileirão Série B',73:'Copa do Brasil',13:'Libertadores',11:'Sul-Americana',2:'Champions League',3:'Europa League',39:'Premier League',140:'La Liga',135:'Serie A Itália',78:'Bundesliga',61:'Ligue 1',94:'Liga Portugal',48:'Copa da Liga Inglesa',253:'MLS',307:'Liga Saudita'}
API='https://v3.football.api-sports.io'
class ProviderError(ValueError):pass

def normalize(data,day,timezone,league_ids):
    allowed={int(x) for x in league_ids}
    if not isinstance(data,dict) or not isinstance(data.get('response'),list):raise ProviderError('Resposta inesperada da API-Football.')
    if data.get('errors'):raise ProviderError('A API-Football recusou a consulta. Confira chave, limite e cobertura do plano.')
    if int((data.get('paging') or {}).get('total',1))>1:raise ProviderError('A API retornou páginas adicionais; consulta incompleta, dados anteriores preservados.')
    out=[];zone=ZoneInfo(timezone)
    for r in data['response']:
        league=r.get('league') or {};lid=league.get('id')
        if lid not in allowed:continue
        fixture=r.get('fixture') or {};teams=r.get('teams') or {};home=teams.get('home') or {};away=teams.get('away') or {}
        try:
            dt=datetime.fromisoformat(fixture['date'].replace('Z','+00:00'))
            if dt.tzinfo is None:raise ValueError()
            dt=dt.astimezone(zone);fid=int(fixture['id'])
            if dt.date().isoformat()!=day:continue
            if not home.get('name') or not away.get('name'):raise ValueError()
            status=(fixture.get('status') or {}).get('short','NS')
            if status in ('PST','CANC','ABD','AWD','WO'):continue
            out.append({'id':'apifootball-'+str(fid),'fixture_id':fid,'league_id':lid,'league':str(league.get('name') or LEAGUES.get(lid) or ('Liga '+str(lid)))[:160],'date':day,'time':dt.strftime('%H:%M'),'kickoff':dt.isoformat(),'home':str(home['name'])[:120],'away':str(away['name'])[:120],'home_id':int(home['id']) if home.get('id') else None,'away_id':int(away['id']) if away.get('id') else None,'status':status,'channels':[]})
        except (KeyError,ValueError,TypeError):raise ProviderError('Um jogo das ligas selecionadas veio incompleto. Dados anteriores preservados.')
    return sorted({g['id']:g for g in out}.values(),key=lambda g:(g['time'],g['league_id'],g['id']))

def fetch_games(key,day,timezone,league_ids):
    _r17_exigir_horario_football()
    try:
        with httpx.Client(timeout=35,follow_redirects=False,trust_env=False) as c:
            with c.stream('GET',API+'/fixtures',params={'date':day,'timezone':timezone},headers={'x-apisports-key':key,'Accept':'application/json'}) as r:
                if r.status_code in (401,403):raise ProviderError('Chave recusada pela API-Football. Confira a chave do painel API-Sports.')
                if r.status_code==429:raise ProviderError('Limite da API-Football atingido. Aguarde antes de consultar novamente.')
                r.raise_for_status();raw=bytearray()
                for b in r.iter_bytes():
                    raw.extend(b)
                    if len(raw)>8*1024*1024:raise ProviderError('Resposta da API grande demais.')
                data=json.loads(raw)
                games=normalize(data,day,timezone,league_ids)
                quota=r.headers.get('x-ratelimit-requests-remaining','')
                return games,quota
    except ProviderError:raise
    except Exception:raise ProviderError('Não foi possível consultar a API-Football. Tente novamente depois.')


def fetch_leagues(key):
    """Consulta o catálogo de ligas/competições disponível na API-Football."""
    _r17_exigir_horario_football()
    try:
        with httpx.Client(
            timeout=35,
            follow_redirects=False,
            trust_env=False
        ) as c:
            with c.stream(
                'GET',
                API+'/leagues',
                headers={
                    'x-apisports-key': key,
                    'Accept': 'application/json'
                }
            ) as r:
                if r.status_code in (401,403):
                    raise ProviderError(
                        'Chave recusada pela API-Football. Confira a chave do painel API-Sports.'
                    )

                if r.status_code == 429:
                    raise ProviderError(
                        'Limite da API-Football atingido. Aguarde antes de consultar novamente.'
                    )

                r.raise_for_status()

                raw = bytearray()

                for b in r.iter_bytes():
                    raw.extend(b)

                    if len(raw) > 16*1024*1024:
                        raise ProviderError(
                            'Catálogo de ligas retornado pela API é grande demais.'
                        )

                data = json.loads(raw)

        if not isinstance(data,dict) or not isinstance(data.get('response'),list):
            raise ProviderError(
                'Resposta inesperada da API-Football ao consultar as ligas.'
            )

        if data.get('errors'):
            raise ProviderError(
                'A API-Football recusou a consulta de ligas.'
            )

        out = []

        for item in data['response']:
            league = item.get('league') or {}
            country = item.get('country') or {}

            try:
                lid = int(league['id'])
                name = str(league['name']).strip()
            except (KeyError,ValueError,TypeError):
                continue

            if not name:
                continue

            seasons = []

            for season in item.get('seasons') or []:
                year = season.get('year')

                if isinstance(year,int):
                    seasons.append(year)

            out.append({
                'id': lid,
                'name': name[:160],
                'type': str(league.get('type') or '')[:40],
                'logo': str(league.get('logo') or '')[:500],
                'country': str(country.get('name') or '')[:120],
                'country_code': str(country.get('code') or '')[:20],
                'flag': str(country.get('flag') or '')[:500],
                'seasons': sorted(set(seasons), reverse=True),
            })

        out.sort(
            key=lambda x: (
                x['country'].casefold(),
                x['name'].casefold(),
                x['id']
            )
        )

        return out

    except ProviderError:
        raise
    except Exception:
        raise ProviderError(
            'Não foi possível consultar as ligas da API-Football.'
        )

def sanitize_logo(data):
    from PIL import Image,ImageOps
    if not data:return ''
    try:
        raw=base64.b64decode(data,validate=True)
        if len(raw)>2*1024*1024:raise ValueError()
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height>16000000:raise ValueError()
            im=ImageOps.exif_transpose(im).convert('RGBA');im.thumbnail((600,300))
            buf=io.BytesIO();im.save(buf,'PNG');return base64.b64encode(buf.getvalue()).decode()
    except Exception:raise ValueError('Envie uma logo PNG/JPG de até 2 MB e 16 megapixels.')
