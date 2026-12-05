"""Operações locais com prévia, controle de concorrência e backups privados."""
import hashlib,json,os,re,secrets,subprocess,time
from pathlib import Path
from urllib.parse import urlparse,urlunparse

FIELDS={'stream_display_name','stream_icon','stream_source','channel_id','epg_id'}

def encode(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,default=str)
def fingerprint(v):return hashlib.sha256(encode(v).encode()).hexdigest()
def store_dir(agent):
    p=Path(agent.cfg.get('extension_data','/var/lib/xui-gestor-agent/extensions'))
    p.mkdir(parents=True,exist_ok=True,mode=0o700);os.chmod(p,0o700)
    return p

def save_private(path,data):
    fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:f.write(encode(data));f.flush();os.fsync(f.fileno())

def safe_id(s):
    if not re.fullmatch(r'[a-f0-9]{32}',s):raise ValueError('Identificador inválido.')
    return s

def finish(agent,j,result):
    cmd=agent.cfg.get('post_import_command')
    if cmd:subprocess.run(cmd,check=True,timeout=300,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    agent.progress(j,result,'completed' if cmd else 'pending_activation')

def execute_extension(agent,j):
    with agent.connect() as c:
        with c.cursor() as q:
            q.execute("SELECT GET_LOCK('xui_gestor_import',5) AS locked")
            if not q.fetchone()['locked']:raise ValueError('Outra operação está em andamento.')
        try:
            if j['kind']=='games':games(agent,c,j)
            else:maintenance(agent,c,j)
        finally:
            c.rollback()
            with c.cursor() as q:q.execute("SELECT RELEASE_LOCK('xui_gestor_import')")

def games(agent,c,j):
    agent.validate_options(j['options']);items=j['entries']
    if not items or len(items)>30000:raise ValueError('Lista de jogos vazia ou grande demais.')
    apply=bool(agent.cfg.get('apply_imports',False))
    result={'mode':'apply' if apply else 'dry_run','total':len(items),'checked':0,'created':0,'updated':0,'stage':'Enviando jogos'}
    try:
        for item in items:
            if item['type']!='live':raise ValueError('Tipo incompatível.')
            if apply:
                outcome=agent.upsert(c,item,j,{})
                result[outcome]=result.get(outcome,0)+1
            result['checked']+=1;agent.progress(j,result)
        if apply:
            # Arquiva somente canais deste destino de DIAS ANTERIORES. Não apaga streams nem processos.
            prefix='XUIGESTOR:games-'+j['destination_id']+'-'
            current='XUIGESTOR:'+j['source_id']+':'
            with c.cursor() as q:
                q.execute('SELECT id,notes FROM streams WHERE notes LIKE %s FOR UPDATE',(prefix+'%',))
                old=[r['id'] for r in q.fetchall() if r['notes'][len(prefix):len(prefix)+10]<j['day']]
                if old:
                    q.execute('SELECT id,bouquet_channels FROM bouquets FOR UPDATE')
                    for b in q.fetchall():
                        ids=json.loads(b['bouquet_channels'] or '[]')
                        if not isinstance(ids,list):raise ValueError('Bouquet incompatível.')
                        remaining=[i for i in ids if int(i) not in old]
                        if ids!=remaining:q.execute('UPDATE bouquets SET bouquet_channels=%s WHERE id=%s',(json.dumps(remaining),b['id']))
                    for id in old:q.execute("UPDATE streams SET category_id='[]' WHERE id=%s",(id,))
                result['archived']=len(old)
            agent.report_at=0;agent.progress(j,result) # Valida lease/cancelamento imediatamente antes do commit.
            c.commit();result['message']='Jogos gravados; jogos antigos deste destino foram arquivados.'
            finish(agent,j,result)
        else:
            c.rollback();result['message']='Simulação concluída. Habilite apply_imports no agente para gravar.'
            agent.progress(j,result,'review')
    except Exception:c.rollback();raise

def domain_change(url,old,new):
    p=urlparse(url)
    if (p.hostname or '').lower()!=old.lower():return url
    if not new:return None
    target=urlparse(new if '://' in new else p.scheme+'://'+new)
    if target.scheme not in ('http','https') or not target.hostname or target.username or target.path not in ('','/') or target.query or target.fragment:
        raise ValueError('Use somente domínio/porta ou origem HTTP/HTTPS.')
    return urlunparse((target.scheme,target.netloc,p.path,p.params,p.query,p.fragment))

def build_changes(q,j,agent):
    op=j['operation'];changes=[]
    if op=='restore':
        original=Path(store_dir(agent))/('backup-'+safe_id(j['find'])+'.json')
        doc=json.loads(original.read_text())
        for change in doc['changes']:
            if change['table']=='streams_categories':raise ValueError('Restauração de categoria excluída exige revisão local do backup.')
            changes.append({**change,'before':change['after'],'after':change['before']})
        return changes
    if op=='empty_categories':
        q.execute('SELECT * FROM streams_categories');cats=q.fetchall();used=set()
        for table in ['streams','streams_series']:
            q.execute('SELECT category_id FROM '+table)
            for row in q.fetchall():
                value=json.loads(row['category_id'] or '[]')
                if not isinstance(value,list):raise ValueError('Categoria incompatível; exclusão interrompida.')
                used.update(int(i) for i in value)
        used.update(int(x['parent_id']) for x in cats if x.get('parent_id'))
        for cat in cats:
            if cat['id'] not in used and (not j['ids'] or cat['id'] in j['ids']):changes.append({'table':'streams_categories','id':cat['id'],'before':cat,'after':None})
        if len(changes)>300:raise ValueError('Selecione até 300 categorias por vez.')
        return changes
    if op=='top_movies':
        bid=j['bouquet_id']
        q.execute('SELECT id,bouquet_movies FROM bouquets WHERE id=%s',(bid,));b=q.fetchone()
        if not b:raise ValueError('Bouquet inexistente.')
        q.execute('SELECT id,movie_properties FROM streams WHERE type=%s',(agent.types['movie'],));ranked=[]
        for r in q.fetchall():
            try:rating=float(json.loads(r['movie_properties'] or '{}').get('rating',0))
            except (ValueError,AttributeError,TypeError):continue
            if rating>0:ranked.append((rating,r['id']))
        if not ranked:raise ValueError('Não há avaliações nos filmes do XUI.')
        ids=[id for rating,id in sorted(ranked,reverse=True)[:10]]
        return [{'table':'bouquets','id':bid,'before':{'bouquet_movies':b['bouquet_movies']},'after':{'bouquet_movies':json.dumps(ids)}}]
    if not j['ids']:raise ValueError('Selecione os IDs dos canais antes de gerar a prévia.')
    q.execute('SELECT id,stream_display_name,stream_icon,stream_source,channel_id,epg_id FROM streams WHERE type=%s AND id IN ('+','.join(['%s']*len(j['ids']))+')',(agent.types['live'],*j['ids']))
    rows=q.fetchall()
    if len(rows)!=len(set(j['ids'])):raise ValueError('Um dos IDs não é um canal ao vivo existente.')
    if op=='epg':
        q.execute('SELECT id FROM epg WHERE id=%s',(j['epg_id'],))
        if not q.fetchone() or not j['channel_id']:raise ValueError('Informe EPG existente e identificador do canal XMLTV.')
    for row in rows:
        before={};after={}
        if op=='rename':
            if not j['find']:raise ValueError('Informe o trecho a substituir.')
            before={'stream_display_name':row['stream_display_name']};after={'stream_display_name':row['stream_display_name'].replace(j['find'],j['replace'])}
            if not after['stream_display_name'].strip():raise ValueError('Nome do canal não pode ficar vazio.')
        elif op=='logos':
            before={'stream_icon':row['stream_icon']}
            value=domain_change(row['stream_icon'] or '',j['find'],j['replace']) if j['find'] else j['replace']
            if not value or urlparse(value).scheme not in ('http','https'):raise ValueError('Informe logo HTTP/HTTPS válido.')
            after={'stream_icon':value}
        elif op in ('domain','source_order'):
            sources=json.loads(row['stream_source'] or '[]')
            if not isinstance(sources,list) or any(not isinstance(x,str) for x in sources):raise ValueError('Fontes incompatíveis.')
            if op=='domain':
                if not j['find'] or '/' in j['find']:raise ValueError('Origem deve ser apenas o domínio, sem protocolo.')
                new=[v for v in (domain_change(x,j['find'],j['replace']) for x in sources) if v]
            else:
                priority=[x.strip().lower() for x in j['find'].split(',') if x.strip()]
                def rank(url):
                    host=(urlparse(url).hostname or '').lower()
                    return priority.index(host) if host in priority else len(priority)
                new=sorted(sources,key=rank)
            if not new:raise ValueError('A operação deixaria um canal sem fonte.')
            before={'stream_source':row['stream_source']};after={'stream_source':json.dumps(new)}
        elif op=='epg':before={'epg_id':row['epg_id'],'channel_id':row['channel_id']};after={'epg_id':j['epg_id'],'channel_id':j['channel_id']}
        else:raise ValueError('Operação inválida.')
        if before!=after:changes.append({'table':'streams','id':row['id'],'before':before,'after':after})
    return changes

def current(q,ch):
    if ch['table'] not in ('streams','bouquets','streams_categories'):raise ValueError('Tabela inválida.')
    keys=list(ch['before'])
    valid=FIELDS if ch['table']=='streams' else {'bouquet_movies'} if ch['table']=='bouquets' else set(ch['before'])
    if not set(keys)<=valid or any(not re.fullmatch('[a-zA-Z_]+',k) for k in keys):raise ValueError('Campo inválido.')
    q.execute('SELECT '+','.join('`'+k+'`' for k in keys)+' FROM '+ch['table']+' WHERE id=%s FOR UPDATE',(ch['id'],))
    return q.fetchone()

def maintenance(agent,c,j):
    op=j['operation'];path=store_dir(agent)
    with c.cursor() as q:
        if op=='search':
            q.execute('SELECT id,stream_display_name,category_id,stream_icon,epg_id,channel_id FROM streams WHERE type=%s AND stream_display_name LIKE %s ORDER BY id LIMIT 100',(agent.types['live'],'%'+j['query']+'%'))
            rows=q.fetchall();c.rollback();agent.progress(j,{'rows':rows,'message':'Até 100 canais. Refine a busca para localizar outros.'},'completed');return
        if not j['apply']:
            changes=build_changes(q,j,agent);token=secrets.token_hex(24)
            save_private(path/('preview-'+safe_id(j['id'])+'.json'),{'token':token,'created':int(time.time()),'request':{k:v for k,v in j.items() if k not in ('id','lease','kind')},'changes':changes})
            # Fontes e senhas de listas não são devolvidas nos resultados dos jobs.
            public=[]
            for ch in changes:
                def redacted(v):return {k:('[fontes protegidas]' if k=='stream_source' else x) for k,x in (v or {}).items()}
                public.append({'id':ch['id'],'table':ch['table'],'before':redacted(ch['before']),'after':redacted(ch['after']) if ch['after'] is not None else None})
            c.rollback();agent.progress(j,{'preview_token':token,'changes':public,'total':len(changes),'message':'Prévia válida por 30 minutos; a aplicação verifica se os registros continuam iguais.'},'completed');return
        if not agent.cfg.get('allow_maintenance',False):raise ValueError('Habilite allow_maintenance no agente após revisar a prévia.')
        doc=json.loads((path/('preview-'+safe_id(j['preview_job_id'])+'.json')).read_text())
        if not secrets.compare_digest(doc['token'],j['preview_token']) or time.time()-doc['created']>1800:raise ValueError('Prévia expirada.')
        expected={**doc['request'],'apply':True,'preview_job_id':j['preview_job_id']}
        request={k:v for k,v in j.items() if k not in ('id','lease','kind','preview_token')}
        if request!=expected:raise ValueError('As opções da prévia mudaram.')
        changes=doc['changes']
        if op=='empty_categories' and build_changes(q,j,agent)!=changes:raise ValueError('As categorias mudaram. Gere nova prévia.')
        backup=path/('backup-'+safe_id(j['id'])+'.json')
        # Se a mesma aplicação já comitou antes de perder conexão, responder idempotentemente.
        if backup.exists():
            if all(current(q,ch)==ch['after'] for ch in changes):
                c.rollback();finish(agent,j,{'message':'Operação já aplicada; backup preservado.','backup_id':j['id'],'total':len(changes)});return
        for ch in changes:
            if current(q,ch)!=ch['before']:raise ValueError('Um registro mudou desde a prévia. Nenhuma alteração aplicada.')
        if not backup.exists():save_private(backup,{'created':int(time.time()),'operation':op,'changes':changes})
        for ch in changes:
            if ch['after'] is None:q.execute('DELETE FROM streams_categories WHERE id=%s',(ch['id'],))
            else:
                keys=list(ch['after']);q.execute('UPDATE '+ch['table']+' SET '+','.join('`'+k+'`=%s' for k in keys)+' WHERE id=%s',tuple(ch['after'].values())+(ch['id'],))
        agent.report_at=0;agent.progress(j,{'stage':'Aplicando alterações','total':len(changes)})
        c.commit()
    finish(agent,j,{'message':'Alterações aplicadas. Backup privado salvo no agente.','backup_id':j['id'],'total':len(changes)})
