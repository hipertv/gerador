"use client";
import {useState,useEffect,useCallback,type FormEvent} from 'react';
import {LayoutDashboard,RefreshCw,Server,Film,Layers,Link2,History,Users,Wallet,Gift,Settings,ArrowUpRight,Plus,Upload,Check,AlertCircle,ChevronRight,LogOut,Play,Radio,Search,ShieldCheck,Loader2,Copy,FileText,Trash2,Bell} from 'lucide-react';
import {SidebarProvider,Sidebar,SidebarHeader,SidebarContent,SidebarGroup,SidebarGroupLabel,SidebarMenu,SidebarMenuItem,SidebarMenuButton,SidebarFooter,SidebarInset,SidebarTrigger} from '@/components/ui/sidebar';
import {Button} from '@/components/ui/button';
import {Input} from '@/components/ui/input';
import {Label} from '@/components/ui/label';
import {Select,SelectTrigger,SelectValue,SelectContent,SelectItem} from '@/components/ui/select';
import {Switch} from '@/components/ui/switch';
import {Checkbox} from '@/components/ui/checkbox';
import {Table,TableHeader,TableHead,TableRow,TableBody,TableCell} from '@/components/ui/table';
import {Dialog,DialogContent,DialogHeader,DialogTitle,DialogDescription} from '@/components/ui/dialog';
import {Toaster,toast} from 'sonner';

import Operations from './operations';
import MediaStudio from './media-studio';
import JogosDiaPreview from './jogos-dia-preview';
import CreativeStudio from './creative-studio';
import AdminConsole from './admin-console';
import FastMovies from './fast-movies';
import ClientSettings from './client-settings';
type Row=Record<string,any>;
const DEFAULT_API='https://169.58.184.175:8443';
const names:Record<string,string>={admin:'Administração ATUALIZE',media:'Gerador de jogos',sports:'Gerar Conteúdos',jogos:'Jogos do Dia',playlists:'Listas M3U',mapping:'Mapeamento de canais',destinations:'Destinos automáticos',tools:'Manutenção do XUI',overview:'Visão geral',import:'Importar M3U',sources:'Fontes e AutoSync',movies:'Filmes',series:'Séries',live:'Canais ao vivo',history:'Histórico',servers:'Servidores XUI',billing:'Minha assinatura',referrals:'Indicações',clients:'Clientes',plans:'Planos e valores',clientsettings:'Configurações',settings:'Configurações'};
const money=(n:number)=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(n/100);
const date=(n:number)=>n?new Date(n*1000).toLocaleString('pt-BR'):'—';
function Picker({value,onChange,options,placeholder='Selecione'}:{value:string,onChange:(s:string)=>void,options:{value:string,label:string}[],placeholder?:string}){return <Select value={value} onValueChange={onChange}><SelectTrigger className="w-full h-11"><SelectValue placeholder={placeholder}/></SelectTrigger><SelectContent>{options.map(o=><SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}</SelectContent></Select>}
function Field({label,children}:{label:string,children:React.ReactNode}){return <div className="field"><Label>{label}</Label>{children}</div>}
function Empty({icon:Icon=Layers,title,text,action}:{icon?:any,title:string,text:string,action?:React.ReactNode}){return <div className="empty"><Icon size={30}/><h3>{title}</h3><p>{text}</p>{action}</div>}

import SalesPage from "./sales-page";

function WebstreamLogin({
 register,
 setRegister,
 busy,
 onSubmit
}:{
 register:boolean,
 setRegister:(v:boolean)=>void,
 busy:boolean,
 onSubmit:(e:FormEvent<HTMLFormElement>)=>void
}){
 const [showPassword,setShowPassword]=useState(false);

 return <div className="ws-auth-page">

  <section className="ws-auth-brand">

   <div className="ws-auth-brand-inner">

    <div className="ws-auth-logo">

     <div className="brand-mark">
      A<span>T</span>
     </div>

     <div>
      <strong>
       ATUALIZE
      </strong>

      <small>
       CONTROLE & SINCRONIZAÇÃO
      </small>
     </div>

    </div>

    <div className="ws-auth-copy">

     <span className="ws-auth-eyebrow">
      SUA OPERAÇÃO EM UM SÓ LUGAR
     </span>

     <h1>
      Controle seu servidor
      com mais velocidade
      e organização.
     </h1>

     <p>
      Sincronização, jogos, banners,
      automações e gerenciamento
      centralizados em uma única plataforma.
     </p>

    </div>

    <div className="ws-auth-benefits">

     <div>
      <span>01</span>

      <div>
       <strong>
        Sincronização inteligente
       </strong>

       <p>
        Gerencie conteúdos e fontes
        sem processos manuais repetitivos.
       </p>
      </div>
     </div>

     <div>
      <span>02</span>

      <div>
       <strong>
        Ferramentas automatizadas
       </strong>

       <p>
        Jogos, banners, vídeos,
        EPG e recursos do XUI.
       </p>
      </div>
     </div>

     <div>
      <span>03</span>

      <div>
       <strong>
        Controle centralizado
       </strong>

       <p>
        Servidores, clientes e
        conteúdos em um único painel.
       </p>
      </div>
     </div>

    </div>

    <div className="ws-auth-compatible">

     <small>
      COMPATÍVEL COM
     </small>

     <div>
      <span>XUI ONE</span>
      <span>Xtream UI</span>
      <span>Xtream Codes</span>
      <span>XC VM</span>
     </div>

    </div>

   </div>

   <div className="ws-auth-glow ws-auth-glow-one"/>
   <div className="ws-auth-glow ws-auth-glow-two"/>

  </section>


  <section className="ws-auth-form-side">

   <div className="ws-auth-language">
    🇧🇷 Português
   </div>

   <div className="ws-auth-form-box">

    <div className="ws-auth-mobile-logo">

     <div className="brand-mark">
      A<span>T</span>
     </div>

     <strong>
      ATUALIZE
     </strong>

    </div>

    <span className="ws-auth-form-eyebrow">
     ATUALIZE
    </span>

    <h2>
     {register
      ?'Crie sua conta'
      :'Bem-vindo de volta!'
     }
    </h2>

    <p className="ws-auth-subtitle">
     {register
      ?'Preencha seus dados para começar.'
      :'Entre com seus dados para acessar sua conta.'
     }
    </p>


    <form
     className="ws-auth-form"
     onSubmit={onSubmit}
    >

     {register&&
      <label>
       <span>Seu nome</span>

       <Input
        name="name"
        required
        minLength={2}
        placeholder="Seu nome"
        autoComplete="name"
       />
      </label>
     }


     <label>
      <span>E-mail</span>

      <div className="ws-auth-input-wrap">

       <Input
        name="email"
        type="email"
        required
        autoComplete="username"
        placeholder="seu@email.com"
       />

      </div>
     </label>


     <label>
      <span>Senha</span>

      <div className="ws-auth-password">

       <Input
        name="password"
        type={
         showPassword
          ?'text'
          :'password'
        }
        required
        minLength={
         register
          ?12
          :1
        }
        autoComplete={
         register
          ?'new-password'
          :'current-password'
        }
        placeholder="Digite sua senha"
       />

       <button
        type="button"
        className="ws-password-toggle"
        onClick={()=>
         setShowPassword(
          !showPassword
         )
        }
       >
        {showPassword
         ?'Ocultar'
         :'Mostrar'
        }
       </button>

      </div>
     </label>


     {register&&
      <label>
       <span>
        Código de indicação
        <small> opcional</small>
       </span>

       <Input
        name="referral"
        placeholder="Código de indicação"
       />
      </label>
     }


     {!register&&
      <div className="ws-auth-session">

       <span className="ws-auth-check">
        ✓
       </span>

       <span>
        Sessão segura e protegida
       </span>

      </div>
     }


     <Button
      type="submit"
      className="ws-auth-submit"
      disabled={busy}
     >
      {busy
       ?<Loader2
         className="animate-spin"
         size={18}
        />
       :register
       ?'Criar conta'
       :'Entrar no painel'
      }
     </Button>


     <div className="ws-auth-switch">

      <span>
       {register
        ?'Já possui uma conta?'
        :'Ainda não possui acesso?'
       }
      </span>

      <button
       type="button"
       onClick={()=>
        setRegister(
         !register
        )
       }
      >
       {register
        ?'Entrar'
        :'Criar conta'
       }
      </button>

     </div>

    </form>


    <div className="ws-auth-security">

     <ShieldCheck size={17}/>

     <span>
      Seus dados são protegidos
      por conexão segura HTTPS.
     </span>

    </div>


    <div className="ws-auth-footer">
     © 2026 ATUALIZE · super.atualize.click
    </div>

   </div>

  </section>

 </div>
}

function Status({value}:{value:string}){const map:Record<string,string>={queued:'Na fila',running:'Em andamento',completed:'Concluída',failed:'Falhou',review:'Revisão / simulação',pending_activation:'Aguardando ativação',cancelled:'Encerrado',pending:'Pendente',paid:'Pago'};return <span className={'badge '+(value==='completed'||value==='paid'?'good':value==='failed'?'bad':'')}>{map[value]||value}</span>}
function parsePreview(text:string){const rows:Row[]=[];let info:Row|null=null;for(const line of text.split(/\r?\n/)){if(line.startsWith('#EXTINF:')){let quote=false,split=-1;for(let i=0;i<line.length;i++){if(line[i]==='"')quote=!quote;if(line[i]===','&&!quote){split=i;break}}const attr=(k:string)=>line.match(new RegExp(k+'="([^"]*)"'))?.[1]||'';info={name:line.slice(split+1),category:attr('group-title')||'Sem categoria'};}else if(info&&/^https?:\/\//i.test(line)){const path=new URL(line.trim()).pathname;const type=/\bS\d+\s*E\d+\b|\b\d+x\d+\b/i.test(info.name)?'Série':/\/movie\/|\.(mp4|mkv|avi|mov|m4v)$/i.test(path)?'Filme':/\/live\/|\.(ts|m3u8)$/i.test(path)?'Canal':'Revisar';rows.push({...info,type});info=null;}}return rows;}
export default function Home(){
 const [publicHome,setPublicHome]=useState(false);
 const [chosenPlan,setChosenPlan]=useState('');
 useEffect(()=>{const q=new URLSearchParams(window.location.search);setPublicHome(window.location.pathname==='/');if(q.get('cadastro')==='1')setRegister(true);if(q.has('plano')){setTab('billing');setChosenPlan(q.get('plano')||'')}},[]);
 const [tab,setTab]=useState(()=>{
  if(typeof window==="undefined") return 'overview';
  return sessionStorage.getItem('atualize.client.tab') || 'overview';
}),[api,setApi]=useState(''),[token,setToken]=useState(''),[user,setUser]=useState<Row|null>(null),[servers,setServers]=useState<Row[]>([]),[sources,setSources]=useState<Row[]>([]),[jobs,setJobs]=useState<Row[]>([]),[plans,setPlans]=useState<Row[]>([]),[invoices,setInvoices]=useState<Row[]>([]),[clients,setClients]=useState<Row[]>([]),[referrals,setReferrals]=useState<Row|null>(null),[settings,setSettings]=useState<Row>({}),[busy,setBusy]=useState(false),[loginOpen,setLoginOpen]=useState(false),[register,setRegister]=useState(false),[newToken,setNewToken]=useState(''),[connectingServer,setConnectingServer]=useState(''),[editClient,setEditClient]=useState<Row|null>(null),[editPlan,setEditPlan]=useState<Row|null>(null);
 const [checkingSession,setCheckingSession]=useState(true);
 const [allowedMenus,setAllowedMenus]=useState<string[]>([]);
 const [blackMode,setBlackMode]=useState(false);
 const [announcements,setAnnouncements]=useState<Row[]>([]);
 const [announcementUnread,setAnnouncementUnread]=useState(0);
 const [announcementOpen,setAnnouncementOpen]=useState(false);
 const [sessionError,setSessionError]=useState('');
 const [adminPath,setAdminPath]=useState(false);
 const [movieMode,setMovieMode]=useState('fast');
 const [sourceName,setSourceName]=useState(''),[url,setUrl]=useState(''),[server,setServer]=useState(''),[destination,setDestination]=useState(''),[type,setType]=useState('auto'),[category,setCategory]=useState('auto'),[bouquets,setBouquets]=useState<number[]>([]),[direct,setDirect]=useState(false),[onDemand,setOnDemand]=useState(true),[tmdb,setTmdb]=useState(true),[createCats,setCreateCats]=useState(true),[interval,setSyncInterval]=useState('0'),[preview,setPreview]=useState<Row[]>([]),[filename,setFilename]=useState(''),[query,setQuery]=useState('');
 const [movieUrls,setMovieUrls]=useState<string[]>(['']),[allowDuplicates,setAllowDuplicates]=useState(false),[categoryMode,setCategoryMode]=useState('list'),[allowAdult,setAllowAdult]=useState(false),[adultBouquets,setAdultBouquets]=useState<number[]>([]);
 useEffect(()=>{setApi(window.location.origin+'/api')},[]);

 useEffect(()=>{
  const saved=localStorage.getItem('atualize.theme');
  const black=saved==='black';
  setBlackMode(black);

  if(black)
   document.documentElement.setAttribute('data-theme','black');
  else
   document.documentElement.removeAttribute('data-theme');
 },[]);

 const toggleBlackMode=()=>{
  setBlackMode(current=>{
   const next=!current;

   if(next){
    document.documentElement.setAttribute('data-theme','black');
    localStorage.setItem('atualize.theme','black');
   }else{
    document.documentElement.removeAttribute('data-theme');
    localStorage.setItem('atualize.theme','light');
   }

   return next;
  });
 };
 useEffect(()=>{
  if(typeof window!=="undefined"){
   sessionStorage.setItem(
    'atualize.client.tab',
    tab
   );
  }
 },[tab]);
 useEffect(()=>{setAdminPath(window.location.pathname==='/admin'||window.location.pathname.startsWith('/admin/'))},[]);

 useEffect(()=>{
  if(
   user?.role==='admin'
   && window.location.pathname==='/painel'
  ){
   window.location.replace('/admin');
  }
 },[user?.role]);
 const call=useCallback(async(path:string,method='GET',body?:unknown,override?:string)=>{
  if(!api)throw Error('Configure o endereço da API e entre na sua conta.');
  const base=api.replace(/\/$/,'');const parsed=new URL(base);
  if(parsed.protocol!=='https:'&&!(parsed.protocol==='http:'&&['localhost','127.0.0.1'].includes(parsed.hostname)))throw Error('Use HTTPS para conectar ao serviço.');
  const res=await fetch(base+path,{method,credentials:'include',headers:{'Content-Type':'application/json',...((override||token)&&(override||token)!=='cookie'?{Authorization:'Bearer '+(override||token)}:{})},body:body===undefined?undefined:JSON.stringify(body)});
  const data:any=await res.json().catch(()=>({detail:'O serviço retornou uma resposta inválida. Tente novamente.'}));if(!res.ok){if(res.status===401&&!path.startsWith('/auth/')){setUser(null);setToken('')}throw Object.assign(Error(typeof data.detail==='string'?data.detail:'Verifique os campos e tente novamente.'),{status:res.status});}return data;
 },[api,token]);
 const loadAnnouncements=useCallback(async(t?:string,silent=false)=>{
  if(!(t||token))return;

  try{
   const data=await call('/me/announcements','GET',undefined,t);
   const items=Array.isArray(data?.items)?data.items:[];
   const unread=Number(data?.unread||0);

   setAnnouncements(items);
   setAnnouncementUnread(unread);

   if(typeof window!=='undefined' && items.length){
    const newest=String(items[0]?.id||'');
    const previous=localStorage.getItem('atualize.lastAnnouncementSound');

    if(newest && unread>0){
     const newestItem=items[0];
     const popupKey='atualize.announcementPopup.'+newest;
     const popupJaMostrado=!!localStorage.getItem(popupKey);

     if(!silent && previous && previous!==newest){

     try{
      const AudioCtx=(window as any).AudioContext||(window as any).webkitAudioContext;
      if(AudioCtx){
       const ctx=new AudioCtx();
       const oscillator=ctx.createOscillator();
       const gain=ctx.createGain();
       oscillator.connect(gain);
       gain.connect(ctx.destination);
       oscillator.frequency.value=880;
       gain.gain.value=0.06;
       oscillator.start();
       oscillator.stop(ctx.currentTime+0.12);
      }
     }catch{}

     }

     if(!popupJaMostrado){
      toast.success(String(newestItem?.title||'Nova atualização disponível'),{
       description:String(newestItem?.body||'Há uma nova atualização disponível no sistema.'),
       duration:10000
      });
      localStorage.setItem(popupKey,'1');
     }
    }

    if(newest)
     localStorage.setItem('atualize.lastAnnouncementSound',newest);
   }
  }catch{}
 },[call,token]);

 const markAnnouncementRead=async(id:string)=>{
  try{
   await call('/me/announcements/'+id+'/read','POST');
   setAnnouncements(current=>
    current.map(item=>
     item.id===id ? {...item,read:1} : item
    )
   );
   setAnnouncementUnread(current=>Math.max(0,current-1));
  }catch(e:any){
   toast.error(e?.message||'Não foi possível marcar o aviso como lido.');
  }
 };

 const markAllAnnouncementsRead=async()=>{
  try{
   await call('/me/announcements/read-all','POST');
   setAnnouncements(current=>current.map(item=>({...item,read:1})));
   setAnnouncementUnread(0);
  }catch(e:any){
   toast.error(e?.message||'Não foi possível marcar os avisos como lidos.');
  }
 };

 const load=useCallback(async(t?:string)=>{
  if(!(t||token))return;
  const me=await call('/me','GET',undefined,t);setUser(me);setSessionError('');
  const menuData=await call('/me/menus','GET',undefined,t);
  setAllowedMenus(Array.isArray(menuData?.menus)?menuData.menus:[]);
  const requests=[['/servers',setServers],['/sources',setSources],['/jobs',setJobs],['/plans',setPlans],['/invoices',setInvoices],['/referrals',setReferrals]] as const;
  const results=await Promise.allSettled(requests.map(async([path,save])=>{const data=await call(path,'GET',undefined,t);(save as any)(data)}));
  if(results.some(r=>r.status==='rejected'))toast.warning('Alguns dados não puderam ser carregados. Sua sessão continua ativa.');
 },[call,token]);
 useEffect(()=>{if(!api)return;let live=true;setCheckingSession(true);load('cookie').then(()=>{if(live)setToken('cookie')}).catch((e:any)=>{if(live&&e.status!==401)setSessionError(e.message)}).finally(()=>{if(live)setCheckingSession(false)});return()=>{live=false}},[api]);
 useEffect(()=>{if(!token)return;const id=setInterval(()=>{load().catch(()=>{})},30000);return()=>clearInterval(id)},[token,load]);

 useEffect(()=>{
  if(!token)return;

  loadAnnouncements(undefined,true).catch(()=>{});

  const id=setInterval(()=>{
   loadAnnouncements(undefined,false).catch(()=>{});
  },30000);

  return()=>clearInterval(id);
 },[token,loadAnnouncements]);
  useEffect(()=>{if(!token)return;const ativo=jobs.some(j=>['queued','running'].includes(j.status));if(!ativo)return;const id=setInterval(()=>{load().catch(()=>{})},2500);return()=>clearInterval(id)},[token,load,jobs]);
  useEffect(()=>{
   if(!token||!api)return;

   let ativo=true;
   let executando=false;
   let inicializado=false;
   const anteriores=new Map<string,boolean>();

   const verificar=async()=>{
    if(executando||!ativo||document.visibilityState==='hidden')return;
    executando=true;

    try{
     const resultado=await call('/servers');
     if(!ativo||!Array.isArray(resultado))return;

     const agora=Date.now()/1000;
     const atuais=new Map<string,boolean>();

     for(const servidor of resultado){
      const id=String(servidor.id);
      const conectado=Number(servidor.heartbeat||0)>agora-120;
      atuais.set(id,conectado);

      if(inicializado&&conectado&&anteriores.get(id)===false){
       toast.success('Servidor conectado com sucesso!',{
        description:String(servidor.name||'Servidor XUI'),
        duration:6000
       });

       try{
        const AudioCtx=(window as any).AudioContext||(window as any).webkitAudioContext;
        if(AudioCtx){
         const ctx=new AudioCtx();
         if(ctx.state==='running'){
          const oscillator=ctx.createOscillator();
          const gain=ctx.createGain();
          oscillator.connect(gain);
          gain.connect(ctx.destination);
          oscillator.frequency.value=880;
          gain.gain.value=0.035;
          oscillator.start();
          oscillator.stop(ctx.currentTime+0.12);
          oscillator.onended=()=>{ctx.close().catch(()=>{});};
         }else{
          ctx.close().catch(()=>{});
         }
        }
       }catch{}
      }
     }

     anteriores.clear();
     atuais.forEach((valor,chave)=>anteriores.set(chave,valor));
     inicializado=true;
     setServers(resultado);
    }catch{}
    finally{executando=false;}
   };

   verificar();
   const id=setInterval(verificar,5000);

   return()=>{
    ativo=false;
    clearInterval(id);
   };
  },[token,api,call]);

  useEffect(()=>{
   if(!newToken||!connectingServer||!token)return;

   const id=setInterval(async()=>{
    try{
     const ss=await call('/servers');
     if(!Array.isArray(ss))return;
     const atual=ss.find((x:Row)=>x.id===connectingServer);

     if(atual&&Number(atual.heartbeat)>Date.now()/1000-120){
      setNewToken('');
      setConnectingServer('');
     }
    }catch{}
   },2000);

   return()=>clearInterval(id);
  },[newToken,connectingServer,token,call]);

 async function action(fn:()=>Promise<void>){setBusy(true);try{await fn()}catch(e){toast.error((e as Error).message)}finally{setBusy(false)}}
 const inv=servers.find(s=>s.id===server)?.inventory||{};
 const connected=servers.filter(s=>s.heartbeat>Date.now()/1000-120).length;
 const apiBase=api.replace(/\/$/,'');
 const installCommand=newToken&&apiBase?`curl -fsSL '${apiBase}/scripts/connect/${newToken}.sh' | sudo sh`:'';
 const navigate=(id:string)=>{
  const normalized=id==='studio'?'sports':id;
  const alwaysAllowed=['overview','billing'];

  if(
   user?.role!=='admin'
   && !alwaysAllowed.includes(normalized)
   && !allowedMenus.includes(normalized)
  ){
   toast.error('Este recurso não está disponível no seu plano.');
   setTab('overview');
   return;
  }

  setTab(normalized);

  if(['movies','series','live'].includes(normalized))
   setType(normalized==='movies'?'movie':normalized==='series'?'series':'live');
 };

 const loginSubmit=(e:FormEvent<HTMLFormElement>)=>{
  e.preventDefault();

  const f=new FormData(
   e.currentTarget
  );

  action(async()=>{

   if(register){

    await call(
     '/auth/register',
     'POST',
     {
      name:f.get('name'),
      email:f.get('email'),
      password:f.get('password'),
      referral:
       f.get('referral')||''
     }
    );

    toast.success(
     'Conta criada com sucesso.'
    );

   }

   await call(
    '/auth/login',
    'POST',
    {
     email:f.get('email'),
     password:f.get('password')
    }
   );

   setToken('cookie');

   await load('cookie');

   setLoginOpen(false);

  });

 };


 if(checkingSession){

  return <div className="ws-auth-loading">

   <div className="ws-auth-loading-logo">
    <div className="brand-mark">
     A<span>T</span>
    </div>
   </div>

   <Loader2
    className="animate-spin"
    size={30}
   />

   <span>
    Carregando ATUALIZE...
   </span>

  </div>;

 }


 if(!user&&publicHome)return <SalesPage/>;
 if(!user&&sessionError){return <div className="ws-auth-loading"><h2>Não foi possível consultar sua sessão</h2><p>{sessionError}</p><Button onClick={()=>window.location.reload()}>Tentar novamente</Button><Toaster/></div>}
 if(!user){

  return <>
   {adminPath&&
    <div className="at-admin-login-flag">
     ATUALIZE ADMIN · ACESSO RESTRITO
    </div>
   }

   <WebstreamLogin
    register={register}
    setRegister={setRegister}
    busy={busy}
    onSubmit={loginSubmit}
   />

   <Toaster
    richColors
    position="top-right"
   />
  </>;

 }



 // ATUALIZE ADMINISTRACAO SEPARADA

 const logoutAtualize=()=>action(async()=>{

  await call(
   '/auth/logout',
   'POST'
  );

  setToken('');
  setUser(null);
  setServers([]);
  setSources([]);
  setJobs([]);
  setClients([]);
  setInvoices([]);
  setReferrals(null);

 });


 if(adminPath&&user?.role!=='admin'){

  return <div className="at-admin-denied">

   <div className="at-admin-denied-card">

    <div className="brand-mark">
     A<span>T</span>
    </div>

    <span>
     ATUALIZE ADMIN
    </span>

    <h1>
     Acesso administrativo
    </h1>

    <p>
     Esta conta não possui permissão
     para acessar a administração.
    </p>

    <Button
     onClick={()=>{
      window.location.href='/';
     }}
    >
     Voltar ao painel
    </Button>

    <Button
     variant="outline"
     onClick={logoutAtualize}
    >
     Sair
    </Button>

   </div>

   <Toaster
    richColors
    position="top-right"
   />

  </div>;

 }


 if(adminPath&&user?.role==='admin'){

  return <div className="at-admin-shell">

   <header className="at-admin-header">

    <div className="at-admin-brand">

     <div className="brand-mark">
      A<span>T</span>
     </div>

     <div>
      <strong>
       ATUALIZE
      </strong>

      <small>
       ADMINISTRAÇÃO
      </small>
     </div>

    </div>


    <div className="at-admin-header-actions">

     <span>
      {user.email}
     </span>

     <Button
      variant="outline"
      onClick={()=>{
       window.location.href='/';
      }}
     >
      Painel principal
     </Button>

     <Button
      variant="outline"
      onClick={logoutAtualize}
     >
      <LogOut size={16}/>
      Sair
     </Button>

    </div>

   </header>


   <main className="at-admin-content">

    <AdminConsole
     call={call}
     user={user}
    />

   </main>


   <Toaster
    richColors
    position="top-right"
   />

  </div>;

 }


 const nav=[{label:'PAINEL',items:[['overview','Meu painel',LayoutDashboard]]},{label:'FERRAMENTAS XUI',items:[['servers','Servidores XUI',Server],['import','Importar M3U',Upload],['sources','Fontes e AutoSync',RefreshCw],['movies','Filmes',Film],['series','Séries',Layers],['live','Canais ao vivo',Radio],['history','Histórico',History],['playlists','Listas M3U',FileText],['mapping','Mapeamento de canais',Link2],['destinations','Destinos automáticos',Play],['tools','Manutenção do XUI',Settings]]},{label:'ESTÚDIO & ESPORTES',items:[['sports','Gerar Conteúdos',Radio],['jogos','Jogos do Dia',Play]]},{label:'MINHA CONTA',items:[['billing','Minha assinatura',Wallet],['referrals','Indicações',Gift],['clientsettings','Configurações',Settings]]}];
 const visibleNav=nav
  .map(group=>({
   ...group,
   items:group.items.filter(([id]:any)=>
    user?.role==='admin'
    || ['overview','billing'].includes(id)
    || allowedMenus.includes(id)
   )
  }))
  .filter(group=>group.items.length>0);

 if(
  user?.role!=='admin'
  && user
  && !['overview','billing'].includes(tab)
  && !allowedMenus.includes(tab)
 ){
  setTimeout(()=>setTab('overview'),0);
 }

 const importView=['import','movies','series','live'].includes(tab);
 return <SidebarProvider><Sidebar collapsible="offcanvas" className="border-0 ws-main-sidebar"><SidebarHeader><div className="brand"><div className="brand-mark">A<span>T</span></div><div>ATUALIZE<small>GESTÃO & AUTOMAÇÃO</small></div></div></SidebarHeader><SidebarContent>{visibleNav.map(group=><SidebarGroup key={group.label}><SidebarGroupLabel>{group.label}</SidebarGroupLabel><SidebarMenu>{group.items.map(([id,label,Icon]:any)=><SidebarMenuItem key={id}><SidebarMenuButton isActive={tab===id} onClick={()=>navigate(id)}><Icon/><span>{label}</span>{id==='import'&&<span className="nav-new">M3U</span>}</SidebarMenuButton></SidebarMenuItem>)}</SidebarMenu></SidebarGroup>)}</SidebarContent><SidebarFooter><div className="sunset-sidebar-foot"><small>TEMA ESCOLHIDO</small><b>Sunset Pop</b><span>Claro e escuro no mesmo painel.</span></div></SidebarFooter></Sidebar>
 <SidebarInset><header className="topbar"><div className="flex items-center gap-3"><SidebarTrigger/><span className="breadcrumb">Meu painel <ChevronRight size={14}/> <b>{names[tab]}</b></span></div><div className="flex items-center gap-3"><span className="environment">{user?'Conta conectada':'Configuração inicial'}</span>{user&&<div className="at-notification-wrap"><button type="button" className="at-notification-bell" onClick={()=>setAnnouncementOpen(v=>!v)} aria-label="Notificações"><Bell size={19}/>{announcementUnread>0&&<span className="at-notification-count">{announcementUnread>99?'99+':announcementUnread}</span>}</button>{announcementOpen&&<div className="at-notification-panel"><div className="at-notification-head"><div><strong>Notificações</strong><span>{announcementUnread?announcementUnread+' não lida'+(announcementUnread===1?'':'s'):'Tudo em dia'}</span></div>{announcementUnread>0&&<button type="button" onClick={markAllAnnouncementsRead}>Marcar todas como lidas</button>}</div><div className="at-notification-list">{announcements.length===0?<div className="at-notification-empty"><Bell size={24}/><strong>Nenhuma notificação</strong><span>As novidades do sistema aparecerão aqui.</span></div>:announcements.map(item=><button type="button" key={item.id} className={'at-notification-item '+(!item.read?'is-unread':'')} onClick={()=>{if(!item.read)markAnnouncementRead(String(item.id));}}><span className="at-notification-dot"/><span className="at-notification-content"><strong>{item.title}</strong><span>{item.body}</span><small>{item.created?new Date(Number(item.created)*1000).toLocaleString('pt-BR'):'—'}</small></span></button>)}</div></div>}</div>}<Button type="button" variant="outline" onClick={toggleBlackMode}>{blackMode?'☀ Claro':'🌙 Black'}</Button><Button variant="outline" onClick={()=>user?action(()=>load()):setLoginOpen(true)}>{user?<><RefreshCw size={15}/>Atualizar</>:<>Conectar conta <ArrowUpRight size={15}/></>}</Button>{user?.role==='admin'&&<a className="text-link" href="/admin">Administração</a>}{user&&<Button variant="ghost" onClick={logoutAtualize}><LogOut size={16}/>Sair</Button>}<div className="sunset-avatar" aria-hidden="true">AT</div></div></header>
 <main className="workspace-content">{tab!=='overview'&&<div className="page-heading"><div><div className="eyebrow">{importView?'SINCRONIZAÇÃO':tab==='servers'?'FERRAMENTAS XUI':tab==='sports'?'ESTÚDIO & ESPORTES':tab==='clientsettings'?'CONFIGURAÇÕES':'ATUALIZE'}</div><h1>{names[tab]}</h1><p>{importView?'Configure uma vez. Mantenha seu catálogo atualizado.':tab==='servers'?'Cadastre servidores, acompanhe o status e gere comandos de instalação.':tab==='billing'?'Seu plano e suas cobranças de acesso ao sistema.':tab==='history'?'Acompanhe sincronizações, importações e ações executadas.':tab==='destinations'?'Programe regras e execuções automáticas por lista e servidor.':tab==='tools'?'As operações são executadas pelo agente local, com verificação da prévia.':tab==='sports'?'Crie peças, banners e vídeos com sua marca.':'Gerencie sua operação.'}</p></div></div>}
 {!user&&<div className="setup-notice"><ShieldCheck size={21}/><div><strong>Entre para começar a operar</strong><span>O painel está disponível para revisão. Para salvar e sincronizar, instale o serviço e conecte sua conta.</span></div><Button variant="outline" onClick={()=>setLoginOpen(true)}>Entrar <ChevronRight size={16}/></Button></div>}
 {tab==='overview'&&<><section className="sn-welcome sunset-hero"><div className="sunset-hero-copy"><span className="eyebrow">BEM-VINDO AO SEU PAINEL</span><h2>Olá, {user?.name?.split(' ')[0]||'bem-vindo'}! 👋</h2><p>Organize sua operação e transforme os jogos de hoje em conteúdo para sua marca.</p><Button onClick={()=>navigate('studio')}>Abrir estúdio <ArrowUpRight size={16}/></Button></div><div className="sunset-hero-stats"><div><small>Servidores ativos</small><strong>{connected.toString().padStart(2,'0')}</strong><span>{connected} online</span></div><div><small>Fontes M3U</small><strong>{sources.length.toString().padStart(2,'0')}</strong><span>{sources.filter(s=>s.interval_hours>0).length} com AutoSync</span></div><div><small>Importações na fila</small><strong>{jobs.filter(j=>['queued','running'].includes(j.status)).length.toString().padStart(2,'0')}</strong><span>{jobs.filter(j=>j.status==='running').length} processando</span></div><div><small>Precisam atenção</small><strong>{jobs.filter(j=>['failed','review','pending_activation'].includes(j.status)).length.toString().padStart(2,'0')}</strong><span>ver histórico</span></div></div></section><div className="ws-quick-grid">{[['studio','Criar banners e vídeos','Modelos, escudos e sua identidade'],['sources','Fontes e AutoSync','Catálogo atualizado automaticamente'],['movies','Sincronizar filmes','Envio em lotes para seu XUI'],['tools','Ferramentas XUI','Organização e manutenção']].map(([id,title,detail])=><button key={id} onClick={()=>navigate(id)}><ArrowUpRight size={22}/><strong>{title}</strong><span>{detail}</span></button>)}</div><div className="stats">{[{label:'Servidores conectados',n:connected,icon:Server,sub:`${servers.length} cadastrados`},{label:'Fontes M3U',n:sources.length,icon:Link2,sub:`${sources.filter(s=>s.interval_hours>0).length} com AutoSync`},{label:'Importações na fila',n:jobs.filter(j=>['queued','running'].includes(j.status)).length,icon:RefreshCw,sub:'Processadas pelo agente local'},{label:'Precisam de atenção',n:jobs.filter(j=>['failed','review','pending_activation'].includes(j.status)).length,icon:AlertCircle,sub:'Confira o histórico'}].map(s=><div className="stat" key={s.label}><div>{s.label}<s.icon size={19}/></div><strong>{s.n.toString().padStart(2,'0')}</strong><small>{s.sub}</small></div>)}</div><div className="overview-grid"><section className="panel"><div className="panel-heading"><div><h2>Comece sua primeira sincronização</h2><p>Da lista M3U ao catálogo do seu XUI.</p></div><span className="tag">3 etapas</span></div><div className="steps">{[{n:'01',title:'Conecte seu servidor',text:'Cadastre o servidor e configure o agente local.',id:'servers',done:connected>0},{n:'02',title:'Adicione a lista M3U',text:'Escolha o destino, as categorias e os bouquets.',id:'import',done:sources.length>0},{n:'03',title:'Ative o AutoSync',text:'Defina o intervalo das próximas atualizações.',id:'sources',done:sources.some(s=>s.interval_hours>0)}].map(s=><button className="step" onClick={()=>navigate(s.id)} key={s.n}><span className={'step-number '+(s.done?'done':'')}>{s.done?<Check size={19}/>:s.n}</span><div><strong>{s.title}</strong><p>{s.text}</p></div><ChevronRight size={19}/></button>)}</div></section><section className="dark-panel"><div className="dark-icon"><RefreshCw size={28}/></div><span className="eyebrow">AUTOMAÇÃO COM CONTROLE</span><h2>Um catálogo sempre<br/>em movimento.</h2><p>As preferências ficam salvas por fonte. O agente aplica as atualizações no servidor escolhido.</p><div className="dark-feature"><ShieldCheck size={17}/>Credenciais do XUI ficam no servidor</div><div className="dark-feature"><Layers size={17}/>Categorias e bouquets vinculados</div><Button onClick={()=>navigate('import')}>Configurar importação <ArrowUpRight size={16}/></Button></section></div><section className="panel mt-6"><div className="panel-heading"><h2>Atividade recente</h2><Button variant="ghost" onClick={()=>navigate('history')}>Ver histórico <ArrowUpRight size={15}/></Button></div>{jobs.length?<JobTable jobs={jobs.slice(0,5)} call={call} load={load}/>:<Empty icon={History} title="Nenhuma sincronização por aqui" text="Os resultados aparecerão assim que o agente processar sua primeira fonte."/>}</section></>}
 {tab==='studio'&&user&&<CreativeStudio call={call} api={api} user={user}/>}
 {tab==='admin'&&user?.role==='admin'&&<AdminConsole call={call} user={user}/>}
 {(tab==='media'||tab==='sports')&&<MediaStudio call={call} api={api} user={user}/>}
 {tab==='jogos'&&user&&<JogosDiaPreview call={call}/>} 
 {['playlists','mapping','destinations','tools'].includes(tab)&&<Operations section={tab} call={call} servers={servers} jobs={jobs} user={user} onRefresh={load}/>}
 {tab==='movies'&&<div className="ops-mode-tabs"><Button variant={movieMode==='fast'?'default':'outline'} onClick={()=>setMovieMode('fast')}>Envio rápido em lotes</Button><Button variant={movieMode==='advanced'?'default':'outline'} onClick={()=>setMovieMode('advanced')}>Importação com TMDB</Button></div>}
 {tab==='movies'&&movieMode==='fast'&&<FastMovies call={call} servers={servers} onSent={async()=>{await load();navigate('history')}}/>}
 {tab==='movies'&&movieMode==='advanced'&&<section className="panel">
<div className="panel-heading">
 <div>
  <h2>Importação de filmes</h2>
  <p>Leia e analise várias listas antes de enviar ao XUI.</p>
 </div>
 <span className="tag">DIRECT AUTOMÁTICO</span>
</div>

<div className="form-body">

 <Field label="Servidor conectado">
  <Picker
   value={server}
   onChange={s=>{
    setServer(s);
    setDestination('');
    setBouquets([]);
    setAdultBouquets([]);
   }}
   options={servers.map(s=>({
    value:s.id,
    label:s.name
   }))}
   placeholder="Selecione seu XUI"
  />
 </Field>

 <Field label="Destino dentro do XUI">
  <Picker
   value={destination}
   onChange={setDestination}
   options={(inv.servers||[]).map((s:Row)=>({
    value:String(s.id),
    label:s.server_name||'Servidor '+s.id
   }))}
   placeholder="Selecione o servidor interno"
  />
 </Field>

 <div className="divider"/>

 <h3>Listas M3U</h3>

 {movieUrls.map((u,i)=>
  <div
   className="flex gap-2"
   key={i}
  >
   <Input
    type="url"
    value={u}
    placeholder={'URL da lista '+(i+1)}
    onChange={e=>{
     const a=[...movieUrls];
     a[i]=e.target.value;
     setMovieUrls(a);
    }}
   />

   {movieUrls.length>1&&
    <Button
     type="button"
     variant="outline"
     onClick={()=>
      setMovieUrls(
       movieUrls.filter((_,x)=>x!==i)
      )
     }
    >
     Remover
    </Button>
   }
  </div>
 )}

 <Button
  type="button"
  variant="outline"
  onClick={()=>
   setMovieUrls([
    ...movieUrls,
    ''
   ])
  }
 >
  <Plus size={15}/>
  Adicionar outra lista
 </Button>

 <div className="divider"/>

 <h3>Filmes duplicados</h3>

 <label className="toggle-row">
  <div>
   <strong>Aceitar filmes duplicados</strong>
   <small>
    Ligado: envia mesmo que o filme já exista.
    Desligado: TMDB ID e nome são conferidos antes do envio.
   </small>
  </div>
  <Switch
   checked={allowDuplicates}
   onCheckedChange={setAllowDuplicates}
  />
 </label>

 <div className="divider"/>

 <h3>Organização das categorias</h3>

 <Field label="Como organizar">
  <Picker
   value={categoryMode}
   onChange={setCategoryMode}
   options={[
    {
     value:'list',
     label:'Usar categorias da própria lista'
    },
    {
     value:'platform',
     label:'Separar por plataforma de streaming'
    }
   ]}
  />
 </Field>

 <p className="muted">
  Em modo plataforma, o agente consulta o TMDB configurado
  no próprio XUI e identifica Netflix, Prime Video,
  Globoplay, Disney+, Max, Paramount+, Apple TV+ e outras.
 </p>

 <label className="toggle-row">
  <div>
   <strong>Criar categorias automaticamente</strong>
   <small>
    Se a categoria ainda não existir no XUI,
    ela será criada durante o envio.
   </small>
  </div>
  <Switch
   checked={createCats}
   onCheckedChange={setCreateCats}
  />
 </label>

 <div className="divider"/>

 <h3>Bouquets normais</h3>

 <Field label="Enviar filmes normais para">
  <div className="bouquets">
   {inv.bouquets?.length
    ?inv.bouquets.map((b:Row)=>
     <label key={b.id}>
      <Checkbox
       checked={bouquets.includes(b.id)}
       onCheckedChange={v=>
        setBouquets(
         v
          ?[...bouquets,b.id]
          :bouquets.filter(x=>x!==b.id)
        )
       }
      />
      {b.bouquet_name}
     </label>
    )
    :<small>
      Nenhum bouquet carregado.
     </small>
   }
  </div>
 </Field>

 <div className="divider"/>

 <h3>Conteúdo adulto</h3>

 <label className="toggle-row">
  <div>
   <strong>Permitir conteúdo adulto</strong>
   <small>
    Quando desligado, itens identificados como adultos são ignorados.
   </small>
  </div>
  <Switch
   checked={allowAdult}
   onCheckedChange={v=>{
    setAllowAdult(v);
    if(!v)setAdultBouquets([]);
   }}
  />
 </label>

 {allowAdult&&
  <Field label="Bouquets exclusivos para conteúdo adulto">
   <div className="bouquets">
    {inv.bouquets?.length
     ?inv.bouquets.map((b:Row)=>
      <label key={b.id}>
       <Checkbox
        checked={adultBouquets.includes(b.id)}
        onCheckedChange={v=>
         setAdultBouquets(
          v
           ?[...adultBouquets,b.id]
           :adultBouquets.filter(x=>x!==b.id)
         )
        }
       />
       {b.bouquet_name}
      </label>
     )
     :<small>
       Nenhum bouquet carregado.
      </small>
    }
   </div>
  </Field>
 }

 {allowAdult&&
  <p className="muted">
   Categorias adultas serão criadas separadamente
   e marcadas no XUI com is_adult=1.
  </p>
 }

 <div className="divider"/>

 <h3>Modo do filme</h3>

 <div className="hint">
  <ShieldCheck size={20}/>
  <div>
   <strong>Direct Source obrigatório</strong>
   <p>
    Filmes são sempre enviados com direct_source=1
    e on_demand=0.
   </p>
  </div>
 </div>

 <div className="form-actions">
  <span>
   Primeiro faremos somente análise. Nenhum filme será gravado.
  </span>

  <Button
   type="button"
   disabled={
    busy||
    !server||
    !destination||
    !movieUrls.some(x=>x.trim())
   }
   onClick={()=>
    action(async()=>{
     const urls=movieUrls
      .map(x=>x.trim())
      .filter(Boolean);

     if(
      allowAdult&&
      adultBouquets.length===0
     ){
      throw Error(
       'Selecione pelo menos um bouquet para conteúdo adulto.'
      );
     }

     for(let i=0;i<urls.length;i++){
      const r=await call(
       '/sources',
       'POST',
       {
        name:
         'Filmes '+(i+1)+' - '+
         new Date().toLocaleString('pt-BR'),
        url:urls[i],
        server_id:server,
        options:{
         content_type:'movie',
         direct_source:true,
         on_demand:false,
         server_id:Number(destination),
         bouquet_ids:bouquets,
         adult_bouquet_ids:adultBouquets,
         category_id:null,
         create_categories:createCats,
         use_tmdb:true,
         allow_duplicates:allowDuplicates,
         category_mode:categoryMode,
         allow_adult:allowAdult,
         interval_hours:0
        }
       }
      );

      await call(
       '/sources/'+r.id+'/run',
       'POST'
      );
     }

     toast.success(
      urls.length+
      ' lista(s) enviada(s) para análise.'
     );

     await load();
     navigate('history');
    })
   }
  >
   {busy
    ?<Loader2 className="animate-spin" size={16}/>
    :<Search size={16}/>
   }
   Analisar listas
  </Button>
 </div>

</div>
</section>}

{importView&&tab!=='movies'&&<div className="import-grid"><section className="panel"><div className="panel-heading"><h2>Configuração da fonte</h2><span className="tag">M3U / M3U8</span></div><form className="form-body" onSubmit={e=>{e.preventDefault();action(async()=>{if(!user){setLoginOpen(true);return}const r=await call('/sources','POST',{name:sourceName,url,server_id:server,options:{content_type:type,direct_source:direct,on_demand:onDemand,server_id:Number(destination),bouquet_ids:bouquets,category_id:category==='auto'?null:Number(category),create_categories:createCats,use_tmdb:tmdb,interval_hours:Number(interval)}});await call('/sources/'+r.id+'/run','POST');toast.success('Fonte salva e importação enfileirada.');await load();navigate('history')})}}><Field label="Nome da fonte"><Input required value={sourceName} onChange={e=>setSourceName(e.target.value)} placeholder="Ex.: Catálogo principal"/></Field><Field label="URL da lista M3U"><Input required type="url" value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://fornecedor.com/lista.m3u"/><small>A URL é armazenada criptografada no serviço.</small></Field><div className="form-row"><Field label="Servidor conectado"><Picker value={server} onChange={s=>{setServer(s);setDestination('');setCategory('auto');setBouquets([])}} options={servers.map(s=>({value:s.id,label:s.name}))} placeholder="Selecione seu XUI"/></Field><Field label="Destino dentro do XUI"><Picker value={destination} onChange={setDestination} options={(inv.servers||[]).map((s:Row)=>({value:String(s.id),label:s.server_name||'Servidor '+s.id}))} placeholder="Selecione o destino"/></Field></div><div className="form-row"><Field label="Tipo de conteúdo"><Picker value={type} onChange={setType} options={[{value:'auto',label:'Detectar pela lista'},{value:'live',label:'Canais ao vivo'},{value:'movie',label:'Filmes'},{value:'series',label:'Séries'}]}/></Field><Field label="Categoria"><Picker value={category} onChange={setCategory} options={[{value:'auto',label:'Usar grupos da lista'},...(inv.categories||[]).filter((c:Row)=>type==='auto'||c.category_type===type).map((c:Row)=>({value:String(c.id),label:c.category_name}))]}/></Field></div><Field label="Bouquets de destino"><div className="bouquets">{inv.bouquets?.length?inv.bouquets.map((b:Row)=><label key={b.id}><Checkbox checked={bouquets.includes(b.id)} onCheckedChange={v=>setBouquets(v?[...bouquets,b.id]:bouquets.filter(x=>x!==b.id))}/>{b.bouquet_name}</label>):<small>Conecte um agente para carregar os bouquets reais.</small>}</div></Field><div className="divider"/><h3>Preferências de envio</h3>{[{label:'Modo direto',text:'Usa a origem diretamente, conforme o campo direct_source.',v:direct,change:(v:boolean)=>{setDirect(v);if(v)setOnDemand(false)}},{label:'On-demand para canais',text:'Ativa sob demanda no vínculo entre canal e servidor.',v:onDemand,change:(v:boolean)=>{setOnDemand(v);if(v)setDirect(false)}},{label:'Criar categorias automaticamente',text:'Usa os grupos da M3U quando não existe categoria correspondente.',v:createCats,change:setCreateCats},{label:'Buscar metadados no TMDB',text:'Utiliza a configuração do próprio XUI para filmes e séries.',v:tmdb,change:setTmdb}].map(s=><label className="toggle-row" key={s.label}><div><strong>{s.label}</strong><small>{s.text}</small></div><Switch checked={s.v} onCheckedChange={s.change}/></label>)}<Field label="Atualização automática"><Picker value={interval} onChange={setSyncInterval} options={[{value:'0',label:'Somente quando eu solicitar'},{value:'1',label:'A cada hora'},{value:'6',label:'A cada 6 horas'},{value:'12',label:'A cada 12 horas'},{value:'24',label:'Diariamente'}]}/></Field><div className="form-actions"><span>Configurações salvas por fonte.</span><Button type="submit" disabled={busy||!server||!destination}>{busy?<Loader2 className="animate-spin" size={16}/>:<Play size={16}/>}Salvar e sincronizar</Button></div></form></section><div><section className="panel"><div className="panel-heading"><h2>Inspecionar uma lista</h2></div><div className="form-body"><label className="dropzone"><Upload size={28}/><strong>Selecione um arquivo M3U</strong><span>Prévia local · até 20 MB</span><input className="sr-only" type="file" accept=".m3u,.m3u8,.txt" onChange={async e=>{const f=e.target.files?.[0];if(!f)return;if(f.size>20*1024*1024){toast.error('Use arquivo de até 20 MB.');return}try{setPreview(parsePreview(await f.text()));setFilename(f.name)}catch{toast.error('Não foi possível ler a lista.')}}}/></label><p className="muted">A inspeção não envia o arquivo ao servidor. A sincronização usa a URL configurada ao lado.</p>{filename&&<><strong className="file-name">{filename}</strong><div className="preview-count">{preview.length}<span>itens identificados</span></div><div className="mini-counts">{['Canal','Filme','Série','Revisar'].map(t=><div key={t}><b>{preview.filter(p=>p.type===t).length}</b><span>{t}</span></div>)}</div></>}</div></section><div className="hint"><ShieldCheck size={20}/><div><strong>Sem adivinhações no catálogo</strong><p>Itens ambíguos e correspondências TMDB incertas são sinalizados para revisão.</p></div></div></div></div>}
 {importView&&preview.length>0&&<section className="panel mt-6"><div className="panel-heading"><h2>Prévia do arquivo</h2><Input className="max-w-64" placeholder="Buscar na prévia" value={query} onChange={e=>setQuery(e.target.value)}/></div><Table><TableHeader><TableRow><TableHead>Nome</TableHead><TableHead>Grupo</TableHead><TableHead>Tipo estimado</TableHead></TableRow></TableHeader><TableBody>{preview.filter(p=>p.name.toLowerCase().includes(query.toLowerCase())).slice(0,100).map((p,i)=><TableRow key={i}><TableCell>{p.name}</TableCell><TableCell>{p.category}</TableCell><TableCell><Status value={p.type}/></TableCell></TableRow>)}</TableBody></Table><p className="muted px-6 py-3">Exibindo até 100 itens. O agente faz a validação definitiva.</p></section>}
 {tab==='sources'&&<section className="panel"><div className="panel-heading"><h2>Fontes cadastradas</h2><Button onClick={()=>navigate('import')}><Plus size={16}/>Adicionar fonte</Button></div>{sources.length?<Table><TableHeader><TableRow>{['Fonte','Tipo','AutoSync','Último envio',''].map(x=><TableHead key={x}>{x}</TableHead>)}</TableRow></TableHeader><TableBody>{sources.map(s=><TableRow key={s.id}><TableCell><b>{s.name}</b></TableCell><TableCell>{s.options.content_type}</TableCell><TableCell>{s.interval_hours?'A cada '+s.interval_hours+'h':'Manual'}</TableCell><TableCell>{date(s.last_run)}</TableCell><TableCell><Button variant="outline" disabled={busy} onClick={()=>action(async()=>{await call('/sources/'+s.id+'/run','POST');await load();toast.success('Importação enfileirada.')})}><RefreshCw size={15}/>Sincronizar</Button></TableCell></TableRow>)}</TableBody></Table>:<Empty icon={Link2} title="Adicione sua primeira fonte" text="Cada lista mantém suas próprias configurações de envio."/>}</section>}
 {tab==='history'&&<section className="panel"><div className="panel-heading"><h2>Últimas 100 execuções</h2></div>{jobs.length?<JobTable jobs={jobs} call={call} load={load}/>:<Empty icon={History} title="Ainda não há execuções" text="Cadastre uma fonte e solicite a primeira sincronização."/>}</section>}
 {tab==='servers'&&<><section className="panel"><div className="panel-heading"><h2>Adicionar servidor XUI</h2><span className="tag">1 comando</span></div><form className="form-body" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);action(async()=>{const r=await call('/servers','POST',{name:f.get('name')});setConnectingServer(r.id);setNewToken(r.token);await load();toast.success('Servidor cadastrado. Agora copie o comando de conexão.')})}}><Field label="Nome do servidor"><Input name="name" required minLength={2} placeholder="Ex.: XUI principal"/></Field><p className="muted">Cadastre o servidor e o sistema vai gerar um único comando. Execute esse comando como root no servidor onde o XUI One já está instalado. O agente acessará o MySQL localmente e falará com esta API por HTTPS.</p><Button disabled={busy||!user}><Plus size={16}/>Gerar comando</Button></form></section><div className="server-grid">{servers.map(s=><section className="panel server-card" key={s.id}><Server size={26}/><h2>{s.name}</h2><Status value={s.heartbeat>Date.now()/1000-120?'Conectado':'Aguardando execução'}/><p>Último contato: {date(s.heartbeat)}</p><p>TMDB: {s.inventory.tmdb_configured?'Configurado no XUI':'Não identificado'}</p><p>Ativação: {s.inventory.activation_configured?'Comando local configurado':'Pendente de validação'}</p><Button type="button" variant="outline" className="mt-3 w-full text-red-600 border-red-200 hover:bg-red-50 hover:text-red-700" disabled={busy} onClick={()=>{const online=s.heartbeat>Date.now()/1000-120;const msg=online?`Excluir "${s.name}"? O servidor será removido do painel e o agente deixará de ser autorizado. Fontes e histórico ligados a ele também serão removidos do ATUALIZE. Isso NÃO apaga o conteúdo já existente no XUI.`:`Excluir "${s.name}"? Este cadastro será removido do painel.`;if(!window.confirm(msg))return;action(async()=>{await call('/servers/'+s.id,'DELETE');if(server===s.id){setServer('');setDestination('')}await load();toast.success('Servidor removido com sucesso.')})}}><Trash2 size={15}/>Excluir servidor</Button></section>)}</div></>}
 {tab==='billing'&&<>{chosenPlan&&<div className="sn-plan-notice" role="status">Confira o plano escolhido abaixo antes de gerar sua cobrança. Nenhum pagamento é automático.</div>}<div className="plan-grid">{plans.map(p=><section className={"panel plan-card "+(chosenPlan===String(p.id)?"sn-chosen-plan":"")} key={p.id}><span className="eyebrow">ACESSO AO SISTEMA</span><h2>{p.name}</h2><div className="price">{money(p.price_cents)}<small> / {p.days} dias</small></div><p>{p.server_limit} servidor(es) conectado(s)</p><Button disabled={busy||!user} onClick={()=>action(async()=>{await call('/invoices','POST',{plan_id:p.id});await load();toast.success('Consulte a cobrança abaixo.')})}>Gerar cobrança <ArrowUpRight size={16}/></Button></section>)}</div><section className="panel mt-6"><div className="panel-heading"><h2>Minhas cobranças</h2><span>Vigência: {user?.expires?date(user.expires):'Sem assinatura ativa'}</span></div>{invoices.length?<Table><TableHeader><TableRow><TableHead>Valor</TableHead><TableHead>Vencimento</TableHead><TableHead>Status</TableHead><TableHead>Pagamento</TableHead></TableRow></TableHeader><TableBody>{invoices.map(i=><TableRow key={i.id}><TableCell>{money(i.amount_cents)}</TableCell><TableCell>{date(i.due)}</TableCell><TableCell><Status value={i.status}/></TableCell><TableCell>{i.payment_url?<a className="text-link" href={i.payment_url} target="_blank" rel="noreferrer">Abrir cobrança ↗</a>:i.status==='pending'?<Button disabled={busy} onClick={()=>action(async()=>{await call('/invoices/'+i.id+'/checkout','POST');await load();toast.success('Cobrança pronta. Clique em Abrir cobrança.')})}>Preparar pagamento</Button>:'—'}</TableCell></TableRow>)}</TableBody></Table>:<Empty icon={Wallet} title="Nenhuma cobrança" text={plans.length?'Escolha um plano para gerar uma cobrança.':'O administrador ainda não publicou os planos.'}/>}</section></>}
 {tab==='referrals'&&<section className="panel"><div className="panel-heading"><h2>Seu programa de indicações</h2><Gift size={22}/></div><div className="form-body"><p>Compartilhe seu código. A recompensa é creditada após o primeiro pagamento confirmado do indicado, conforme a regra definida pelo administrador.</p><div className="referral-code">{referrals?.code||'Entre na sua conta'}<Button variant="outline" disabled={!referrals} onClick={()=>navigator.clipboard.writeText(referrals?.code||'').then(()=>toast.success('Código copiado.')).catch(()=>toast.error('Não foi possível copiar.'))}><Copy size={16}/>Copiar código</Button></div><div className="stats two"><div className="stat"><div>Pessoas indicadas</div><strong>{referrals?.count||0}</strong></div><div className="stat"><div>Dias recebidos</div><strong>{referrals?.credits?.reduce((n:number,c:Row)=>n+c.days,0)||0}</strong></div></div></div></section>}
 {tab==='clients'&&<section className="panel"><div className="panel-heading"><h2>Clientes e acesso</h2><span className="tag">ADM</span></div>{clients.length?<Table><TableHeader><TableRow>{['Cliente','E-mail','Vigência','Acesso'].map(x=><TableHead key={x}>{x}</TableHead>)}</TableRow></TableHeader><TableBody>{clients.map(c=><TableRow key={c.id}><TableCell>{c.name}</TableCell><TableCell>{c.email}</TableCell><TableCell>{date(c.expires)}</TableCell><TableCell><Status value={c.active?'Ativo':'Suspenso / sem plano'}/>{c.role!=='admin'&&<Button variant="ghost" className="ml-2" onClick={()=>setEditClient(c)}>Gerenciar</Button>}</TableCell></TableRow>)}</TableBody></Table>:<Empty icon={Users} title="Seus clientes aparecerão aqui" text="Entre como administrador para consultar as contas e assinaturas."/>}</section>}
 {tab==='plans'&&<section className="panel"><div className="panel-heading"><h2>Tabela de valores</h2><span className="tag">ADM</span></div><form className="form-body" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);action(async()=>{await call('/admin/plans','POST',{name:f.get('name'),price_cents:Math.round(Number(f.get('price'))*100),days:Number(f.get('days')),server_limit:Number(f.get('limit'))});await load();toast.success('Plano criado.')})}}><div className="form-row"><Field label="Nome do plano"><Input name="name" required placeholder="Ex.: Profissional"/></Field><Field label="Preço (R$)"><Input name="price" type="number" min="1" step="0.01" required placeholder="Defina seu valor"/></Field></div><div className="form-row"><Field label="Duração em dias"><Input name="days" type="number" min="1" max="366" defaultValue="30" required/></Field><Field label="Limite de servidores"><Input name="limit" type="number" min="1" defaultValue="1" required/></Field></div><Button disabled={busy||user?.role!=='admin'}><Plus size={16}/>Criar plano</Button></form>{plans.length>0&&<Table><TableHeader><TableRow><TableHead>Plano</TableHead><TableHead>Preço</TableHead><TableHead>Duração</TableHead><TableHead>Servidores</TableHead></TableRow></TableHeader><TableBody>{plans.map(p=><TableRow key={p.id}><TableCell>{p.name}</TableCell><TableCell>{money(p.price_cents)}</TableCell><TableCell>{p.days} dias</TableCell><TableCell>{p.server_limit} <Button variant="ghost" onClick={()=>setEditPlan(p)}>Editar</Button></TableCell></TableRow>)}</TableBody></Table>}</section>}
 {tab==='clientsettings'&&<ClientSettings call={call}/>} {tab==='settings'&&<div className="overview-grid"><section className="panel"><div className="panel-heading"><h2>Regra de indicação</h2></div><form className="form-body" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);action(async()=>{await call('/admin/referral','POST',{days:Number(f.get('days'))});await load();toast.success('Regra atualizada.')})}}><Field label="Dias de bônus por primeiro pagamento"><Input name="days" type="number" min="0" max="366" key={settings.referral_days} defaultValue={settings.referral_days||0}/></Field><p className="muted">Use zero para desativar. Pagamentos repetidos não geram bônus duplicado.</p><Button disabled={busy||user?.role!=='admin'}>Salvar regra</Button></form></section><section className="panel"><div className="panel-heading"><h2>Integrações do serviço</h2></div><div className="form-body"><div className="integration"><Wallet/><div><strong>Pagamento</strong><p>{settings.payments_configured?'Contrato de webhook configurado; validar adaptador do provedor.':'Aguardando escolha e configuração do provedor.'}</p></div></div><div className="integration"><FileText/><div><strong>Avisos por e-mail</strong><p>{settings.email_configured?'SMTP configurado no serviço.':'Configure o SMTP para enviar avisos de cobrança.'}</p></div></div><div className="hint"><AlertCircle size={20}/><p>As chaves secretas são configuradas no servidor da API. O painel não armazena credenciais de pagamento.</p></div></div></section></div>}
 <footer className="page-footer"><span>ATUALIZE · versão visual Sunset Pop</span><span>Integração XUI em validação</span></footer></main></SidebarInset>
 <Dialog open={loginOpen} onOpenChange={setLoginOpen}><DialogContent><DialogHeader><DialogTitle>{register?'Criar conta':'Conectar sua conta'}</DialogTitle><DialogDescription>Use o endereço HTTPS do serviço instalado na sua VPS.</DialogDescription></DialogHeader><form className="login-form" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);action(async()=>{if(register){await call('/auth/register','POST',{name:f.get('name'),email:f.get('email'),password:f.get('password'),referral:f.get('referral')||''});toast.success('Conta criada. Escolha um plano para ativar o acesso.')}const r=await call('/auth/login','POST',{email:f.get('email'),password:f.get('password')});setToken('cookie');await load('cookie');setLoginOpen(false)})}}>{register&&<Field label="Seu nome"><Input name="name" required minLength={2}/></Field>}<Field label="E-mail"><Input name="email" type="email" required autoComplete="username"/></Field><Field label="Senha"><Input name="password" type="password" required minLength={register?12:1} autoComplete={register?'new-password':'current-password'}/></Field>{register&&<Field label="Código de indicação (opcional)"><Input name="referral"/></Field>}<Button disabled={busy} type="submit">{busy?<Loader2 className="animate-spin"/>:register?'Criar conta e entrar':'Entrar'}</Button><Button type="button" variant="ghost" onClick={()=>setRegister(!register)}>{register?'Já tenho uma conta':'Criar uma conta de cliente'}</Button></form></DialogContent></Dialog>
 <Dialog open={!!editClient} onOpenChange={()=>setEditClient(null)}><DialogContent><DialogHeader><DialogTitle>Gerenciar acesso</DialogTitle><DialogDescription>{editClient?.email}</DialogDescription></DialogHeader>{editClient&&<form className="login-form" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);action(async()=>{await call('/admin/clients/'+editClient.id,'POST',{plan_id:f.get('plan'),expires:Math.floor(new Date(String(f.get('expires'))+'Z').getTime()/1000),blocked:f.get('blocked')==='on'});setEditClient(null);await load();toast.success('Acesso atualizado.')})}}><Field label="Plano"><Select name="plan" defaultValue={editClient.plan_id||undefined} required><SelectTrigger className="w-full"><SelectValue placeholder="Selecione"/></SelectTrigger><SelectContent>{plans.map(p=><SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent></Select></Field><Field label="Vigência até (horário UTC)"><Input name="expires" type="datetime-local" required defaultValue={new Date((editClient.expires||Date.now()/1000)*1000).toISOString().slice(0,16)}/></Field><label className="flex gap-3 items-center"><Checkbox name="blocked" defaultChecked={!!editClient.blocked}/>Bloqueio administrativo</label><p className="muted">O pagamento não remove um bloqueio administrativo. O vencimento normal é reativado por pagamento confirmado.</p><Button disabled={busy}>Salvar acesso</Button></form>}</DialogContent></Dialog>
 <Dialog open={!!editPlan} onOpenChange={()=>setEditPlan(null)}><DialogContent><DialogHeader><DialogTitle>Editar plano</DialogTitle><DialogDescription>Novas cobranças usarão os novos valores. Cobranças já emitidas mantêm o valor original.</DialogDescription></DialogHeader>{editPlan&&<form className="login-form" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);action(async()=>{await call('/admin/plans/'+editPlan.id,'POST',{name:f.get('name'),price_cents:Math.round(Number(f.get('price'))*100),days:Number(f.get('days')),server_limit:Number(f.get('limit'))});setEditPlan(null);await load();toast.success('Plano atualizado.')})}}><Field label="Nome"><Input required name="name" defaultValue={editPlan.name}/></Field><Field label="Preço (R$)"><Input required name="price" type="number" min="1" step="0.01" defaultValue={editPlan.price_cents/100}/></Field><Field label="Duração em dias"><Input required name="days" type="number" min="1" max="366" defaultValue={editPlan.days}/></Field><Field label="Servidores"><Input required name="limit" type="number" min="1" max="1000" defaultValue={editPlan.server_limit}/></Field><Button disabled={busy}>Salvar plano</Button></form>}</DialogContent></Dialog>
 <Dialog open={!!newToken} onOpenChange={()=>setNewToken('')}><DialogContent><DialogHeader><DialogTitle>Conectar servidor XUI</DialogTitle><DialogDescription>Copie o comando abaixo e execute como root no servidor onde o XUI One já está instalado. O token desse comando é de uso único e será substituído automaticamente no primeiro registro.</DialogDescription></DialogHeader><code className="token">{installCommand}</code><Button disabled={!installCommand} onClick={()=>navigator.clipboard.writeText(installCommand).then(()=>toast.success('Comando copiado.')).catch(()=>toast.error('Copie o comando manualmente.'))}><Copy size={16}/>Copiar comando</Button></DialogContent></Dialog><Toaster richColors position="top-right"/></SidebarProvider>
}
function JobTable({jobs,call,load}:{jobs:Row[],call?:any,load?:any}){

 const tipo=(j:Row)=>{
  if(j.kind==='games')return 'Jogos do dia';
  if(j.kind==='maintenance')return 'Manutenção do XUI';
  const t=j.result?.content_type;

  return t==='movie'
   ?'Filmes'
   :t==='series'
   ?'Séries'
   :t==='live'
   ?'Canais ao vivo'
   :'Importação M3U';
 };

 const resumo=(j:Row)=>{
  const r=j.result||{};

  return [
   'ATUALIZE - RESUMO',
   '',
   'Tipo: '+tipo(j),
   'Total: '+(r.total||r.checked||0),
   'Processados: '+(r.checked||0),
   'Enviados: '+(r.created||0),
   'Atualizados: '+(r.updated||0),
   'Duplicados ignorados: '+(r.skipped||0),
   'Duplicados encontrados: '+(r.duplicates_found||0),
   'Adultos encontrados: '+(r.adult_found||0),
   'Adultos ignorados: '+(r.adult_skipped||0),
   'Pendências: '+(r.review||0),
   '',
   'Status: '+(
    j.status==='completed'
     ?'Concluído'
     :j.status==='pending_activation'
     ?'Conteúdo enviado'
     :j.status==='cancelled'
     ?'Encerrado'
     :j.status==='failed'
     ?'Falhou'
     :j.status
   )
  ].join('\n');
 };

 const share=(rede:string,j:Row)=>{
  const texto=resumo(j);

  if(rede==='whatsapp'){
   window.open(
    'https://wa.me/?text='+encodeURIComponent(texto),
    '_blank',
    'noopener,noreferrer'
   );
  }else{
   window.open(
    'https://t.me/share/url?url='+
    encodeURIComponent(window.location.origin)+
    '&text='+
    encodeURIComponent(texto),
    '_blank',
    'noopener,noreferrer'
   );
  }
 };

 return <div className="ws-history-list">

  {jobs.map((j:Row)=>{

   const r=j.result||{};
   const ativo=['queued','running'].includes(j.status);

   const total=Number(
    r.total||r.checked||0
   );

   const feitos=Number(
    r.checked||0
   );

   const pct=total>0
    ?Math.min(
      ativo?99:100,
      Math.round(feitos*100/total)
     )
    :0;

   const acao=r.mode==='dry_run'
    ?'Analisando agora'
    :'Enviando agora';

   return <article
    className={'ws-job-card '+(ativo?'is-running':'')}
    key={j.id}
   >

    <div className="ws-job-top">

     <div className="ws-job-title">
      <div className="ws-job-icon">
       {tipo(j)==='Filmes'
        ?<Film size={20}/>
        :tipo(j)==='Séries'
        ?<Layers size={20}/>
        :<Radio size={20}/>
       }
      </div>

      <div>
       <h3>{tipo(j)}</h3>
       <small>
        Execução {j.id.slice(0,8)} · {date(j.created)}
       </small>
      </div>
     </div>

     <Status value={j.status}/>

    </div>

    {ativo&&
     <div className="ws-progress-area">

      <div className="ws-progress-info">
       <strong>
        {r.stage||
         (r.mode==='dry_run'
          ?'Analisando conteúdo'
          :'Enviando conteúdo'
         )
        }
       </strong>

       <span>
        {feitos.toLocaleString('pt-BR')}
        {' / '}
        {total
         ?total.toLocaleString('pt-BR')
         :'—'
        }
        {' · '}
        {pct}%
       </span>
      </div>

      <div className="ws-progress-track">
       <div
        className="ws-progress-bar"
        style={{width:pct+'%'}}
       />
      </div>

     </div>
    }

    <div className="ops-job-mode"><span className="ops-pill">{r.mode==='dry_run'?'SIMULAÇÃO — NÃO GRAVA NO XUI':r.mode==='scan_categories'?'LEITURA DE CATEGORIAS':r.mode==='apply'?'GRAVAÇÃO NO XUI':'AGUARDANDO AGENTE'}</span>{r.speed!==undefined&&<strong>{r.speed} itens/s · {r.eta_seconds?`estimativa ${Math.ceil(r.eta_seconds/60)} min`:'calculando estimativa'}</strong>}</div>
    <div className="ws-stat-grid">

     <div className="ws-stat">
      <span>Total</span>
      <strong>
       {total.toLocaleString('pt-BR')}
      </strong>
     </div>

     <div className="ws-stat">
      <span>Processados</span>
      <strong>
       {feitos.toLocaleString('pt-BR')}
      </strong>
     </div>

     <div className="ws-stat success">
      <span>Enviados</span>
      <strong>
       {(r.created||0).toLocaleString('pt-BR')}
      </strong>
     </div>

     <div className="ws-stat">
      <span>Atualizados</span>
      <strong>
       {(r.updated||0).toLocaleString('pt-BR')}
      </strong>
     </div>

     <div className="ws-stat warning">
      <span>Duplicados</span>
      <strong>
       {(r.skipped||r.duplicates_found||0)
        .toLocaleString('pt-BR')}
      </strong>
     </div>

     <div className="ws-stat">
      <span>Pendências</span>
      <strong>
       {(r.review||0).toLocaleString('pt-BR')}
      </strong>
     </div>

    </div>

    {ativo&&r.current_item&&
     <div className="ws-current">

      <div className="ws-current-spinner">
       <Loader2
        size={21}
        className="animate-spin"
       />
      </div>

      <div>
       <small>{acao}</small>
       <strong>{r.current_item}</strong>

       {r.current_category&&
        <span>{r.current_category}</span>
       }
      </div>

     </div>
    }

    {r.recent_items?.length>0&&
     <details className="ws-details">

      <summary>
       Últimos conteúdos processados
      </summary>

      <div className="ws-recent-list">

       {r.recent_items
        .slice()
        .reverse()
        .map((x:Row,i:number)=>
         <div
          className="ws-recent-item"
          key={i}
         >
          <div>
           <strong>{x.name}</strong>
           {x.category&&
            <small>{x.category}</small>
           }
          </div>

          <span>{x.status}</span>
         </div>
        )}

      </div>

     </details>
    }

    {r.issues?.length>0&&
     <details className="ws-details ws-issues">

      <summary>
       Ver {r.review||r.issues.length} pendências
      </summary>

      <div className="ws-recent-list">

       {r.issues.slice(0,50).map(
        (x:Row,i:number)=>
         <div
          className="ws-recent-item"
          key={i}
         >
          <div>
           <strong>{x.name}</strong>
           <small>{x.reason}</small>
          </div>
         </div>
       )}

      </div>

     </details>
    }

    {r.message&&
     <p className="ws-message">
      {r.message}
     </p>
    }

    <div className="ws-job-actions">

     {ativo
      ?<Button
        type="button"
        variant="outline"
        className="ws-stop"
        onClick={async()=>{

         if(!window.confirm(
          'Encerrar este envio? Tudo que já foi enviado permanecerá no XUI.'
         )){
          return;
         }

         try{

          await call(
           '/jobs/'+j.id+'/cancel',
           'POST'
          );

          await load();

          toast.success(
           'Envio encerrado.'
          );

         }catch(e){

          toast.error(
           (e as Error).message
          );
         }
        }}
       >
        <AlertCircle size={16}/>
        Encerrar envio
       </Button>
      :<>
        <Button
         type="button"
         variant="outline"
         onClick={()=>share('whatsapp',j)}
        >
         WhatsApp
        </Button>

        <Button
         type="button"
         variant="outline"
         onClick={()=>share('telegram',j)}
        >
         Telegram
        </Button>

        <Button
         type="button"
         variant="outline"
         onClick={async()=>{
          await navigator.clipboard.writeText(
           resumo(j)
          );

          toast.success(
           'Resumo copiado.'
          );
         }}
        >
         <Copy size={15}/>
         Copiar resumo
        </Button>
       </>
     }

    </div>

   </article>
  })}

 </div>
}

