"""Funções puras: programação, M3U e correspondência exata de canais."""
import hashlib, html, ipaddress, json, re, socket, unicodedata
from datetime import date
from urllib.parse import urlparse, urljoin
import httpx

def norm(s):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', str(s)).encode('ascii','ignore').decode().lower())

def channel_base(s):
    n=norm(re.sub(r'\b(?:4K|UHD|FHD|HD|SD|H265|HEVC)\b','',s,flags=re.I))
    return {'sporttv':'sportv','pfc':'premiereclubes','premierefc':'premiereclubes','premiereclub':'premiereclubes'}.get(n,n)

def clean(s):
    return re.sub(r'[\r\n\x00-\x1f"]',' ',str(s)).strip()

def safe_url(url):
    p=urlparse(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password:
        raise ValueError('Informe uma URL HTTP/HTTPS válida.')
    return p

def fetch_public(url, limit=20*1024*1024):
    # Resolve uma vez por salto e conecta no IP validado, preservando Host e TLS SNI.
    with httpx.Client(timeout=35, follow_redirects=False, trust_env=False) as client:
        for _ in range(4):
            p=safe_url(url); port=p.port or (443 if p.scheme=='https' else 80)
            ips={v[4][0] for v in socket.getaddrinfo(p.hostname,port,type=socket.SOCK_STREAM)}
            if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
                raise ValueError('A fonte deve usar um endereço público.')
            ip=sorted(ips)[0]; host='['+ip+']' if ':' in ip else ip
            pinned=p._replace(netloc=f'{host}:{port}').geturl()
            with client.stream('GET',pinned,headers={'Host':p.netloc,'User-Agent':'XUI-Gestor/0.2'},extensions={'sni_hostname':p.hostname.encode()}) as r:
                if r.status_code in (301,302,303,307,308):
                    url=urljoin(url,r.headers['location']);continue
                r.raise_for_status(); data=bytearray()
                for b in r.iter_bytes():
                    data.extend(b)
                    if len(data)>limit:raise ValueError('Fonte excede o limite de tamanho.')
                return data.decode('utf-8-sig',errors='replace')
    raise ValueError('Redirecionamentos em excesso.')

def read_m3u(text):
    if len(text.encode())>20*1024*1024:raise ValueError('Limite de 20 MB por lista.')
    entries=[]; pending=None
    for raw in text.splitlines():
        line=raw.lstrip('\ufeff').strip()
        if line.upper().startswith('#EXTINF:'):
            match=re.match(r'''#EXTINF:(?:[^,"']|"[^"]*"|'[^']*')*,(.*)$''',line,re.I)
            attrs={m[0]:m[1] or m[2] for m in re.findall(r'''([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')''',line)}
            pending={'name':clean(match[1] if match else attrs.get('tvg-name','')),'group':clean(attrs.get('group-title','Sem categoria')),'icon':attrs.get('tvg-logo',''),'tvg_id':attrs.get('tvg-id','')}
        elif line and not line.startswith('#') and pending:
            safe_url(line)
            if not pending['name']:raise ValueError('Item sem nome.')
            pending['url']=line
            pending['id']=hashlib.sha256((pending['group']+'|'+pending['name']+'|'+line).encode()).hexdigest()[:24]
            entries.append(pending);pending=None
            if len(entries)>30000:raise ValueError('Limite de 30.000 itens por lista.')
    if not entries:raise ValueError('Nenhum item M3U válido encontrado.')
    return entries

def m3u(entries):
    lines=['#EXTM3U']
    for e in entries:
        lines.extend([f'#EXTINF:-1 tvg-id="{clean(e.get("tvg_id",""))}" tvg-name="{clean(e["name"])}" tvg-logo="{clean(e.get("icon",""))}" group-title="{clean(e.get("group","Sem categoria"))}",{clean(e["name"])}',e['url']])
    return '\n'.join(lines)+'\n'

def parse_games(text, day):
    """Aceita feed JSON contratado/próprio ou HTML do formato do pacote enviado."""
    date.fromisoformat(day)
    try:
        data=json.loads(text)
        rows=data.get('games',data.get('jogos',[])) if isinstance(data,dict) else data
    except json.JSONDecodeError:
        rows=[]
        for b in re.split(r'<div[^>]+id="liga-header-logo-[^"]+"',text,flags=re.I)[1:]:
            def txt(v):return html.unescape(re.sub('<[^>]+>','',v)).strip()
            league=re.search(r'<img[^>]+alt="([^"]+)"',b,re.I)
            hour=re.search(r'<time[^>]*>(.*?)</time>',b,re.I|re.S)
            teams=re.findall(r'<span[^>]*truncate text-xs font-semibold[^>]*>(.*?)</span>',b,re.I|re.S)
            channels=re.findall(r'<span[^>]*font-bold uppercase tracking-wide[^>]*>(.*?)</span>',b,re.I|re.S)
            if league and hour and len(teams)>=2:
                rows.append({'league':txt(league[1]),'time':txt(hour[1]),'home':txt(teams[0]),'away':txt(teams[1]),'channels':[txt(x) for x in channels]})
    if not isinstance(rows,list) or len(rows)>3000:raise ValueError('Programação inválida ou com mais de 3.000 jogos.')
    out=[]
    for r in rows:
        if not isinstance(r,dict):raise ValueError('Jogo inválido.')
        row={k:clean(r.get(k,r.get(alias,''))) for k,alias in [('league','liga'),('time','horario'),('home','time1'),('away','time2')]}
        row['date']=str(r.get('date',r.get('data_jogo',day)))
        if row['date']!=day:continue
        if not all(row.values()) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',row['time']):raise ValueError('Jogo sem liga, times ou horário HH:MM válido.')
        channels=r.get('channels',r.get('canais',r.get('canais_txt',[])))
        if isinstance(channels,str):channels=re.split(r'[,;\n]',channels)
        if not isinstance(channels,list):raise ValueError('Canais inválidos.')
        row['channels']=[clean(c) for c in channels if clean(c)][:30]
        row['id']=hashlib.sha256('|'.join([day,row['league'],row['home'],row['away']]).encode()).hexdigest()[:24]
        out.append(row)
    if not out:raise ValueError('Nenhum jogo reconhecido. A programação anterior foi preservada; confira a fonte ou envie JSON.')
    return list({r['id']:r for r in out}.values())

def generate(games, entries, maps, config):
    leagues={norm(x) for x in config.get('leagues',[]) if norm(x)}; teams={norm(x) for x in config.get('teams',[]) if norm(x)}
    quality=config.get('quality','FHD'); orders={'AUTO':['4K','FHD','HD','SD'],'FHD':['FHD','HD','SD','4K'],'HD':['HD','FHD','SD','4K'],'SD':['SD','HD','FHD','4K']}
    def rank(e):
        tokens=e['name'].upper().split(); order=orders.get(quality,orders['FHD'])
        return (next((i for i,q in enumerate(order) if q in tokens),9),e['name'])
    by_id={e['id']:e for e in entries}; result=[]; missing=[]
    for g in sorted(games,key=lambda x:(x['time'],x['id'])):
        if leagues or teams:
            if norm(g['league']) not in leagues and not ({norm(g['home']),norm(g['away'])}&teams):continue
        candidates=[]; used=set()
        for channel in g['channels']:
            mapping=next((m for m in maps if channel_base(channel) in [channel_base(m['name'])]+[channel_base(a) for a in m.get('aliases',[])]),None)
            matches=[by_id[i] for i in mapping['entry_ids'] if i in by_id] if mapping else [e for e in entries if channel_base(e['name'])==channel_base(channel)]
            candidates.append(sorted(matches,key=rank))
        for i in range(30):
            for group in candidates:
                if i<len(group) and group[i]['url'] not in used:used.add(group[i]['url'])
                else:continue
                e=group[i]; name=f'{g["time"]} - {g["home"]} x {g["away"]}'
                key=g['id']+':'+str(len(used))
                result.append({**e,'id':key,'key':hashlib.sha256(key.encode()).hexdigest(),'type':'live','name':name+(f' ALT {len(used)-1}' if len(used)>1 else ''),'group':config.get('category','Jogos do Dia'),'icon':config.get('logo') or e.get('icon',''),'tvg_id':e.get('tvg_id','')})
                if len(used)>=config.get('max_channels',3):break
            if len(used)>=config.get('max_channels',3):break
        if not used:missing.append({'game':f'{g["home"]} x {g["away"]}','channels':g['channels']})
    return result,missing
