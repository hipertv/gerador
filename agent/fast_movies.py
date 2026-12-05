"""Importação streaming em lotes. Sem rede TMDB; preserva metadados de filmes existentes."""
import hashlib,json,time,subprocess
from m3u import parse,normalize

def execute(agent,j):
    o=j['options'];agent.validate_options(o)
    apply=bool(agent.cfg.get('apply_imports',False)); batch_size=max(50,min(1000,int(agent.cfg.get('movie_batch_size',500))))
    selected=set(o.get('selected_categories') or [])
    result={'mode':'apply' if apply else 'dry_run','stage':'Envio em lotes' if apply else 'Simulação','content_type':'movie','total':o.get('selected_total',0),'checked':0,'read':0,'created':0,'updated':0,'skipped':0,'adult_skipped':0,'review':0,'ignored':0,'speed':0,'eta_seconds':0,'recent_items':[],'issues':[]}
    started=time.monotonic();prefix='XUIGESTOR:'+j['source_id']+':'
    with agent.connect() as c:
        with c.cursor() as q:
            q.execute("SELECT GET_LOCK('xui_gestor_import',5) AS locked")
            if not q.fetchone()['locked']:raise ValueError('Outra importação está em execução.')
        try:
            with c.cursor() as q:
                q.execute('SELECT id,notes,stream_display_name,tmdb_id FROM streams WHERE type=%s',(agent.types['movie'],));existing=q.fetchall()
                names={normalize(r['stream_display_name']) for r in existing};tmdbs={str(r['tmdb_id']) for r in existing if r['tmdb_id']}
                markers={}
                for r in existing:
                    if (r['notes'] or '').startswith(prefix):
                        if r['notes'] in markers:raise ValueError('Identificador duplicado no XUI.')
                        markers[r['notes']]=r['id']
                q.execute('SELECT id,category_name,category_type,is_adult FROM streams_categories');cats=q.fetchall()
            catcache={(r['category_name'],int(r['is_adult'] or 0)):r['id'] for r in reversed(cats) if r['category_type']=='movie'}
            catids={r['id']:r for r in cats};pending=[];seen=set()
            def report(force=False):
                result['speed']=round(result['checked']/max(.001,time.monotonic()-started),1)
                result['eta_seconds']=int(max(0,result['total']-result['checked'])/result['speed']) if result['speed'] else 0
                if force:agent.report_at=0
                agent.progress(j,result)
            def flush():
                if not pending:return
                new=[];updates=[];links={};insert_marks=[]
                with c.cursor() as q:
                    for item,meta,adult in pending:
                        marker=prefix+item['key'];id=markers.get(marker)
                        group=(o.get('destination_name_map') or {}).get(item['group']) or item['group']
                        fixed=(o.get('category_map') or {}).get(item['group']) or o.get('category_id')
                        if fixed:
                            cat=catids.get(int(fixed))
                            if not cat or cat['category_type']!='movie' or int(cat.get('is_adult') or 0)!=int(adult):raise ValueError('Categoria escolhida incompatível com o filme.')
                            cid=int(fixed)
                        else:
                            key=(group,int(adult));cid=catcache.get(key)
                            if not cid:
                                if apply:
                                    q.execute('INSERT INTO streams_categories(category_name,category_type,is_adult,parent_id) VALUES(%s,%s,%s,0)',(group,'movie',int(adult)));cid=q.lastrowid
                                else:cid=-1
                                catcache[key]=cid
                        bids=(o.get('adult_bouquet_ids') or []) if adult else o.get('bouquet_ids',[])
                        if adult and not bids:raise ValueError('Selecione bouquet adulto para os filmes adultos.')
                        if not apply:continue
                        values=(json.dumps([cid]),item['name'],json.dumps([item['url']]),item['icon'])
                        if id:
                            updates.append(values+(id,))
                            for bid in bids:links.setdefault(bid,set()).add(id)
                        else:
                            props=json.dumps({'name':item['name'],'movie_image':item['icon']},ensure_ascii=False)
                            new.append((agent.types['movie'],)+values+(marker,1,item.get('tvg_id',''),meta or None,props,int(time.time())))
                            insert_marks.append((marker,bids))
                    if apply:
                        if new:q.executemany('INSERT INTO streams(type,category_id,stream_display_name,stream_source,stream_icon,notes,direct_source,channel_id,tmdb_id,movie_properties,added) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',new)
                        if updates:q.executemany('UPDATE streams SET category_id=%s,stream_display_name=%s,stream_source=%s,stream_icon=%s,direct_source=1 WHERE id=%s',updates)
                        if insert_marks:
                            q.execute('SELECT id,notes FROM streams WHERE notes IN ('+','.join(['%s']*len(insert_marks))+')',tuple(m for m,_ in insert_marks))
                            found={r['notes']:r['id'] for r in q.fetchall()}
                            if len(found)!=len(insert_marks):raise ValueError('Não foi possível confirmar IDs do lote.')
                            markers.update(found)
                            for mark,bids in insert_marks:
                                for bid in bids:links.setdefault(bid,set()).add(found[mark])
                        ids=[markers[prefix+it['key']] for it,_,_ in pending]
                        q.executemany('INSERT INTO streams_servers(stream_id,server_id,on_demand) VALUES(%s,%s,0) ON DUPLICATE KEY UPDATE on_demand=0',[(id,o['server_id']) for id in ids])
                        for bid,additions in links.items():
                            q.execute('SELECT bouquet_movies FROM bouquets WHERE id=%s FOR UPDATE',(bid,));b=q.fetchone()
                            if not b:raise ValueError('Bouquet removido durante o envio.')
                            ids=json.loads(b['bouquet_movies'] or '[]')
                            if not isinstance(ids,list):raise ValueError('Bouquet incompatível.')
                            known={int(i) for i in ids};ids.extend(sorted(additions-known))
                            q.execute('UPDATE bouquets SET bouquet_movies=%s WHERE id=%s',(json.dumps(ids),bid))
                        report(True);c.commit()
                        result['created']+=len(new);result['updated']+=len(updates)
                    else:c.rollback()
                result['checked']+=len(pending);pending.clear();report()
            for item in parse(agent.safe_lines(j['url']),'movie'):
                result['read']+=1
                if 'error' in item:
                    result['review']+=1
                    if len(result['issues'])<30:result['issues'].append({'name':item.get('name',''),'reason':item['error']})
                    report();continue
                if selected and item['group'] not in selected:result['ignored']+=1;report();continue
                marker=prefix+item['key'];name=normalize(item['name']);tid=item.get('tmdb_id','');tid=int(tid) if str(tid).isdigit() else None
                adult=agent.is_adult_item(item,{})
                if adult and not o.get('allow_adult'):result['adult_skipped']+=1;result['checked']+=1;report();continue
                if marker in seen or (marker not in markers and not o.get('allow_duplicates') and (name in names or (tid and str(tid) in tmdbs))):
                    result['skipped']+=1;result['checked']+=1;report();continue
                seen.add(marker);names.add(name)
                if tid:tmdbs.add(str(tid))
                pending.append((item,tid,adult));result['current_item']=item['name'];result['current_category']=item['group']
                if len(pending)>=batch_size:flush()
                report()
            flush();result['current_item']='';result['stage']='Concluído';result['message']='Lotes confirmados no banco.' if apply else 'Simulação concluída; nenhuma gravação.'
            if apply:
                from extensions import finish
                finish(agent,j,result)
            else:agent.progress(j,result,'review')
        except Exception:c.rollback();raise
        finally:
            with c.cursor() as q:q.execute("SELECT RELEASE_LOCK('xui_gestor_import')")
