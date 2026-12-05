"use client";

import {
 useEffect,
 useRef,
 useState
} from 'react';

import {
 Button
} from '@/components/ui/button';

import {
 Input
} from '@/components/ui/input';

import {
 toast
} from 'sonner';

import {
 Clapperboard,
 Image as ImageIcon,
 Download,
 RefreshCw,
 KeyRound,
 Check,
 CalendarDays,
 ChevronLeft,
 ChevronRight,
 Music,
 Send,
 Upload,
 Trophy
} from 'lucide-react';


type Row=Record<string,any>;


const leagues:Record<number,string>={
 71:'Brasileirão Série A',
 72:'Brasileirão Série B',
 73:'Copa do Brasil',
 13:'Libertadores',
 11:'Sul-Americana',
 2:'Champions League',
 3:'Europa League',
 39:'Premier League',
 140:'La Liga',
 135:'Serie A Itália',
 78:'Bundesliga',
 61:'Ligue 1',
 94:'Liga Portugal',
 48:'Copa da Liga Inglesa',
 253:'MLS',
 307:'Liga Saudita'
};


const defaults={
 api_key:'',
 leagues:Object.keys(leagues).map(Number),
 timezone:'America/Sao_Paulo',

 brand:'ATUALIZE',
 title:'Jogos do dia',
 footer:'Confira a programação no aplicativo',
 accent:'#24CFA6',
 background:'#091526',

 logo:'',
 remove_logo:false,

 format:'story',

 layout:'rivalidade',
 selected_content:'football',
 selected_capa_id:null,
 selected_model_id:null,

 output_mode:'both',

 audio_mode:'none',
 audio_library_id:'',

 send_telegram_after:false,

 video:true,
 team_logos:true,
 seconds_per_page:4,

 auto_sync:true,
 auto_render:false,
 schedule:'06:00',

 football_preset:'arena',
 football_overlay:true,
 football_lighting:'stadium',
 football_match_style:'versus',
 football_show_date:true,
 football_show_time:true
};


function Field({
 title,
 children
}:{
 title:string,
 children:React.ReactNode
}){
 return <label className="ops-field">
  <span>{title}</span>
  {children}
 </label>
}


export default function MediaStudio({
 call,
 api,
 user
}:{
 call:(p:string,m?:string,b?:unknown)=>Promise<any>,
 api:string,
 user:Row|null
}){

 const [config,setConfig]=useState<Row>(defaults);
 const [saved,setSaved]=useState<Row>({});

 const [step,setStep]=useState(1);
 const [pane,setPane]=useState('wizard');

 const [day,setDay]=useState(
  ()=>new Intl.DateTimeFormat(
   'sv-SE',
   {timeZone:'America/Sao_Paulo'}
  ).format(new Date())
 );

 const [games,setGames]=useState<Row[]>([]);
 const [selected,setSelected]=useState<number[]>([]);

 const [library,setLibrary]=useState<Row>({});
 const [libraryVersion,setLibraryVersion]=useState(0);
 const [audio,setAudio]=useState<Row>({
  has_audio:false,
  nome:''
 });

 const [audioLibrary,setAudioLibrary]=useState<Row[]>([]);
 const [telegram,setTelegram]=useState<Row>({
  configured:false,
  chat_id:''
 });

 const [jobs,setJobs]=useState<Row[]>([]);
 const [lastJobsRefresh,setLastJobsRefresh]=useState<Date|null>(null);
 const [busy,setBusy]=useState(false);
 const [profiles,setProfiles]=useState<Row[]>([]);
 const [profileName,setProfileName]=useState('');
 const [editingProfileId,setEditingProfileId]=useState('');
 const [quickProfile,setQuickProfile]=useState<Row|null>(null);
 const [quickDay,setQuickDay]=useState('');
 const [activeJobId,setActiveJobId]=useState('');

 const [preview,setPreview]=useState<{
  url:string,
  video:boolean
 }|null>(null);

 const [guide,setGuide]=useState(true);

 const objects=useRef<string[]>([]);


 const set=(k:string,v:any)=>
  setConfig(c=>({
   ...c,
   [k]:v
  }));


 async function run(
  fn:()=>Promise<void>
 ){
  setBusy(true);

  try{
   await fn();
  }catch(e){
   toast.error(
    (e as Error).message
   );
  }finally{
   setBusy(false);
  }
 }


 async function loadGames(){

  if(
   config.selected_content==='ufc'
  ){
   setGames([]);
   setSelected([]);
   return;
  }

  const g=await call(
   '/media/games/'+day
  );

  setGames(
   g.games||[]
  );

  setSelected(
   (g.games||[]).map(
    (x:Row)=>x.fixture_id
   )
  );
 }


 async function loadProfiles(){
  setProfiles(
   await call(
    '/media/profiles'
   )
  );
 }

 async function deleteJob(
  job:Row
 ){

  const ok=window.confirm(
   'Apagar esta geração e todos os arquivos dela?'
  );

  if(!ok)return;

  await call(
   '/media/jobs/'
   +job.id,
   'DELETE'
  );

  if(
   activeJobId===job.id
  ){
   setActiveJobId('');
  }

  if(
   preview
  ){
   setPreview(null);
  }

  await loadJobs();

  toast.success(
   'Conteúdo apagado.'
  );
 }


 async function loadJobs(){

  setJobs(
   await call(
    '/media/jobs'
   )
  );

  setLastJobsRefresh(
   new Date()
  );
 }


 async function loadLibrary(){

  const lib=
   await call(
    '/media/client-library'
   );

  setLibrary(
   lib.categorias||{}
  );

  setLibraryVersion(
   Date.now()
  );
 }


 async function loadExtras(){

  await loadLibrary();

  const extras=
   await Promise.allSettled([
    call('/media/audio'),
    call('/media/audio-library'),
    call('/media/telegram')
   ]);

  if(extras[0].status==='fulfilled'){
   setAudio(extras[0].value);
  }

  if(extras[1].status==='fulfilled'){
   setAudioLibrary(
    extras[1].value.audios||[]
   );
  }

  if(extras[2].status==='fulfilled'){
   setTelegram(extras[2].value);
  }
 }


 async function uploadAudio(
  file:File
 ){

  if(
   file.size >
   15*1024*1024
  ){
   throw Error(
    'O áudio deve ter até 15 MB.'
   );
  }

  const ext=file.name.toLowerCase();

  if(
   ![
    '.mp3',
    '.wav',
    '.m4a',
    '.aac',
    '.ogg'
   ].some(x=>ext.endsWith(x))
  ){
   throw Error(
    'Use MP3, WAV, M4A, AAC ou OGG.'
   );
  }

  const dados=
   await new Promise<string>(
    (resolve,reject)=>{

     const r=
      new FileReader();

     r.onload=()=>
      resolve(
       String(
        r.result
       ).split(',')[1]
      );

     r.onerror=()=>
      reject(
       Error(
        'Falha ao ler áudio.'
       )
      );

     r.readAsDataURL(file);
    }
   );

  await call(
   '/media/audio',
   'POST',
   {
    nome:file.name,
    dados
   }
  );

  setAudio(
   await call(
    '/media/audio'
   )
  );

  set(
   'audio_mode',
   'own'
  );

  toast.success(
   'Seu áudio foi salvo.'
  );
 }


 async function saveConfig(
  extra:Row={}
 ){

  const next={
   ...config,
   ...extra
  };

  const body=
   Object.fromEntries(
    Object.keys(defaults).map(
     k=>[
      k,
      next[k]
     ]
    )
   );

  delete body.api_key;

  await call(
   '/media/config',
   'POST',
   body
  );

  const fresh=
   await call(
    '/media/config'
   );

  setSaved(fresh);

  setConfig(c=>({
   ...c,
   ...extra,
   api_key:'',
   logo:''
  }));

  return fresh;
 }


 function generationOverrides(
  source:Row,
  extra:Row={}
 ){

  return {
   selected_content:
    source.selected_content,

   layout:
    source.layout,

   selected_capa_id:
    source.selected_capa_id,

   selected_model_id:
    source.selected_model_id,

   output_mode:
    source.output_mode,

   audio_mode:
    source.audio_mode,

   audio_library_id:
    source.audio_library_id,

   send_telegram_after:
    Boolean(
     source.send_telegram_after
    ),

   video:
    source.video,

   team_logos:
    source.team_logos,

   seconds_per_page:
    source.seconds_per_page,

   format:
    source.format,

   ...extra
  };
 }


 async function next(
  numero:number
 ){

  await saveConfig();

  setStep(numero);
  setGuide(true);

  window.scrollTo({
   top:0,
   behavior:'smooth'
  });
 }


 function quickDateValue(
  addDays:number
 ){
  const d=new Date();
  d.setDate(
   d.getDate()+addDays
  );

  return new Intl.DateTimeFormat(
   'sv-SE',
   {
    timeZone:'America/Sao_Paulo'
   }
  ).format(d);
 }


 async function editSavedProfile(
  profile:Row
 ){

  const activated=
   await call(
    '/media/profiles/'
    +profile.id
    +'/activate',
    'POST',
    {}
   );

  setConfig(c=>({
   ...c,
   ...activated,
   api_key:'',
   logo:''
  }));

  setProfileName(
   profile.name
  );

  setEditingProfileId(
   profile.id
  );

  setQuickProfile(
   null
  );

  setStep(
   1
  );

  setGuide(
   false
  );

  window.scrollTo({
   top:0,
   behavior:'smooth'
  });

  toast.success(
   'Configuração carregada para edição.'
  );
 }


 async function removeSavedProfile(
  profile:Row
 ){

  const ok=window.confirm(
   'Remover a configuração "'
   +profile.name
   +'"?\n\n'
   +'Os banners já gerados não serão apagados.'
  );

  if(!ok)return;

  await call(
   '/media/profiles/'
   +profile.id,
   'DELETE'
  );

  if(
   editingProfileId===profile.id
  ){
   setEditingProfileId('');
   setProfileName('');
  }

  await loadProfiles();

  toast.success(
   'Configuração removida.'
  );
 }


 async function quickGenerate(
  profile:Row,
  targetDay:string
 ){
  const activated=
   await call(
    '/media/profiles/'
    +profile.id
    +'/activate',
    'POST',
    {}
   );

  setConfig(c=>({
   ...c,
   ...activated,
   api_key:'',
   logo:''
  }));

  await call(
   '/media/sync',
   'POST',
   {
    day:targetDay
   }
  );

  const queued=
   await call(
    '/media/generate',
    'POST',
    {
     day:targetDay,
     fixture_ids:[],
     ...generationOverrides(
      activated
     )
    }
   );

  setActiveJobId(
   queued.id
  );

  await loadJobs();

  setQuickProfile(null);
  setPane('progress');

  toast.success(
   'Geração iniciada.'
  );
 }


 function dismissGuide(){

  if(!user)return;

  localStorage.setItem(
   `atualize-wizard-${user.id}-${step}`,
   '1'
  );

  setGuide(false);
 }


 useEffect(()=>{

  if(!user)return;

  run(async()=>{

   const c=
    await call(
     '/media/config'
    );

   setSaved(c);

   setConfig({
    ...defaults,
    ...c,
    api_key:'',
    logo:''
   });

   await loadJobs();
   await loadExtras();
   await loadProfiles();

  });

 },[user?.id]);


 useEffect(()=>{

  if(!user)return;

  const visto=
   localStorage.getItem(
    `atualize-wizard-${user.id}-${step}`
   );

  setGuide(
   visto!=='1'
  );

 },[step,user?.id]);


 useEffect(()=>{

  if(
   user
   &&
   config.selected_content==='football'
  ){
   run(loadGames);
  }

 },[
  day,
  config.selected_content
 ]);


 useEffect(()=>{

  if(!user)return;

  const timer=
   setInterval(
    ()=>{
     loadJobs().catch(()=>{});
     loadLibrary().catch(()=>{});
    },
    5000
   );

  return()=>
   clearInterval(timer);

 },[user?.id]);


 useEffect(
  ()=>()=>
   objects.current.forEach(
    URL.revokeObjectURL
   ),
  []
 );


 async function downloadAll(
  job:Row
 ){
  const files=(job.result.files||[])
   .filter(
    (name:string)=>
     name.endsWith('.png')
     ||
     name.endsWith('.mp4')
   );

  if(!files.length){
   throw Error(
    'Não existem arquivos para baixar.'
   );
  }

  for(const name of files){

   const r=await fetch(
    api.replace(/\/$/,'')
    +'/media/jobs/'
    +job.id
    +'/file/'
    +encodeURIComponent(name),
    {
     credentials:'include'
    }
   );

   if(!r.ok){
    throw Error(
     'Não foi possível baixar '+name+'.'
    );
   }

   const url=
    URL.createObjectURL(
     await r.blob()
    );

   objects.current.push(url);

   const a=
    document.createElement('a');

   a.href=url;
   a.download=name;

   document.body.appendChild(a);
   a.click();
   a.remove();

   await new Promise(
    resolve=>setTimeout(resolve,350)
   );
  }
 }


 async function asset(
  job:Row,
  name:string,
  show=false
 ){

  const r=await fetch(
   api.replace(/\/$/,'')
   +'/media/jobs/'
   +job.id
   +'/file/'
   +encodeURIComponent(name),
   {
    credentials:'include'
   }
  );

  if(!r.ok){
   throw Error(
    'Não foi possível abrir o arquivo.'
   );
  }

  const url=
   URL.createObjectURL(
    await r.blob()
   );

  objects.current.push(url);

  if(show){

   setPreview({
    url,
    video:name.endsWith('.mp4')
   });

  }else{

   const a=
    document.createElement('a');

   a.href=url;
   a.download=name;
   a.click();
  }
 }


 if(!user){

  return <section className="panel">
   <div className="form-body">
    Entre na conta para gerar seus conteúdos.
   </div>
  </section>;
 }


 const logoOk=
  Boolean(
   saved.has_logo
   ||
   config.logo
  );


 const coverCategory=
  config.selected_content==='ufc'
   ? 'capas_ufc'
   : 'capas_futebol';


 const modelCategory=
  config.selected_content==='ufc'
   ? (
      config.layout==='mix5'
       ? 'banners_ufc_mix5'
       : 'banners_ufc_rivalidade'
     )
   : (
      config.layout==='mix5'
       ? 'banners_futebol_mix5'
       : 'banners_futebol_rivalidade'
     );


 const covers=
  library[
   coverCategory
  ]||[];


 const models=
  library[
   modelCategory
  ]||[];


 const activeJob=
  jobs.find(
   (j:Row)=>j.id===activeJobId
  );

 const totalSaidas=
  config.layout==='mix5'
   ? Math.ceil(
      selected.length/5
     )
   : selected.length;


 const guideText:Record<number,string>={
  1:'Primeiro escolha o esporte e como os confrontos serão organizados.',
  2:'Agora envie sua logo e escolha o áudio que será usado nos vídeos.',
  3:'Escolha a capa que servirá de identidade para esta geração.',
  4:'Escolha o layout. Ele será usado para montar os confrontos.',
  5:'Tudo pronto. Escolha a data, os jogos e o que deseja gerar.'
 };


 return <div className="ops media-studio">

  <div className="ops-hero">

   <div className="ops-hero-icon">
    <Clapperboard/>
   </div>

   <div>
    <span className="eyebrow">
     GERAR CONTEÚDOS
    </span>

    <h2>
     Crie seus banners e vídeos em poucos passos.
    </h2>

    <p>
     Escolha o conteúdo, sua marca, capa, layout e os confrontos.
    </p>
   </div>

  </div>


  <div className="ops-mode-tabs">

   <Button
    variant={
     pane==='wizard'
      ? 'default'
      : 'outline'
    }
    onClick={()=>
     setPane('wizard')
    }
   >
    Criar conteúdo
   </Button>

   <Button
    variant={
     pane==='api'
      ? 'default'
      : 'outline'
    }
    onClick={()=>
     setPane('api')
    }
   >
    Ligas e automação
   </Button>

   <Button
    variant={
     pane==='files'
      ? 'default'
      : 'outline'
    }
    onClick={()=>
     setPane('files')
    }
   >
    Meus arquivos
   </Button>

  </div>


  {pane==='wizard'&&<>

   {profiles.length>0&&
    <section className="panel quick-generate-panel">

     <div className="panel-heading">

      <div>
       <span className="eyebrow">
        ⚡ GERAR NOVAMENTE
       </span>

       <h2>
        Suas configurações salvas
       </h2>

       <p>
        Você não precisa configurar tudo outra vez.
        Escolha uma configuração e gere o conteúdo do dia desejado.
       </p>
      </div>

     </div>

     <div className="form-body">

      <div className="quick-profile-grid">

       {profiles.map(
        profile=>

         <article
          className="quick-profile-card"
          key={profile.id}
         >

          <span className="quick-profile-icon">
           {
            profile.config?.selected_content==='ufc'
             ? '🥊'
             : '⚽'
           }
          </span>

          <strong>
           {profile.name}
          </strong>

          <small>
           {
            profile.config?.layout==='mix5'
             ? 'Mix 5'
             : 'Rivalidade'
           }
           {' · '}
           {
            profile.config?.output_mode==='video'
             ? 'Vídeo'
             : profile.config?.output_mode==='banner'
             ? 'Banner'
             : 'Banner + Vídeo'
           }
          </small>

          <div className="quick-profile-actions">

           <Button
            onClick={()=>{
             setQuickProfile(
              profile
             );

             setQuickDay(
              quickDateValue(0)
             );
            }}
           >
            🚀 Gerar
           </Button>

           <Button
            variant="outline"
            onClick={()=>
             run(
              ()=>editSavedProfile(
               profile
              )
             )
            }
           >
            ✏️ Editar
           </Button>

           <Button
            variant="destructive"
            onClick={()=>
             run(
              ()=>removeSavedProfile(
               profile
              )
             )
            }
           >
            🗑️ Remover
           </Button>

          </div>

         </article>
       )}

      </div>

     </div>

    </section>
   }


   {quickProfile&&
    <section className="panel quick-date-panel">

     <div className="panel-heading">
      <div>
       <h2>
        Quando deseja gerar?
       </h2>
       <p>
        Configuração:
        {' '}
        <strong>
         {quickProfile.name}
        </strong>
       </p>
      </div>
     </div>

     <div className="form-body space-y-4">

      <div className="quick-date-buttons">

       <Button
        variant={
         quickDay===quickDateValue(0)
          ? 'default'
          : 'outline'
        }
        onClick={()=>
         setQuickDay(
          quickDateValue(0)
         )
        }
       >
        🔥 Hoje
       </Button>

       <Button
        variant={
         quickDay===quickDateValue(1)
          ? 'default'
          : 'outline'
        }
        onClick={()=>
         setQuickDay(
          quickDateValue(1)
         )
        }
       >
        📅 Amanhã
       </Button>

      </div>

      <Field title="Ou escolha outra data">
       <Input
        type="date"
        value={quickDay}
        onChange={e=>
         setQuickDay(
          e.target.value
         )
        }
       />
      </Field>

      <div className="wizard-nav">

       <Button
        variant="outline"
        onClick={()=>
         setQuickProfile(null)
        }
       >
        Cancelar
       </Button>

       <Button
        disabled={
         busy
         ||
         !quickDay
        }
        onClick={()=>
         run(
          ()=>quickGenerate(
           quickProfile,
           quickDay
          )
         )
        }
       >
        🚀 Gerar agora
       </Button>

      </div>

     </div>

    </section>
   }

   <div className="wizard-steps">

    {[
     [1,'Conteúdo'],
     [2,'Marca e áudio'],
     [3,'Capa'],
     [4,'Layout'],
     [5,'Gerar']
    ].map(([id,label])=>

     <button
      type="button"
      key={id}
      className={
       step===id
        ? 'active'
        : step>Number(id)
        ? 'done'
        : ''
      }
      onClick={()=>{
       if(
        Number(id)<=step
       ){
        setStep(
         Number(id)
        );
       }
      }}
     >

      <span>
       {
        step>Number(id)
         ? '✓'
         : id
       }
      </span>

      <strong>
       {label}
      </strong>

     </button>
    )}

   </div>


   {guide&&
    <div className="wizard-guide">

     <Trophy size={21}/>

     <div>
      <strong>
       Passo {step} de 5
      </strong>

      <p>
       {guideText[step]}
      </p>
     </div>

     <Button
      size="sm"
      variant="ghost"
      onClick={dismissGuide}
     >
      Entendi
     </Button>

    </div>
   }


   {step===1&&
    <section className="panel wizard-panel">

     <div className="panel-heading">
      <h2>1. Escolha o conteúdo</h2>
     </div>

     <div className="form-body space-y-6">

      <div>

       <strong>Esporte</strong>

       <div className="wizard-choice-grid">

        <button
         type="button"
         className={
          config.selected_content==='football'
           ? 'wizard-choice selected'
           : 'wizard-choice'
         }
         onClick={()=>
          setConfig(c=>({
           ...c,
           selected_content:'football',
           selected_capa_id:null,
           selected_model_id:null
          }))
         }
        >
         <span className="wizard-choice-icon">
          ⚽
         </span>
         <strong>Futebol</strong>
         <small>
          Jogos consultados na API-Football
         </small>
        </button>

        <button
         type="button"
         className={
          config.selected_content==='ufc'
           ? 'wizard-choice selected'
           : 'wizard-choice'
         }
         onClick={()=>
          setConfig(c=>({
           ...c,
           selected_content:'ufc',
           selected_capa_id:null,
           selected_model_id:null
          }))
         }
        >
         <span className="wizard-choice-icon">
          🥊
         </span>
         <strong>UFC</strong>
         <small>
          Capas e layouts UFC
         </small>
        </button>

       </div>

      </div>


      <div>

       <strong>Tipo de card</strong>

       <div className="wizard-choice-grid">

        <button
         type="button"
         className={
          config.layout==='rivalidade'
           ? 'wizard-choice selected'
           : 'wizard-choice'
         }
         onClick={()=>
          setConfig(c=>({
           ...c,
           layout:'rivalidade',
           selected_model_id:null
          }))
         }
        >
         <span className="wizard-choice-icon">
          🆚
         </span>
         <strong>Rivalidade</strong>
         <small>
          1 confronto por banner
         </small>
        </button>

        <button
         type="button"
         className={
          config.layout==='mix5'
           ? 'wizard-choice selected'
           : 'wizard-choice'
         }
         onClick={()=>
          setConfig(c=>({
           ...c,
           layout:'mix5',
           selected_model_id:null
          }))
         }
        >
         <span className="wizard-choice-icon">
          🧩
         </span>
         <strong>Mix 5</strong>
         <small>
          Até 5 confrontos por banner
         </small>
        </button>

       </div>

      </div>


      <div className="wizard-next">

       <Button
        disabled={busy}
        onClick={()=>
         run(()=>next(2))
        }
       >
        Continuar
        <ChevronRight size={17}/>
       </Button>

      </div>

     </div>

    </section>
   }


   {step===2&&
    <section className="panel wizard-panel">

     <div className="panel-heading">
      <h2>2. Sua marca e áudio</h2>
     </div>

     <div className="form-body space-y-7">

      <div className="wizard-upload-card">

       <div>
        <strong>🖼️ Sua Logo</strong>
        <p>
         Sua marca será usada automaticamente
         nas peças geradas.
        </p>
       </div>

       <Input
        type="file"
        accept="image/png,image/jpeg"
        onChange={e=>{

         const f=
          e.target.files?.[0];

         if(!f)return;

         run(async()=>{

          if(
           f.size >
           2*1024*1024
          ){
           throw Error(
            'A logo deve ter até 2 MB.'
           );
          }

          const data=
           await new Promise<string>(
            (resolve,reject)=>{

             const r=
              new FileReader();

             r.onload=()=>
              resolve(
               String(
                r.result
               ).split(',')[1]
              );

             r.onerror=()=>
              reject(
               Error(
                'Falha ao ler logo.'
               )
              );

             r.readAsDataURL(f);
            }
           );

          set(
           'logo',
           data
          );

          set(
           'remove_logo',
           false
          );

          toast.success(
           'Logo carregada.'
          );
         });
        }}
       />

       <div className={
        logoOk
         ? 'ops-success'
         : 'ops-warning'
       }>
        {
         logoOk
          ? '✓ Logo pronta'
          : 'Envie sua logo para continuar.'
        }
       </div>

      </div>


      <div>

       <strong>🎵 Áudio dos vídeos</strong>

       <div className="wizard-audio-options">

        <label className={
         config.audio_mode==='own'
          ? 'wizard-radio selected'
          : 'wizard-radio'
        }>
         <input
          type="radio"
          name="audio_mode"
          checked={
           config.audio_mode==='own'
          }
          onChange={()=>
           set(
            'audio_mode',
            'own'
           )
          }
         />

         <div>
          <strong>Usar meu próprio áudio</strong>
          <small>
           Envie MP3, WAV, M4A, AAC ou OGG.
          </small>
         </div>
        </label>


        {config.audio_mode==='own'&&
         <div className="wizard-audio-box">

          <Input
           type="file"
           accept=".mp3,.wav,.m4a,.aac,.ogg,audio/*"
           onChange={e=>{

            const f=
             e.target.files?.[0];

            if(f){
             run(
              ()=>uploadAudio(f)
             );
            }
           }}
          />

          <p>
           {
            audio.has_audio
             ? `✓ Áudio cadastrado: ${audio.nome}`
             : 'Nenhum áudio próprio cadastrado.'
           }
          </p>

         </div>
        }


        <label className={
         config.audio_mode==='library'
          ? 'wizard-radio selected'
          : 'wizard-radio'
        }>
         <input
          type="radio"
          name="audio_mode"
          checked={
           config.audio_mode==='library'
          }
          onChange={()=>
           set(
            'audio_mode',
            'library'
           )
          }
         />

         <div>
          <strong>Biblioteca ATUALIZE</strong>
          <small>
           Escolha uma música disponibilizada pelo administrador.
          </small>
         </div>
        </label>


        {config.audio_mode==='library'&&
         <div className="audio-library-grid">

          {!audioLibrary.length&&
           <p className="ops-empty">
            A biblioteca ainda está vazia.
            O administrador poderá adicionar músicas.
           </p>
          }

          {audioLibrary.map(
           item=>
            <div
             className={
              config.audio_library_id===item.id
               ? 'audio-library-item selected'
               : 'audio-library-item'
             }
             key={item.id}
            >

             <Music size={22}/>

             <strong>
              {item.nome}
             </strong>

             <audio
              controls
              preload="none"
              src={
               api.replace(/\/$/,'')
               +'/media/audio-library/'
               +encodeURIComponent(item.id)
              }
             />

             <Button
              type="button"
              variant={
               config.audio_library_id===item.id
                ? 'default'
                : 'outline'
              }
              onClick={()=>
               set(
                'audio_library_id',
                item.id
               )
              }
             >
              {
               config.audio_library_id===item.id
                ? '✓ Áudio selecionado'
                : 'Usar este áudio'
              }
             </Button>

            </div>
          )}

         </div>
        }


        <label className={
         config.audio_mode==='none'
          ? 'wizard-radio selected'
          : 'wizard-radio'
        }>
         <input
          type="radio"
          name="audio_mode"
          checked={
           config.audio_mode==='none'
          }
          onChange={()=>
           set(
            'audio_mode',
            'none'
           )
          }
         />

         <div>
          <strong>Sem áudio</strong>
          <small>
           Gerar vídeo sem música.
          </small>
         </div>
        </label>

       </div>

      </div>


      <div className="wizard-nav">

       <Button
        variant="outline"
        onClick={()=>setStep(1)}
       >
        <ChevronLeft size={17}/>
        Voltar
       </Button>

       <Button
        disabled={
         busy
         ||
         !logoOk
         ||
         (
          config.audio_mode==='own'
          &&
          !audio.has_audio
         )
         ||
         (
          config.audio_mode==='library'
          &&
          !config.audio_library_id
         )
        }
        onClick={()=>
         run(()=>next(3))
        }
       >
        Continuar
        <ChevronRight size={17}/>
       </Button>

      </div>

     </div>

    </section>
   }


   {step===3&&
    <section className="panel wizard-panel">

     <div className="panel-heading">
      <h2>3. Escolha a capa</h2>
     </div>

     <div className="form-body">

      <div className="media-model-gallery">

       {covers.map(
        (item:Row)=>

         <article
          className={
           config.selected_capa_id===item.id
            ? 'media-choice-card selected'
            : 'media-choice-card'
          }
          key={item.id}
         >

          <img
           src={
            api.replace(/\/$/,'')
            +'/media/client-library/'
            +coverCategory
            +'/'
            +item.id
            +'/image?v='
            +libraryVersion
           }
           alt={item.nome}
          />

          <strong className="media-choice-name">
           {item.nome}
          </strong>

          <Button
           type="button"
           variant={
            config.selected_capa_id===item.id
             ? 'default'
             : 'outline'
           }
           onClick={()=>
            set(
             'selected_capa_id',
             item.id
            )
           }
          >
           {
            config.selected_capa_id===item.id
             ? '✓ CAPA SELECIONADA'
             : 'ESCOLHER ESTA CAPA'
           }
          </Button>

         </article>
       )}

      </div>


      <div className="wizard-nav">

       <Button
        variant="outline"
        onClick={()=>setStep(2)}
       >
        <ChevronLeft size={17}/>
        Voltar
       </Button>

       <Button
        disabled={
         busy
         ||
         !config.selected_capa_id
        }
        onClick={()=>
         run(()=>next(4))
        }
       >
        Continuar
        <ChevronRight size={17}/>
       </Button>

      </div>

     </div>

    </section>
   }


   {step===4&&
    <section className="panel wizard-panel">

     <div className="panel-heading">
      <div>
       <h2>4. Escolha o layout</h2>
       <p>
        {
         config.layout==='mix5'
          ? 'Mostrando somente modelos Mix 5.'
          : 'Mostrando somente modelos Rivalidade.'
        }
       </p>
      </div>
     </div>

     <div className="form-body">

      {!models.length&&
       <div className="ops-warning">
        Ainda não existem layouts cadastrados
        para esta combinação.
       </div>
      }

      <div className="media-model-gallery">

       {models.map(
        (item:Row)=>

         <article
          className={
           config.selected_model_id===item.id
            ? 'media-choice-card selected'
            : 'media-choice-card'
          }
          key={item.id}
         >

          <img
           src={
            api.replace(/\/$/,'')
            +'/media/client-library/'
            +modelCategory
            +'/'
            +item.id
            +'/image?v='
            +libraryVersion
           }
           alt={item.nome}
          />

          <strong className="media-choice-name">
           {item.nome}
          </strong>

          <Button
           type="button"
           variant={
            config.selected_model_id===item.id
             ? 'default'
             : 'outline'
           }
           onClick={()=>
            set(
             'selected_model_id',
             item.id
            )
           }
          >
           {
            config.selected_model_id===item.id
             ? '✓ MODELO SELECIONADO'
             : 'ESCOLHER ESTE MODELO'
           }
          </Button>

         </article>
       )}

      </div>


      <div className="wizard-nav">

       <Button
        variant="outline"
        onClick={()=>setStep(3)}
       >
        <ChevronLeft size={17}/>
        Voltar
       </Button>

       <Button
        disabled={
         busy
         ||
         !config.selected_model_id
        }
        onClick={()=>
         run(()=>next(5))
        }
       >
        Continuar
        <ChevronRight size={17}/>
       </Button>

      </div>

     </div>

    </section>
   }


   {step===5&&
    <section className="panel wizard-panel">

     <div className="panel-heading">
      <h2>5. Jogos e geração</h2>
     </div>

     <div className="form-body space-y-6">

      {config.selected_content==='ufc'&&
       <div className="ops-warning">
        A seleção visual de UFC já está pronta.
        A fonte de lutas será ligada ao gerador
        antes de liberar a geração UFC.
       </div>
      }


      {config.selected_content==='football'&&<>

       <div className="ops-toolbar">

        <Field title="Data">
         <Input
          type="date"
          value={day}
          onChange={e=>
           e.target.value
           &&
           setDay(
            e.target.value
           )
          }
         />
        </Field>

        <Button
         disabled={
          busy
          ||
          !saved.configured
         }
         onClick={()=>
          run(async()=>{

           await call(
            '/media/sync',
            'POST',
            {day}
           );

           await loadGames();

           toast.success(
            'Jogos atualizados.'
           );
          })
         }
        >
         <RefreshCw size={16}/>
         Buscar jogos
        </Button>

        <Button
         variant="outline"
         onClick={()=>
          setSelected(
           games.map(
            g=>g.fixture_id
           )
          )
         }
        >
         Selecionar todos
        </Button>

        <Button
         variant="ghost"
         onClick={()=>
          setSelected([])
         }
        >
         Limpar
        </Button>

       </div>


       <div className="ops-table-wrap">

        <table>

         <thead>
          <tr>
           <th/>
           <th>Horário</th>
           <th>Confronto</th>
           <th>Competição</th>
          </tr>
         </thead>

         <tbody>

          {games.map(
           g=>
            <tr key={g.fixture_id}>

             <td>
              <input
               type="checkbox"
               checked={
                selected.includes(
                 g.fixture_id
                )
               }
               onChange={e=>
                setSelected(
                 e.target.checked
                  ? [
                     ...selected,
                     g.fixture_id
                    ]
                  : selected.filter(
                     id=>
                      id!==g.fixture_id
                    )
                )
               }
              />
             </td>

             <td>
              <span className="ops-time">
               {g.time}
              </span>
             </td>

             <td>
              <strong>{g.home}</strong>
              {' × '}
              {g.away}
             </td>

             <td>
              {g.league}
             </td>

            </tr>
          )}

         </tbody>

        </table>

       </div>

      </>}


      <div>

       <strong>O que deseja gerar?</strong>

       <div className="wizard-output-grid">

        {[
         [
          'both',
          '🖼️ + 🎬',
          'Banners e vídeos'
         ],
         [
          'banner',
          '🖼️',
          'Somente banners'
         ],
         [
          'video',
          '🎬',
          'Somente vídeos'
         ]
        ].map(
         ([id,icon,label])=>

          <button
           type="button"
           key={id}
           className={
            config.output_mode===id
             ? 'wizard-choice selected'
             : 'wizard-choice'
           }
           onClick={()=>
            set(
             'output_mode',
             id
            )
           }
          >
           <span className="wizard-choice-icon">
            {icon}
           </span>
           <strong>
            {label}
           </strong>
          </button>
        )}

       </div>

      </div>


      <div className="wizard-summary">

       <h3>Resumo</h3>

       <div>
        <span>Conteúdo</span>
        <strong>
         {
          config.selected_content==='ufc'
           ? '🥊 UFC'
           : '⚽ Futebol'
         }
        </strong>
       </div>

       <div>
        <span>Tipo</span>
        <strong>
         {
          config.layout==='mix5'
           ? '🧩 Mix 5'
           : '🆚 Rivalidade'
         }
        </strong>
       </div>

       <div>
        <span>Confrontos</span>
        <strong>
         {selected.length}
        </strong>
       </div>

       <div>
        <span>Quantidade prevista</span>
        <strong>
         {totalSaidas} arte(s)
        </strong>
       </div>

       <div>
        <span>Logo</span>
        <strong>
         {logoOk?'✓ configurada':'não configurada'}
        </strong>
       </div>

      </div>


      <label className={
       telegram.configured
        ? 'wizard-radio'
        : 'wizard-radio disabled'
      }>

       <input
        type="checkbox"
        disabled={
         !telegram.configured
        }
        checked={
         Boolean(
          config.send_telegram_after
         )
        }
        onChange={e=>
         set(
          'send_telegram_after',
          e.target.checked
         )
        }
       />

       <Send size={20}/>

       <div>
        <strong>
         Enviar ao Telegram após concluir
        </strong>

        <small>
         {
          telegram.configured
           ? 'Telegram configurado nesta conta.'
           : 'Configure o Telegram no menu Configurações.'
         }
        </small>
       </div>

      </label>


      <div className="save-profile-box">

       <div>
        <strong>
         {
          editingProfileId
           ? '✏️ Editar configuração salva'
           : '💾 Salvar esta configuração'
         }
        </strong>

        <p className="muted">
         Depois você poderá gerar novamente sem repetir todas as etapas.
        </p>
       </div>

       <div className="save-profile-row">

        <Input
         value={profileName}
         placeholder="Ex.: Futebol Status"
         onChange={e=>
          setProfileName(
           e.target.value
          )
         }
        />

        <Button
         type="button"
         variant="outline"
         disabled={
          busy
          ||
          !profileName.trim()
         }
         onClick={()=>
          run(async()=>{

           await saveConfig();

           if(
            editingProfileId
           ){

            await call(
             '/media/profiles/'
             +editingProfileId
             +'/update',
             'POST',
             {
              name:
               profileName.trim()
             }
            );

            setEditingProfileId('');

            toast.success(
             'Configuração atualizada.'
            );

           }else{

            await call(
             '/media/profiles',
             'POST',
             {
              name:
               profileName.trim()
             }
            );

            toast.success(
             'Configuração salva.'
            );
           }

           setProfileName('');

           await loadProfiles();
          })
         }
        >
         {
          editingProfileId
           ? 'Salvar alterações'
           : 'Salvar configuração'
         }
        </Button>

       </div>

      </div>


      <div className="wizard-nav">

       <Button
        variant="outline"
        onClick={()=>setStep(4)}
       >
        <ChevronLeft size={17}/>
        Voltar
       </Button>

       <Button
        disabled={
         busy
         ||
         config.selected_content!=='football'
         ||
         !selected.length
         ||
         !config.selected_capa_id
         ||
         !config.selected_model_id
        }
        onClick={()=>
         run(async()=>{

          const video=
           config.output_mode!=='banner';

          await saveConfig({
           video
          });

          const queued=
           await call(
            '/media/generate',
            'POST',
            {
             day,
             fixture_ids:selected,

             ...generationOverrides(
              config,
              {
               video
              }
             )
            }
           );

          setActiveJobId(
           queued.id
          );

          await loadJobs();

          setPane(
           'progress'
          );

          toast.success(
           'Sua geração foi iniciada.'
          );
         })
        }
       >
        <Clapperboard size={17}/>
        Gerar conteúdo
       </Button>

      </div>

     </div>

    </section>
   }

  </>}


  {false&&pane==='progress'&&
   <section className="panel generation-progress">

    <div className="generation-progress-inner">

     <div className={
      activeJob?.status==='completed'
       ? 'generation-orb completed'
       : activeJob?.status==='failed'
       ? 'generation-orb failed'
       : 'generation-orb'
     }>
      {
       activeJob?.status==='completed'
        ? '✓'
        : activeJob?.status==='failed'
        ? '!'
        : '✦'
      }
     </div>

     <span className="eyebrow">
      {
       activeJob?.status==='completed'
        ? 'CONTEÚDO PRONTO'
        : activeJob?.status==='failed'
        ? 'NÃO FOI POSSÍVEL CONCLUIR'
        : 'CRIANDO SEU CONTEÚDO'
      }
     </span>

     <h2>
      {
       activeJob?.status==='completed'
        ? 'Seu conteúdo está pronto!'
        : activeJob?.status==='failed'
        ? 'A geração não foi concluída.'
        : config.output_mode==='both'
        ? 'Gerando seus banners e vídeos...'
        : config.output_mode==='video'
        ? 'Gerando seus vídeos...'
        : 'Gerando seus banners...'
      }
     </h2>

     <p className="generation-lead">
      {
       activeJob?.status==='completed'
        ? 'Todos os arquivos foram finalizados e já estão disponíveis em Meus Arquivos.'
        : activeJob?.status==='failed'
        ? (
          activeJob?.result?.message
          ||
          'Tente iniciar uma nova geração.'
         )
        : 'Isso pode demorar alguns segundos. Assim que seus conteúdos estiverem prontos, eles aparecerão automaticamente em Meus Arquivos.'
      }
     </p>

     {
      activeJob?.status!=='completed'
      &&
      activeJob?.status!=='failed'
      &&
      <div className="generation-loader">
       <span/>
      </div>
     }

     <div className="generation-stages">

      <div className="done">
       <span>✓</span>
       <div>
        <strong>Confrontos preparados</strong>
        <small>Os jogos selecionados já entraram na fila.</small>
       </div>
      </div>

      <div className={
       activeJob?.status==='running'
       ||
       activeJob?.status==='completed'
        ? 'done'
        : 'active'
      }>
       <span>
        {
         activeJob?.status==='running'
         ||
         activeJob?.status==='completed'
          ? '✓'
          : '●'
        }
       </span>
       <div>
        <strong>Montando as artes</strong>
        <small>
         Capa, layout, confrontos e identidade visual.
        </small>
       </div>
      </div>

      <div className={
       activeJob?.status==='completed'
        ? 'done'
        : activeJob?.status==='running'
        ? 'active'
        : ''
      }>
       <span>
        {
         activeJob?.status==='completed'
          ? '✓'
          : '●'
        }
       </span>
       <div>
        <strong>
         {
          config.output_mode==='banner'
           ? 'Finalizando banners'
           : 'Preparando vídeos e áudio'
         }
        </strong>
        <small>
         {
          activeJob?.result?.message
          ||
          'Aguardando processamento.'
         }
        </small>
       </div>
      </div>

      <div className={
       activeJob?.status==='completed'
        ? 'done'
        : ''
      }>
       <span>
        {
         activeJob?.status==='completed'
          ? '✓'
          : '○'
        }
       </span>
       <div>
        <strong>Arquivos prontos</strong>
        <small>
         Banner, vídeo e pacote ZIP.
        </small>
       </div>
      </div>

     </div>

     <div className="generation-actions">

      {
       activeJob?.status==='completed'
       &&
       <Button
        onClick={()=>
         setPane('files')
        }
       >
        Ver meus arquivos
        <ChevronRight size={17}/>
       </Button>
      }

      {
       activeJob?.status==='failed'
       &&
       <Button
        variant="outline"
        onClick={()=>{
         setPane('wizard');
         setStep(5);
        }}
       >
        Voltar e tentar novamente
       </Button>
      }

      {
       activeJob
       &&
       !['completed','failed'].includes(
        activeJob?.status
       )
       &&
       <Button
        variant="outline"
        onClick={()=>
         setPane('files')
        }
       >
        Ir para Meus Arquivos
       </Button>
      }

     </div>

    </div>

   </section>
  }


  {pane==='progress'&&
   <section className="panel generation-progress">

    <div className="generation-progress-inner">

     <div className={
      activeJob?.status==='completed'
       ? 'generation-orb completed'
       : activeJob?.status==='failed'
       ? 'generation-orb failed'
       : 'generation-orb'
     }>
      {
       activeJob?.status==='completed'
        ? '✓'
        : activeJob?.status==='failed'
        ? '!'
        : '✦'
      }
     </div>

     <span className="eyebrow">
      {
       activeJob?.status==='completed'
        ? 'CONTEÚDO PRONTO'
        : 'GERANDO SEU CONTEÚDO'
      }
     </span>

     <h2>
      {
       activeJob?.status==='completed'
        ? 'Seu conteúdo está pronto!'
        : config.output_mode==='both'
        ? 'Gerando seus banners e vídeos...'
        : config.output_mode==='video'
        ? 'Gerando seus vídeos...'
        : 'Gerando seus banners...'
      }
     </h2>

     <p className="generation-lead">
      {
       activeJob?.status==='completed'
        ? 'Seus arquivos já estão disponíveis em Meus Arquivos.'
        : 'Isso pode demorar alguns segundos. Assim que o conteúdo estiver pronto você poderá visualizar e baixar tudo em Meus Arquivos.'
      }
     </p>

     {
      activeJob?.status!=='completed'
      &&
      activeJob?.status!=='failed'
      &&
      <div className="generation-loader">
       <span/>
      </div>
     }

     <div className="generation-stages">

      <div className="done">
       <span>✓</span>
       <div>
        <strong>Configuração carregada</strong>
        <small>
         Capa, layout, logo e opções preparadas.
        </small>
       </div>
      </div>

      <div className={
       ['running','completed'].includes(
        activeJob?.status
       )
        ? 'done'
        : 'active'
      }>
       <span>
        {
         ['running','completed'].includes(
          activeJob?.status
         )
          ? '✓'
          : '●'
        }
       </span>

       <div>
        <strong>Gerando as artes</strong>
        <small>
         {
          activeJob?.result?.message
          ||
          'Aguardando processamento.'
         }
        </small>
       </div>

      </div>

      <div className={
       activeJob?.status==='completed'
        ? 'done'
        : activeJob?.status==='running'
        ? 'active'
        : ''
      }>
       <span>
        {
         activeJob?.status==='completed'
          ? '✓'
          : '○'
        }
       </span>

       <div>
        <strong>
         Finalizando vídeos e áudio
        </strong>
        <small>
         Preparando os arquivos finais.
        </small>
       </div>

      </div>

      <div className={
       activeJob?.status==='completed'
        ? 'done'
        : ''
      }>
       <span>
        {
         activeJob?.status==='completed'
          ? '✓'
          : '○'
        }
       </span>

       <div>
        <strong>Conteúdo pronto</strong>
        <small>
         Disponível em Meus Arquivos.
        </small>
       </div>

      </div>

     </div>

     <div className="generation-actions">

      {
       activeJob?.status==='completed'
       &&
       <Button
        onClick={()=>
         setPane('files')
        }
       >
        Ver meus arquivos
        <ChevronRight size={17}/>
       </Button>
      }

      {
       activeJob?.status==='failed'
       &&
       <Button
        variant="outline"
        onClick={()=>{
         setPane('wizard');
         setStep(5);
        }}
       >
        Tentar novamente
       </Button>
      }

      {
       activeJob
       &&
       !['completed','failed'].includes(
        activeJob?.status
       )
       &&
       <Button
        variant="outline"
        onClick={()=>
         setPane('files')
        }
       >
        Ir para Meus Arquivos
       </Button>
      }

     </div>

    </div>

   </section>
  }


  {pane==='api'&&
   <section className="panel ops-box">

    <div className="panel-heading">
     <h2>
      {
       user.role==='admin'
        ? 'API-Football e automação'
        : 'Ligas e automação'
      }
     </h2>

     <KeyRound/>
    </div>

    <div className="form-body">

     {user.role==='admin'&&
      <Field title={
       saved.configured
        ? 'Nova chave — deixe vazio para manter'
        : 'Chave API-Football / API-Sports'
      }>
       <Input
        type="password"
        autoComplete="new-password"
        value={config.api_key}
        onChange={e=>
         set(
          'api_key',
          e.target.value
         )
        }
       />
      </Field>
     }


     <Field title="Fuso dos jogos">
      <Input
       value={config.timezone}
       onChange={e=>
        set(
         'timezone',
         e.target.value
        )
       }
      />
     </Field>


     <div className="media-leagues">

      {Object.entries((config.available_leagues||leagues) as Record<string,string>).map(
       ([id,name])=>

        <label
         key={id}
         className="ops-check"
        >

         <input
          type="checkbox"
          checked={
           config.leagues.includes(
            Number(id)
           )
          }
          onChange={e=>
           set(
            'leagues',
            e.target.checked
             ? [
                ...config.leagues,
                Number(id)
               ]
             : config.leagues.filter(
                (n:number)=>
                 n!==Number(id)
               )
           )
          }
         />

         <span>
          <b>{name}</b>
          <small>ID {id}</small>
         </span>

        </label>
      )}

     </div>


     <Button
      disabled={busy}
      onClick={()=>
       run(async()=>{

        if(
         user.role==='admin'
         &&
         config.api_key.trim()
        ){
         await call(
          '/admin/media/provider',
          'POST',
          {
           api_key:
            config.api_key.trim()
          }
         );
        }

        await saveConfig();

        toast.success(
         'Configurações salvas.'
        );
       })
      }
     >
      <Check size={16}/>
      Salvar
     </Button>

    </div>

   </section>
  }


  {pane==='files'&&
   <div className="ops-grid">

    <section className="panel ops-box">

     <div className="panel-heading">

      <div>
       <h2>Gerações recentes</h2>
       <p>
        {
         lastJobsRefresh
          ? `Atualizado às ${lastJobsRefresh.toLocaleTimeString('pt-BR')}`
          : 'Carregando...'
        }
       </p>
      </div>

      <Button
       variant="ghost"
       onClick={()=>
        run(loadJobs)
       }
      >
       <RefreshCw size={16}/>
       Atualizar
      </Button>

     </div>

     <div className="form-body">

      {!jobs.length&&
       <p className="ops-empty">
        Seus arquivos aparecerão aqui.
       </p>
      }

      {jobs.map(
       j=>

        <div
         className="ops-list-card"
         key={j.id}
        >

         <div className="media-job-title">
          <strong>{j.day}</strong>
          <span className={
           `media-job-status ${j.status}`
          }>
           {
            ({
             queued:'Na fila',
             running:'Gerando',
             completed:'Pronto',
             failed:'Falhou'
            } as Row)[j.status]
            ||j.status
           }
          </span>
         </div>

         <p>
          {
           j.result.message
           ||
           'Aguardando processamento.'
          }
         </p>

         {j.result.files&&
          <div className="generated-files-grid">

           {
            j.result.files
             .filter(
              (n:string)=>
               n.endsWith('.png')
               ||
               n.endsWith('.mp4')
             )
             .map(
              (name:string)=>

               <article
                className="generated-file-card"
                key={name}
               >

                {
                 name.endsWith('.png')
                  ? <img
                     src={
                      api.replace(/\/$/,'')
                      +'/media/jobs/'
                      +j.id
                      +'/file/'
                      +encodeURIComponent(name)
                     }
                     alt={name}
                    />

                  : <video
                     controls
                     preload="metadata"
                     src={
                      api.replace(/\/$/,'')
                      +'/media/jobs/'
                      +j.id
                      +'/file/'
                      +encodeURIComponent(name)
                     }
                    />
                }

                <strong>
                 {
                  name.endsWith('.mp4')
                   ? '🎬 '+name
                   : '🖼️ '+name
                 }
                </strong>

                <div className="generated-file-actions">

                 <Button
                  size="sm"
                  variant="outline"
                  onClick={()=>
                   run(
                    ()=>asset(
                     j,
                     name,
                     true
                    )
                   )
                  }
                 >
                  Ver
                 </Button>

                 <Button
                  size="sm"
                  onClick={()=>
                   run(
                    ()=>asset(
                     j,
                     name
                    )
                   )
                  }
                 >
                  <Download size={14}/>
                  Baixar
                 </Button>

                </div>

               </article>
             )
           }

          </div>
         }

         {j.result.files&&
          <div className="ops-actions">

           {
            j.result.files.find(
             (n:string)=>
              n.endsWith('.png')
            )
            &&
            <Button
             variant="outline"
             onClick={()=>
              run(
               ()=>asset(
                j,
                j.result.files.find(
                 (n:string)=>
                  n.endsWith('.png')
                ),
                true
               )
              )
             }
            >
             Ver banner
            </Button>
           }

           {
            j.result.files.find(
             (n:string)=>
              n.endsWith('.mp4')
            )
            &&
            <Button
             variant="outline"
             onClick={()=>
              run(
               ()=>asset(
                j,
                j.result.files.find(
                 (n:string)=>
                  n.endsWith('.mp4')
                ),
                true
               )
              )
             }
            >
             Ver vídeo
            </Button>
           }

{j.result.files.some(
            (n:string)=>
             n.endsWith('.png')
             ||
             n.endsWith('.mp4')
            )&&
            <Button
             onClick={()=>
              run(
               ()=>downloadAll(j)
              )
             }
            >
             <Download size={14}/>
             Baixar todos
            </Button>
           }

           <Button
            variant="destructive"
            onClick={()=>
             run(
              ()=>deleteJob(j)
             )
            }
           >
            🗑️ Apagar
           </Button>

          </div>
         }

        </div>
      )}

     </div>

    </section>


    <section className="panel ops-box">

     <div className="panel-heading">
      <h2>Prévia</h2>
     </div>

     <div className="form-body">

      {
       preview
        ? preview.video
         ? <video
            controls
            src={preview.url}
            className="media-preview"
           />
         : <img
            src={preview.url}
            alt="Prévia"
            className="media-preview"
           />
        : <p className="ops-empty">
           Escolha um arquivo para visualizar.
          </p>
      }

     </div>

    </section>

   </div>
  }

 </div>;
}
