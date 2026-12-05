"use client";

import {
  useEffect,
  useState
} from "react";

import {
  Button
} from "@/components/ui/button";

import {
  toast
} from "sonner";


type ApiCall = (
  path: string,
  method?: string,
  body?: unknown
) => Promise<any>;


export default function BotAdmin({
  call
}: {
  call: ApiCall
}) {

  const [dados,setDados] =
    useState<any>(null);

  const [busy,setBusy] =
    useState<string>("");


  async function carregar() {

    try {

      const r=await call(
        "/admin/bot"
      );

      setDados(r);

    } catch(e:any) {

      toast.error(
        e?.message
        || "Falha ao consultar o bot."
      );
    }
  }


  async function executar(
    id:string,
    titulo:string
  ) {

    const ok=window.confirm(
      titulo
      + "\n\n"
      + "Essa ação vai usar o mesmo "
      + "processo do Bot Telegram e pode "
      + "gerar/enviar arquivos para o "
      + "servidor remoto ativo.\n\n"
      + "Deseja continuar?"
    );

    if(!ok){
      return;
    }

    setBusy(id);

    try {

      const r=await call(
        "/admin/bot/action",
        "POST",
        {
          action:id
        }
      );

      toast.success(
        r.message
        || "Processo iniciado."
      );

      await carregar();

    } catch(e:any) {

      toast.error(
        e?.message
        || "Falha ao iniciar."
      );

    } finally {

      setBusy("");
    }
  }


  async function reiniciarBot(){

    if(
      !window.confirm(
        "Reiniciar somente o Bot Telegram?"
      )
    ){
      return;
    }

    setBusy("restart");

    try {

      await call(
        "/admin/bot/restart",
        "POST"
      );

      toast.success(
        "Bot Telegram reiniciado."
      );

      await carregar();

    } catch(e:any){

      toast.error(
        e?.message
        || "Falha ao reiniciar."
      );

    } finally {

      setBusy("");
    }
  }


  useEffect(()=>{

    carregar();

    const timer=setInterval(
      carregar,
      8000
    );

    return ()=>clearInterval(
      timer
    );

  },[]);


  const ativo=
    dados?.bot?.status==="active";


  return (
    <div className="space-y-5">

      <div className="grid gap-4 md:grid-cols-3">

        <div className="rounded-xl border bg-white p-5">
          <div className="text-sm text-muted-foreground">
            Bot Telegram
          </div>

          <div className="mt-2 text-xl font-semibold">
            {ativo ? "🟢 Ativo" : "🔴 Inativo"}
          </div>

          <div className="mt-1 text-sm text-muted-foreground">
            {dados?.bot?.service || "informativos-bot.service"}
          </div>
        </div>


        <div className="rounded-xl border bg-white p-5">
          <div className="text-sm text-muted-foreground">
            Informativos
          </div>

          <div className="mt-2 text-xl font-semibold">
            {dados?.informativos?.status==="active"
              ? "🟢 Ativo"
              : "🔴 Inativo"}
          </div>
        </div>


        <div className="rounded-xl border bg-white p-5">
          <div className="text-sm text-muted-foreground">
            Monitor UFC
          </div>

          <div className="mt-2 text-xl font-semibold">
            {dados?.ufc_timer?.status==="active"
              ? "🟢 Ativo"
              : "⚪ "+(dados?.ufc_timer?.status || "—")}
          </div>
        </div>

      </div>


      <div className="rounded-xl border bg-white p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div>
            <h3 className="text-lg font-semibold">
              🎬 Atualizar vídeos
            </h3>

            <p className="text-sm text-muted-foreground">
              Os mesmos controles principais do menu /atualizar do Telegram.
            </p>
          </div>

          <div className="flex gap-2">

            <Button
              variant="outline"
              onClick={carregar}
            >
              Atualizar status
            </Button>

            <Button
              variant="outline"
              disabled={busy==="restart"}
              onClick={reiniciarBot}
            >
              Reiniciar Bot
            </Button>

          </div>
        </div>


        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">

          {(dados?.video_menu || []).map(
            (item:any)=>(
              <Button
                key={item.id}
                variant="outline"
                className="h-14 justify-start text-base"
                disabled={!!busy}
                onClick={()=>
                  executar(
                    item.id,
                    item.label
                  )
                }
              >
                {busy===item.id
                  ? "⏳ Iniciando..."
                  : item.label}
              </Button>
            )
          )}

        </div>

        <div className="mt-4 rounded-lg border p-3 text-sm">
          ⚠️ Enquanto a máquina XUI estiver sendo formatada,
          não execute os botões acima.
        </div>

      </div>


      <div className="grid gap-4 lg:grid-cols-2">

        <div className="rounded-xl border bg-white p-5">

          <h3 className="text-lg font-semibold">
            🍿 Entretenimento
          </h3>

          <p className="mt-1 text-sm text-muted-foreground">
            Menu atual do Bot Telegram.
          </p>

          <div className="mt-4 grid gap-2 sm:grid-cols-2">

            {(dados?.entretenimento || []).map(
              (nome:string)=>(
                <div
                  key={nome}
                  className="rounded-lg border px-4 py-3 text-sm font-medium"
                >
                  {nome}
                </div>
              )
            )}

          </div>

          <p className="mt-4 text-xs text-muted-foreground">
            Nesta etapa o menu fica visível no ADM.
            Vamos ligar as ações de filmes/séries ao Estúdio Criativo
            sem mexer no funcionamento atual do Telegram.
          </p>

        </div>


        <div className="rounded-xl border bg-white p-5">

          <h3 className="text-lg font-semibold">
            🤖 Comandos do bot
          </h3>

          <p className="mt-1 text-sm text-muted-foreground">
            Comandos reconhecidos atualmente.
          </p>

          <div className="mt-4 flex flex-wrap gap-2">

            {(dados?.commands || []).map(
              (cmd:string)=>(
                <code
                  key={cmd}
                  className="rounded-md border bg-slate-50 px-3 py-2 text-sm"
                >
                  {cmd}
                </code>
              )
            )}

          </div>

        </div>

      </div>


      <div className="rounded-xl border bg-white p-5">

        <h3 className="text-lg font-semibold">
          📋 Processos recentes
        </h3>

        {!dados?.jobs?.length ? (

          <p className="mt-3 text-sm text-muted-foreground">
            Nenhum processo iniciado pelo ADM.
          </p>

        ) : (

          <div className="mt-4 space-y-2">

            {dados.jobs.map(
              (job:any)=>(
                <div
                  key={job.unit}
                  className="flex flex-wrap justify-between gap-3 rounded-lg border p-3"
                >
                  <div>
                    <div className="font-medium">
                      {job.action}
                    </div>

                    <div className="text-xs text-muted-foreground">
                      {job.unit}
                    </div>
                  </div>

                  <div className="text-sm font-medium">
                    {job.status}
                  </div>
                </div>
              )
            )}

          </div>
        )}

      </div>

    </div>
  );
}
