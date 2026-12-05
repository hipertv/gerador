"use client";
import {useEffect,useState} from 'react';
import {Button} from '@/components/ui/button';import {Input} from '@/components/ui/input';import {toast} from 'sonner';
import RemoteMediaAdmin from './remote-media-admin';
import BotAdmin from "./bot-admin";
import InfoServersBotAdmin from "./infoserversbot-admin";
type R=Record<string,any>;
const money=(n:number)=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format((n||0)/100);
export default function AdminConsole({call,user}:{call:(p:string,m?:string,b?:any)=>Promise<any>,user:R}){
 const [pane,setPane]=useState(()=>{
  if(typeof window==="undefined") return 'overview';
  return sessionStorage.getItem('atualize.admin.pane') || 'overview';
}),[overview,setOverview]=useState<R>({}),[gateways,setGateways]=useState<R>({}),[clients,setClients]=useState<R[]>([]),[invoices,setInvoices]=useState<R[]>([]),[servers,setServers]=useState<R[]>([]),[audit,setAudit]=useState<R[]>([]),[plans,setPlans]=useState<R[]>([]),[holds,setHolds]=useState<R[]>([]),[busy,setBusy]=useState(false),[query,setQuery]=useState(''),[mail,setMail]=useState<R>({});
 const [footballCatalog,setFootballCatalog]=useState<R[]>([]);
 const [footballEnabled,setFootballEnabled]=useState<number[]>([]);
 const [footballSearch,setFootballSearch]=useState('');
 const [footballLoaded,setFootballLoaded]=useState(false);

 const PLAN_MENU_LABELS:Record<string,string>={
  servers:'Servidores XUI',
  import:'Importar M3U',
  sources:'Fontes e AutoSync',
  movies:'Filmes',
  series:'Séries',
  live:'Canais ao vivo',
  history:'Histórico',
  playlists:'Listas M3U',
  mapping:'Mapeamento de canais',
  destinations:'Destinos automáticos',
  tools:'Manutenção do XUI',
  sports:'Gerar Conteúdos',
  referrals:'Indicações',
  clientsettings:'Configurações'
 };

 const [planMenus,setPlanMenus]=useState<Record<string,string[]>>({});
 const [planMenusLoaded,setPlanMenusLoaded]=useState<Record<string,boolean>>({});

 async function loadPlanMenus(planId:string){
  const data=await call('/admin/plans/'+planId+'/menus');
  setPlanMenus(current=>({
   ...current,
   [planId]:Array.isArray(data?.menus)?data.menus:[]
  }));
  setPlanMenusLoaded(current=>({...current,[planId]:true}));
 }

 function togglePlanMenu(planId:string,key:string){
  setPlanMenus(current=>{
   const selected=current[planId]||[];
   return {
    ...current,
    [planId]:selected.includes(key)
     ?selected.filter(x=>x!==key)
     :[...selected,key]
   };
  });
 }

 async function savePlanMenus(planId:string){
  await call(
   '/admin/plans/'+planId+'/menus',
   'POST',
   {menus:planMenus[planId]||[]}
  );
  toast.success('Recursos do plano salvos.');
 }
 useEffect(()=>{
  if(typeof window!=="undefined"){
    sessionStorage.setItem(
      'atualize.admin.pane',
      pane
    );
  }
 },[pane]);

 const run=async(fn:()=>Promise<void>)=>{setBusy(true);try{await fn()}catch(e){toast.error((e as Error).message)}finally{setBusy(false)}};
 async function load(){
 const requests=[['/admin/overview',setOverview],['/admin/gateways',setGateways],['/admin/clients',setClients],['/admin/invoices',setInvoices],['/admin/servers',setServers],['/admin/audit',setAudit],['/admin/plans',setPlans],['/admin/financial-holds',setHolds],['/admin/mail',setMail]] as const;
 const results=await Promise.allSettled(requests.map(async([path,save])=>{(save as any)(await call(path))}));
 const failures=results.flatMap((r,i)=>r.status==='rejected'?[requests[i][0]]:[]);
 if(failures.length)throw Error('Não foi possível carregar: '+failures.join(', ')+'. Use Atualizar para tentar novamente.');
 }

 async function loadFootballLeagues(){
  const data=await call('/admin/media/leagues');
  setFootballCatalog(Array.isArray(data?.leagues)?data.leagues:[]);
  setFootballEnabled(
   Array.isArray(data?.enabled)
    ?data.enabled.map((x:any)=>Number(x))
    :[]
  );
  setFootballLoaded(true);
 }

 async function saveFootballLeagues(){
  if(!footballEnabled.length){
   throw Error('Habilite pelo menos uma liga.');
  }
  await call(
   '/admin/media/leagues',
   'POST',
   {leagues:footballEnabled}
  );
  toast.success('Ligas habilitadas salvas.');
 }

 function toggleFootballLeague(id:number){
  setFootballEnabled(current=>
   current.includes(id)
    ?current.filter(x=>x!==id)
    :[...current,id]
  );
 }

 const filteredFootballCatalog=footballCatalog.filter(item=>{
  const q=footballSearch.trim().toLowerCase();
  if(!q)return true;

  return [
   item.id,
   item.name,
   item.type,
   item.country,
   item.country_code
  ].some(v=>
   String(v??'').toLowerCase().includes(q)
  );
 });

 useEffect(()=>{if(user.role==='admin')run(load)},[user.id]);
 if(user.role!=='admin')return <p>Acesso exclusivo do administrador.</p>;
 function submit(e:React.FormEvent<HTMLFormElement>,fn:(f:FormData)=>Promise<void>){e.preventDefault();const form=e.currentTarget;run(async()=>{await fn(new FormData(form));form.reset();await load();toast.success('Alteração salva.')})}
 return <div className="ws-admin ws-admin-pro">

  <aside className="ws-admin-sidebar">

    <div className="ws-admin-sidebar-brand">
      <div className="ws-admin-sidebar-logo">AT</div>
      <div>
        <strong>ATUALIZE</strong>
        <small>ADMINISTRAÇÃO</small>
      </div>
    </div>

    <nav className="ws-admin-sidebar-nav">

      <div className="ws-admin-nav-group">
        <span>PRINCIPAL</span>

        <button
          className={pane==='overview'?'active':''}
          onClick={()=>setPane('overview')}
        >
          <b>▦</b> Resumo
        </button>

        <button
          className={pane==='clients'?'active':''}
          onClick={()=>setPane('clients')}
        >
          <b>👥</b> Clientes
        </button>

        <button
          className={pane==='plans'?'active':''}
          onClick={()=>setPane('plans')}
        >
          <b>💳</b> Planos
        </button>

        <button
          className={pane==='payments'?'active':''}
          onClick={()=>setPane('payments')}
        >
          <b>💰</b> Cobranças
        </button>
      </div>

      <div className="ws-admin-nav-group">
        <span>AUTOMAÇÕES</span>

        <button
          className={pane==='gateways'?'active':''}
          onClick={()=>setPane('gateways')}
        >
          <b>🔌</b> Integrações
        </button>

        <button
          className={pane==='bot'?'active':''}
          onClick={()=>setPane('bot')}
        >
          <b>🤖</b> Bot Telegram
        </button>

        <button
          className={pane==='infoserversbot'?'active':''}
          onClick={()=>setPane('infoserversbot')}
        >
          <b>🚀</b> INFOSERVERSBOT
        </button>

        <button
          className={pane==='remote'?'active':''}
          onClick={()=>setPane('remote')}
        >
          <b>📡</b> Envio remoto
        </button>
      </div>

      <div className="ws-admin-nav-group">
        <span>SISTEMA</span>

        <button
          className={pane==='servers'?'active':''}
          onClick={()=>setPane('servers')}
        >
          <b>🖥️</b> Servidores
        </button>

        <button
          className={pane==='audit'?'active':''}
          onClick={()=>setPane('audit')}
        >
          <b>📋</b> Auditoria
        </button>
      </div>

    </nav>

    <button
      className="ws-admin-refresh"
      onClick={()=>run(load)}
    >
      ↻ Atualizar dados
    </button>

  </aside>

  <main className="ws-admin-main">

    <div className="ws-admin-main-head">
      <div>
        <span>ATUALIZE / ADMINISTRAÇÃO</span>
        <h2>{
          pane==='overview'?'Visão geral':
          pane==='clients'?'Clientes':
          pane==='plans'?'Planos e valores':
          pane==='payments'?'Cobranças':
          pane==='gateways'?'Integrações':
          pane==='bot'?'Bot Telegram':
          pane==='infoserversbot'?'INFOSERVERSBOT':
          pane==='remote'?'Envio remoto':
          pane==='servers'?'Servidores':
          'Auditoria'
        }</h2>
        <p>Gerencie sua operação em um único lugar.</p>
      </div>
    </div>
 {pane==='overview'&&<div className="stats">{[['Clientes',overview.clients],['Assinantes ativos',overview.active],['Recebido',money(overview.paid_cents)],['Cobranças pendentes',overview.pending],['Servidores',overview.servers],['Mídias na fila',overview.media_pending]].map(([name,n])=><div className="stat" key={name}><small>{name}</small><strong>{n??'—'}</strong></div>)}</div>}
 {pane==='gateways'&&<div className="ws-two">{['mercadopago','paggpay'].map(name=><section className="panel ws-projects" key={name}><h3>{name==='mercadopago'?'Mercado Pago':'Paggpay'}</h3><p>{name==='mercadopago'?'Checkout, confirmação de pagamento e renovação por fatura.':'Credenciais privadas. Ativação depende da documentação oficial da API; cobranças ainda indisponíveis.'}</p><form onSubmit={e=>submit(e,async f=>{await call('/admin/gateways/'+name,'POST',{enabled:f.get('enabled')==='on',access_token:f.get('token'),webhook_secret:f.get('secret'),account_id:f.get('account'),public_url:f.get('public'),return_url:f.get('return')})})}><label>ID da conta<Input name="account" defaultValue={gateways[name]?.account_id}/></label><label>Access Token / API Key<Input name="token" type="password" autoComplete="new-password" placeholder={gateways[name]?.configured?'Configurado · deixe em branco para manter':'Cadastre a credencial'}/></label><label>Segredo de assinatura do webhook<Input name="secret" type="password" autoComplete="new-password" placeholder={gateways[name]?.webhook_configured?'Configurado · deixe em branco para manter':'Segredo do webhook'}/></label><label>URL HTTPS pública da API ATUALIZE<Input type="url" name="public" defaultValue={gateways[name]?.public_url}/></label><label>URL HTTPS de retorno ao painel<Input type="url" name="return" defaultValue={gateways[name]?.return_url}/></label><label><input name="enabled" type="checkbox" defaultChecked={!!gateways[name]?.enabled} disabled={name==='paggpay'}/> Habilitar cobranças</label><Button disabled={busy}>Salvar credenciais</Button>{name==='mercadopago'&&<Button type="button" variant="outline" disabled={busy} onClick={()=>run(async()=>{await call('/admin/gateways/mercadopago/test','POST');toast.success('Credenciais conferidas com o provedor.')})}>Testar conexão</Button>}</form>{name==='mercadopago'&&<p>Webhook: <code>{gateways[name]?.public_url||'https://SUA-API'}/payments/mercadopago/webhook</code></p>}</section>)}<section className="panel ws-projects"><h3>E-mail de cobrança automático</h3><form onSubmit={e=>submit(e,async f=>{await call('/admin/mail','POST',{enabled:f.get('enabled')==='on',host:f.get('host'),port:Number(f.get('port')),username:f.get('username'),password:f.get('password'),sender:f.get('sender'),security:f.get('security')})})}><label>Servidor SMTP<Input name="host" required defaultValue={mail.host}/></label><label>Porta<Input name="port" type="number" required defaultValue={mail.port||587}/></label><label>Usuário<Input name="username" defaultValue={mail.username}/></label><label>Senha<Input name="password" type="password" autoComplete="new-password" placeholder={mail.password_configured?'Configurada · em branco mantém':''}/></label><label>Remetente<Input name="sender" type="email" required defaultValue={mail.sender}/></label><label>Segurança<select name="security" defaultValue={mail.security||'starttls'}><option value="starttls">STARTTLS</option><option value="ssl">TLS direto</option></select></label><label><input name="enabled" type="checkbox" defaultChecked={mail.enabled}/> Enviar cobranças por e-mail</label><Button disabled={busy}>Salvar e-mail</Button></form></section><section className="panel ws-projects">
<h3>API-Football central</h3>

<p>
 Somente administradores podem alterar.
 A chave nunca é retornada ao navegador.
</p>

<form onSubmit={e=>submit(e,async f=>{
 await call('/admin/media/provider','POST',{
  api_key:f.get('key')
 })
})}>
 <Input
  name="key"
  type="password"
  required
  autoComplete="new-password"
  placeholder="Chave API-Football"
 />
 <Button disabled={busy}>Salvar chave</Button>
</form>

<hr/>

<h3>Ligas e competições</h3>

{!footballLoaded?(
 <div>
  <p>
   Escolha quais competições da API-Football
   ficarão disponíveis para os clientes.
  </p>

  <Button
   type="button"
   disabled={busy}
   onClick={()=>run(loadFootballLeagues)}
  >
   Carregar catálogo de ligas
  </Button>
 </div>
):(
 <div>
  <p>
   <b>{footballCatalog.length}</b> competições no catálogo
   {' · '}
   <b>{footballEnabled.length}</b> habilitadas
  </p>

  <Input
   value={footballSearch}
   onChange={e=>setFootballSearch(e.target.value)}
   placeholder="Buscar liga, país, tipo ou ID"
  />

  <div
   style={{
    display:'flex',
    flexWrap:'wrap',
    gap:8,
    margin:'12px 0'
   }}
  >
   <Button
    type="button"
    variant="outline"
    disabled={busy||!filteredFootballCatalog.length}
    onClick={()=>{
     const ids=filteredFootballCatalog.map(
      x=>Number(x.id)
     );

     setFootballEnabled(current=>
      Array.from(new Set([...current,...ids]))
     );
    }}
   >
    Marcar resultados
   </Button>

   <Button
    type="button"
    variant="outline"
    disabled={busy||!filteredFootballCatalog.length}
    onClick={()=>{
     const ids=new Set(
      filteredFootballCatalog.map(
       x=>Number(x.id)
      )
     );

     setFootballEnabled(current=>
      current.filter(id=>!ids.has(id))
     );
    }}
   >
    Desmarcar resultados
   </Button>

   <Button
    type="button"
    variant="outline"
    disabled={busy}
    onClick={()=>
     setFootballEnabled(
      footballCatalog.map(x=>Number(x.id))
     )
    }
   >
    Marcar todas
   </Button>

   <Button
    type="button"
    variant="outline"
    disabled={busy}
    onClick={()=>setFootballEnabled([])}
   >
    Desmarcar todas
   </Button>
  </div>

  <div
   style={{
    maxHeight:520,
    overflowY:'auto',
    border:'1px solid rgba(127,127,127,.25)',
    borderRadius:10,
    padding:10,
    marginBottom:12
   }}
  >
   {filteredFootballCatalog.length===0?(
    <p>Nenhuma competição encontrada.</p>
   ):(
    filteredFootballCatalog.map(item=>{
     const id=Number(item.id);
     const checked=footballEnabled.includes(id);

     return (
      <label
       key={id}
       style={{
        display:'flex',
        alignItems:'center',
        gap:10,
        padding:'8px 4px',
        cursor:'pointer',
        borderBottom:
         '1px solid rgba(127,127,127,.12)'
       }}
      >
       <input
        type="checkbox"
        checked={checked}
        onChange={()=>
         toggleFootballLeague(id)
        }
       />

       {item.logo?(
        <img
         src={item.logo}
         alt=""
         width={28}
         height={28}
         style={{
          objectFit:'contain'
         }}
        />
       ):null}

       <span style={{flex:1}}>
        <b>{item.name}</b>

        <small
         style={{
          display:'block',
          opacity:.7
         }}
        >
         {item.country||'Internacional'}
         {' · '}
         {item.type||'Competição'}
         {' · ID '}
         {id}
        </small>
       </span>
      </label>
     );
    })
   )}
  </div>

  <div
   style={{
    display:'flex',
    flexWrap:'wrap',
    gap:8,
    alignItems:'center'
   }}
  >
   <Button
    type="button"
    disabled={
     busy||
     !footballEnabled.length
    }
    onClick={()=>
     run(saveFootballLeagues)
    }
   >
    Salvar ligas habilitadas
   </Button>

   <Button
    type="button"
    variant="outline"
    disabled={busy}
    onClick={()=>
     run(loadFootballLeagues)
    }
   >
    Recarregar catálogo
   </Button>

   <span>
    {footballEnabled.length} selecionadas
   </span>
  </div>
 </div>
)}
</section><section className="panel ws-projects"><h3>TMDB — filmes e capas</h3><p>{gateways.tmdb?.configured?'Chave configurada.':'Cadastre uma chave API v3.'}</p><form onSubmit={e=>submit(e,async f=>{await call('/admin/tmdb','POST',{api_key:f.get('key')})})}><Input name="key" type="password" required autoComplete="new-password"/><Button disabled={busy}>Salvar TMDB</Button></form></section></div>}
 {pane==='clients'&&<><section className="panel ws-projects"><h3>Cadastrar cliente</h3><form className="ws-template-bar" onSubmit={e=>submit(e,async f=>{await call('/admin/client-create','POST',{name:f.get('name'),email:f.get('email'),password:f.get('password')})})}><Input name="name" placeholder="Nome" required/><Input name="email" type="email" placeholder="E-mail" required/><Input name="password" type="password" minLength={12} placeholder="Senha inicial (12 caracteres)" required/><Button disabled={busy}>Criar cliente</Button></form></section><Input placeholder="Filtrar por nome ou e-mail" value={query} onChange={e=>setQuery(e.target.value)}/>{clients.filter(c=>c.role==='client'&&(c.name+' '+c.email).toLowerCase().includes(query.toLowerCase())).map(c=><section className="panel ws-projects" key={c.id}><h3>{c.name} <small>{c.email}</small></h3><form className="ws-template-bar" onSubmit={e=>submit(e,async f=>{await call('/admin/clients/'+c.id,'POST',{plan_id:f.get('plan'),expires:Math.floor(new Date(String(f.get('expires'))).getTime()/1000),blocked:f.get('blocked')==='on'})})}><label>Plano<select name="plan" defaultValue={c.plan_id||''} required><option value="">Selecione</option>{plans.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label><label>Vencimento (horário local)<Input name="expires" type="datetime-local" defaultValue={new Date((c.expires||Date.now()/1000)*1000-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16)} required/></label><label><input type="checkbox" name="blocked" defaultChecked={!!c.blocked}/> Bloqueio manual</label><Button disabled={busy}>Salvar acesso</Button><Button type="button" variant="outline" onClick={()=>run(async()=>{if(confirm('Encerrar todas as sessões deste cliente?')){await call('/admin/clients/'+c.id+'/revoke-sessions','POST');toast.success('Sessões encerradas.')}})}>Encerrar sessões</Button></form><form className="ws-template-bar" onSubmit={e=>submit(e,async f=>{await call('/admin/clients/'+c.id+'/password','POST',{password:f.get('password')})})}><Input name="password" type="password" minLength={12} required placeholder="Nova senha (12 caracteres)"/><Button variant="outline" disabled={busy}>Redefinir senha</Button></form></section>)}</>}
 {pane==='plans'&&<>
  {[{},...plans].map((p,i)=>
   <section className="panel ws-projects" key={p.id||'new'}>
    <h3>{p.name||'Novo plano'}</h3>

    <form
     className="ws-template-bar"
     onSubmit={e=>submit(e,async f=>{
      await call(
       '/admin/plans'+(p.id?'/'+p.id:''),
       'POST',
       {
        name:f.get('name'),
        price_cents:Math.round(Number(f.get('price'))*100),
        days:Number(f.get('days')),
        server_limit:Number(f.get('limit'))
       }
      )
     })}
    >
     <Input name="name" placeholder="Nome" defaultValue={p.name} required/>

     <label>
      Preço R$
      <Input
       name="price"
       type="number"
       min="1"
       step="0.01"
       defaultValue={p.price_cents?p.price_cents/100:29.9}
       required
      />
     </label>

     <label>
      Dias
      <Input
       name="days"
       type="number"
       min="1"
       max="366"
       defaultValue={p.days||30}
       required
      />
     </label>

     <label>
      Servidores
      <Input
       name="limit"
       type="number"
       min="1"
       max="1000"
       defaultValue={p.server_limit||1}
       required
      />
     </label>

     <Button disabled={busy}>Salvar</Button>

     {p.id&&
      <Button
       type="button"
       variant="outline"
       onClick={()=>run(async()=>{
        await call(
         '/admin/plans/'+p.id+
         '/availability?enabled='+!p.active,
         'POST'
        );
        await load();
       })}
      >
       {p.active?'Desativar vendas':'Ativar vendas'}
      </Button>
     }
    </form>

    {p.id&&
     <div style={{
      marginTop:22,
      padding:'20px',
      border:'1px solid rgba(148,163,184,.18)',
      borderRadius:14,
      background:'rgba(15,23,42,.025)'
     }}>
      <div style={{
       display:'flex',
       justifyContent:'space-between',
       alignItems:'flex-start',
       gap:16,
       flexWrap:'wrap',
       marginBottom:16
      }}>
       <div>
        <h4 style={{
         margin:0,
         fontSize:16,
         fontWeight:700
        }}>
         Recursos do plano
        </h4>

        <p style={{
         opacity:.68,
         margin:'5px 0 0',
         fontSize:13
        }}>
         Defina quais áreas estarão disponíveis para os clientes deste plano.
        </p>
       </div>

       {planMenusLoaded[p.id]&&
        <span style={{
         padding:'6px 10px',
         borderRadius:999,
         fontSize:12,
         fontWeight:700,
         background:'rgba(34,197,94,.10)',
         border:'1px solid rgba(34,197,94,.22)'
        }}>
         {(planMenus[p.id]||[]).length} de {Object.keys(PLAN_MENU_LABELS).length} liberados
        </span>
       }
      </div>

      {!planMenusLoaded[p.id]?
       <Button
        type="button"
        variant="outline"
        disabled={busy}
        onClick={()=>run(()=>loadPlanMenus(p.id))}
       >
        Gerenciar permissões
       </Button>
       :
       <>
        <div style={{
         display:'grid',
         gridTemplateColumns:'repeat(auto-fit,minmax(210px,1fr))',
         gap:10,
         marginBottom:18
        }}>
         {Object.entries(PLAN_MENU_LABELS).map(([key,label])=>{
          const ativo=(planMenus[p.id]||[]).includes(key);

          return (
           <button
            type="button"
            key={key}
            onClick={()=>togglePlanMenu(p.id,key)}
            style={{
             display:'flex',
             alignItems:'center',
             justifyContent:'space-between',
             gap:12,
             width:'100%',
             minHeight:58,
             padding:'11px 13px',
             textAlign:'left',
             cursor:'pointer',
             borderRadius:10,
             border:ativo
              ?'1px solid rgba(34,197,94,.55)'
              :'1px solid rgba(148,163,184,.20)',
             background:ativo
              ?'rgba(34,197,94,.09)'
              :'rgba(148,163,184,.035)',
             opacity:ativo?1:.62,
             transition:'all .15s ease'
            }}
           >
            <span style={{
             display:'flex',
             flexDirection:'column',
             gap:3
            }}>
             <strong style={{
              fontSize:13,
              fontWeight:650
             }}>
              {label}
             </strong>

             <small style={{
              fontSize:11,
              opacity:.72
             }}>
              {ativo?'Disponível para o cliente':'Oculto para o cliente'}
             </small>
            </span>

            <span style={{
             flex:'0 0 auto',
             padding:'4px 7px',
             borderRadius:7,
             fontSize:10,
             fontWeight:800,
             background:ativo
              ?'rgba(34,197,94,.16)'
              :'rgba(148,163,184,.10)'
            }}>
             {ativo?'✓ LIBERADO':'REMOVIDO'}
            </span>
           </button>
          );
         })}
        </div>

        <div style={{
         display:'flex',
         alignItems:'center',
         justifyContent:'space-between',
         gap:10,
         flexWrap:'wrap',
         paddingTop:15,
         borderTop:'1px solid rgba(148,163,184,.14)'
        }}>
         <div style={{
          display:'flex',
          gap:8,
          flexWrap:'wrap'
         }}>
          <Button
           type="button"
           variant="outline"
           onClick={()=>
            setPlanMenus(current=>({
             ...current,
             [p.id]:Object.keys(PLAN_MENU_LABELS)
            }))
           }
          >
           ✓ Liberar todos
          </Button>

          <Button
           type="button"
           variant="outline"
           onClick={()=>
            setPlanMenus(current=>({
             ...current,
             [p.id]:[]
            }))
           }
          >
           × Remover todos
          </Button>
         </div>

         <Button
          type="button"
          disabled={busy}
          onClick={()=>run(()=>savePlanMenus(p.id))}
         >
          Salvar permissões
         </Button>
        </div>
       </>
      }
     </div>
    }
   </section>
  )}
 </>}
 {pane==='payments'&&<><section className="panel ws-projects"><h3>Conferir pagamento no Mercado Pago</h3><form className="ws-template-bar" onSubmit={e=>submit(e,async f=>{await call('/admin/payments/reconcile/'+encodeURIComponent(String(f.get('id'))),'POST')})}><Input name="id" placeholder="ID numérico do pagamento" pattern="[0-9]+" required/><Button disabled={busy}>Consultar e reconciliar</Button></form><p>O valor, a conta recebedora e a referência são conferidos no provedor antes de liberar acesso.</p></section><section className="panel ws-projects"><h3>Cobranças</h3><div className="ops-table-wrap"><table><thead><tr><th>Cliente</th><th>Valor</th><th>Status</th><th>Vencimento</th><th/></tr></thead><tbody>{invoices.map(i=><tr key={i.id}><td>{i.name}<small>{i.email}</small></td><td>{money(i.amount_cents)}</td><td>{i.status}</td><td>{new Date(i.due*1000).toLocaleDateString('pt-BR')}</td><td>{i.payment_url?<a href={i.payment_url} target="_blank" rel="noreferrer">Abrir cobrança</a>:i.status==='pending'&&<Button variant="ghost" onClick={()=>run(async()=>{if(confirm('Cancelar cobrança ainda não emitida?')){await call('/admin/invoices/'+i.id+'/cancel','POST');await load()}})}>Cancelar</Button>}</td></tr>)}</tbody></table></div></section>{holds.map(h=><section key={h.invoice_id} className="panel ws-projects"><b>Retenção financeira: {h.reason}</b><p>Cliente {h.user_id} · cobrança {h.invoice_id}</p><Button variant="outline" onClick={()=>run(async()=>{if(confirm('Liberar a retenção após análise?')){await call('/admin/financial-holds/'+h.invoice_id+'/release','POST');await load()}})}>Liberar retenção</Button></section>)}</>}
 {pane==='bot'&&<BotAdmin call={call}/>} {pane==='infoserversbot'&&<InfoServersBotAdmin call={call}/>} {pane==='remote'&&<RemoteMediaAdmin call={call}/>}
 {pane==='servers'&&<section className="panel ws-projects"><h3>Servidores de todos os clientes</h3>{servers.map(s=><div key={s.id}><b>{s.name}</b><span>{s.email}</span><small>{s.heartbeat>Date.now()/1000-120?'Conectado':'Sem contato recente'}</small></div>)}</section>}
 {pane==='audit'&&<section className="panel ws-projects"><h3>Auditoria administrativa e pagamentos</h3>{audit.map(a=><div key={a.id}><b>{a.action}</b><small>{a.target} · {new Date(a.created*1000).toLocaleString('pt-BR')}</small></div>)}</section>}
  </main>
 </div>
}
