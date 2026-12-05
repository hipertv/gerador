"use client";
import {useEffect,useState} from 'react';
import {Button} from '@/components/ui/button';
import {Input} from '@/components/ui/input';
import {Checkbox} from '@/components/ui/checkbox';
import {toast} from 'sonner';
type Item=Record<string,any>;
type Props={call:(path:string,method?:string,body?:unknown)=>Promise<any>};
const quals=['SD','HD','FHD','4K'];
const today=()=>new Date().toLocaleDateString('sv-SE',{timeZone:'America/Sao_Paulo'});
export default function JogosDiaPreview({call}:Props){
 const [day,setDay]=useState(today());
 const [servers,setServers]=useState<Item[]>([]),[playlists,setPlaylists]=useState<Item[]>([]);
 const [server_id,setServer]=useState(''),[playlist_id,setPlaylist]=useState('');
 const [options,setOptions]=useState<{servers:Item[],bouquets:Item[]}>({servers:[],bouquets:[]});
 const [xui_server_id,setLb]=useState(0),[bouquet_ids,setBouquets]=useState<number[]>([]);
 const [mode,setMode]=useState<'live'|'direct'>('live'),[qualities,setQualities]=useState<string[]>(['HD','FHD']);
 const [global_logo,setLogo]=useState(''),[games,setGames]=useState<Item[]>([]),[sourceEntries,setSourceEntries]=useState<Item[]>([]);
 const [mapping,setMapping]=useState<Record<string,Record<string,string>>>({});
 const [preview,setPreview]=useState<Item|null>(null),[busy,setBusy]=useState(false);
 const [testPick,setTestPick]=useState(''),[testConfirm,setTestConfirm]=useState(false),[testJob,setTestJob]=useState('');
 useEffect(()=>{Promise.all([call('/servers'),call('/sports/playlists'),call('/sports/jogos/fonte/config')]).then(([s,p,c])=>{
  setServers(Array.isArray(s)?s:[]);setPlaylists(Array.isArray(p)?p:[]);
  if(c?.server_id){setServer(c.server_id);setPlaylist(c.playlist_id||'');setLb(c.xui_server_id||0);setBouquets(c.bouquet_ids||[]);setMode(c.mode||'live');setQualities(c.qualities||['HD','FHD']);setLogo(c.global_logo||'');setMapping(c.mapping||{})}
 }).catch((e:any)=>toast.error(e.message));},[call]);
 useEffect(()=>{if(!server_id){setOptions({servers:[],bouquets:[]});return}call('/sports/jogos/fonte/options/'+encodeURIComponent(server_id)).then(setOptions).catch((e:any)=>toast.error(e.message));},[server_id,call]);
 useEffect(()=>{if(!playlist_id){setSourceEntries([]);return}call('/sports/playlists/'+encodeURIComponent(playlist_id)+'/entries').then(r=>setSourceEntries(Array.isArray(r)?r:[])).catch((e:any)=>toast.error(e.message));},[playlist_id,call]);
 useEffect(()=>{call('/sports/program/'+day).then(r=>setGames(r?.games||[])).catch(()=>setGames([]));},[day,call]);
 const config={server_id,playlist_id,xui_server_id,bouquet_ids,mode,qualities,global_logo,mapping,enabled:false,schedule:'00:30',timezone:'America/Sao_Paulo'};
 const valid=!!server_id&&!!playlist_id&&xui_server_id>0&&bouquet_ids.length>0&&qualities.length>0;
 const changeMap=(game:string,q:string,id:string)=>{setMapping(old=>({...old,[game]:{...(old[game]||{}),[q]:id}}));setPreview(null)};
 const submit=async(save:boolean)=>{if(!valid){toast.error('Selecione fonte, LB, bouquet e qualidade.');return}setBusy(true);setPreview(null);setTestPick('');setTestConfirm(false);setTestJob('');
  try{if(save){await call('/sports/jogos/fonte/config','POST',config);toast.success('Configuração salva por cliente. Automação ainda não habilitada.')}else{
    const r=await call('/sports/jogos/fonte/preview?day='+encodeURIComponent(day),'POST',config);setPreview(r)}}catch(e:any){toast.error(e.message)}finally{setBusy(false)};
 };
 return <section className="panel" style={{padding:24}}>
  <div className="panel-heading"><div><h2>Jogos do Dia — M3U/Xtream</h2><p>Origem: fonte cadastrada. Destino: XUI conectado.</p></div><span className="tag">PRÉVIA — SEM ENVIO</span></div>
  <div className="grid gap-3 md:grid-cols-3" style={{marginBottom:15}}>
   <label>Data (Brasília)<Input type="date" value={day} onChange={e=>{setDay(e.target.value);setPreview(null)}}/></label>
   <label>Servidor XUI<select className="w-full h-11 rounded-md border bg-transparent px-2" value={server_id} onChange={e=>{setServer(e.target.value);setLb(0);setBouquets([]);setPreview(null)}}><option value="">Selecione</option>{servers.map(s=><option key={s.id} value={s.id}>{s.name||s.id}</option>)}</select></label>
   <label>Fonte M3U/Xtream<select className="w-full h-11 rounded-md border bg-transparent px-2" value={playlist_id} onChange={e=>{setPlaylist(e.target.value);setPreview(null)}}><option value="">Selecione</option>{playlists.map(s=><option key={s.id} value={s.id}>{s.name||s.id}</option>)}</select></label>
  </div>
  <div className="grid gap-3 md:grid-cols-3" style={{marginBottom:15}}>
   <label>LB / servidor responsável<select className="w-full h-11 rounded-md border bg-transparent px-2" value={xui_server_id} onChange={e=>{setLb(Number(e.target.value));setPreview(null)}}><option value={0}>Selecione</option>{options.servers.map(s=><option key={s.id} value={s.id}>{s.name||s.id}</option>)}</select></label>
   <label>Modo<select className="w-full h-11 rounded-md border bg-transparent px-2" value={mode} onChange={e=>{setMode(e.target.value as 'live'|'direct');setPreview(null)}}><option value="live">Live</option><option value="direct">Direct Source</option></select></label>
   <label>Categoria<Input readOnly value="⚽ JOGOS DO DIA"/></label>
  </div>
  <div className="rounded-lg border p-4" style={{marginBottom:15}}><strong>Bouquets do XUI</strong><div className="flex flex-wrap gap-3" style={{marginTop:10}}>{options.bouquets.map(b=><label key={b.id} className="flex items-center gap-2"><Checkbox checked={bouquet_ids.includes(Number(b.id))} onCheckedChange={v=>{setBouquets(old=>v===true?[...old,Number(b.id)]:old.filter(x=>x!==Number(b.id)));setPreview(null)}}/>{b.name||b.id}</label>)}</div></div>
  <div className="rounded-lg border p-4" style={{marginBottom:15}}><strong>Qualidades de todos os jogos</strong><div className="flex flex-wrap gap-4" style={{marginTop:10}}>{quals.map(q=><label key={q} className="flex items-center gap-2"><Checkbox checked={qualities.includes(q)} onCheckedChange={v=>{setQualities(old=>v===true?[...old,q]:old.filter(x=>x!==q));setPreview(null)}}/>{q}</label>)}</div>
   <label className="block" style={{marginTop:14}}>URL da imagem global para os canais<Input placeholder="https://.../logo.png" value={global_logo} onChange={e=>{setLogo(e.target.value);setPreview(null)}}/></label><p style={{fontSize:12}}>Upload direto da imagem ainda não disponível nesta versão.</p>
  </div>
  <div className="rounded-lg border p-4" style={{marginBottom:15}}>
    <Button variant="outline" disabled={busy||games.length===0} onClick={async()=>{
      setBusy(true);
      try{
        const result=await call('/sports/jogos/emissoras/consultar/'+encodeURIComponent(day),'POST');
        setGames(result.games||[]);setPreview(null);
        toast.success('Emissoras consultadas: '+result.enriched+' jogos complementados. Confira os canais da sua fonte.');
      }catch(e:any){toast.error(e.message)}finally{setBusy(false)}
    }}>Buscar emissoras (gerador de capas)</Button>
    <p style={{fontSize:12,marginTop:8}}>Busca complementar em futebol.tv.br e 365Scores; indisponibilidade não apaga mapeamentos. Os LBs e bouquets abaixo vêm do inventário real do XUI.</p>
  </div>
  <div className="rounded-lg border p-4" style={{marginBottom:15}}><h3>Jogos ({games.length}) e mapeamentos</h3><p style={{fontSize:12}}>Quando não houver emissora, escolha um canal da fonte para cada qualidade. Sem correspondência confirmada, o canal não será criado.</p>
    {games.map(g=><div key={g.id} className="border-b py-3"><span className="sr-only">Selecione a fonte por qualidade para {g.home} contra {g.away}</span><p>{(g.channels||[]).join(', ')||'Emissora não informada'}</p><div className="grid gap-2 md:grid-cols-2">{qualities.map(q=><label key={g.id+q}><strong className="block mb-2">{`${g.home} x ${g.away} - ${String(g.time||'').replace(':','h')} - ${q}`}</strong><select className="w-full h-10 rounded-md border bg-transparent px-2" value={mapping[String(g.id)]?.[q]||''} onChange={e=>changeMap(String(g.id),q,e.target.value)}><option value="">Correspondência automática / revisar</option>{sourceEntries.filter(x=>new RegExp('(?:^|\\W)'+q+'(?:$|\\W)','i').test(String(x.name))).map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></label>)}</div></div>)}
  </div>
  <div className="flex flex-wrap gap-2"><Button disabled={busy||!valid} onClick={()=>submit(false)}>Gerar prévia</Button><Button variant="outline" disabled={busy||!valid} onClick={()=>submit(true)}>Salvar configuração</Button></div>
  {preview&&<div className="rounded-lg border p-4" style={{marginTop:18}}><h3>{preview.total_games} jogos • {preview.total_channels} canais previstos</h3><p>Por qualidade: {Object.entries(preview.by_quality||{}).map(([k,v])=>`${k}: ${v}`).join(' · ')}</p><p>Categoria: {preview.category_id?'reutilizar existente':'criar após autorização'}</p>
   {(preview.entries||[]).map((e:Item,i:number)=><p key={i} className="border-b py-2">{e.name} — {e.source_entry_id}</p>)}
   {(preview.review||[]).map((r:Item,i:number)=><p key={'r'+i}>Revisar jogo {r.game_id}, {r.quality}: {r.reason}</p>)}
   <div className="rounded-lg border p-3" style={{marginTop:12}}>
     <strong>Teste real controlado — somente 1 canal</strong>
     <p style={{fontSize:12}}>Não substitui, exclui ou arquiva os outros canais. A criação depende das permissões do agente e da ativação XUI.</p>
     <select className="w-full h-10 rounded-md border bg-transparent px-2" value={testPick} onChange={e=>setTestPick(e.target.value)}>
      <option value="">Escolha um canal da prévia</option>
      {(preview.entries||[]).map((e:Item,i:number)=><option key={i} value={String(e.game_id)+'|'+String(e.quality)}>{e.name}</option>)}
     </select>
     <label className="flex items-center gap-2 mt-3"><Checkbox checked={testConfirm} onCheckedChange={v=>setTestConfirm(v===true)}/>Confirmo a criação real de UM canal no XUI selecionado</label>
     <Button disabled={busy||!testConfirm||!testPick} style={{marginTop:10}} onClick={async()=>{
       const [game_id,quality]=testPick.split('|');
       setBusy(true);
       try{
        const r=await call('/sports/jogos/fonte/teste-um-canal','POST',{config,day,game_id,quality,confirmed:true});
        toast.success('Tarefa enviada. Confira o resultado em Jobs; não significa que o canal já foi ativado.');
        setTestJob(String(r.job_id||''));setTestConfirm(false);
       }catch(e:any){toast.error(e.message)}finally{setBusy(false)}
     }}>Confirmar e enviar 1 canal de teste</Button>
     {testJob&&<p className="text-sm mt-2">Tarefa: {testJob}. Verifique o status e a reprodução no XUI.</p>}
   </div><p style={{fontSize:12}}>{preview.notice}</p></div>}
 </section>
}
