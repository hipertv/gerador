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

import InfoServersBotModelosAdmin from "./infoserversbot-modelos-admin";


type ApiCall = (
  path:string,
  method?:string,
  body?:unknown
) => Promise<any>;


const dinheiro=(n:number)=>
  new Intl.NumberFormat(
    "pt-BR",
    {
      style:"currency",
      currency:"BRL"
    }
  ).format((n||0)/100);


function InfoServersBotOverview({
  call
}:{
  call:ApiCall
}){

  const [dados,setDados]=
    useState<any>(null);

  const [busy,setBusy]=
    useState<string>("");

  const [menus,setMenus]=
    useState<any[]>([]);


  async function carregar(){

    try{

      const r=await call(
        "/admin/infoserversbot"
      );

      setDados(r);

      try{

        const m=await call(
          "/admin/infoserversbot/menus"
        );

        setMenus(
          m?.menus || []
        );

      }catch{
        setMenus([]);
      }

    }catch(e:any){

      toast.error(
        e?.message
        || "Falha ao consultar INFOSERVERSBOT."
      );
    }
  }


  async function alternarMenu(
    chave:string,
    ativo:boolean
  ){

    setBusy("menu-"+chave);

    try{

      await call(
        "/admin/infoserversbot/menus/"
        + encodeURIComponent(chave)
        + "/"
        + (ativo ? "0" : "1"),
        "POST"
      );

      toast.success(
        ativo
          ? "Menu ocultado no Telegram."
          : "Menu liberado no Telegram."
      );

      await carregar();

    }catch(e:any){

      toast.error(
        e?.message
        || "Falha ao alterar menu."
      );

    }finally{

      setBusy("");
    }
  }


  async function reiniciar(
    alvo:string,
    nome:string
  ){

    if(
      !window.confirm(
        "Reiniciar "+nome+"?"
      )
    ){
      return;
    }

    setBusy(alvo);

    try{

      await call(
        "/admin/infoserversbot/restart/"
        + alvo,
        "POST"
      );

      toast.success(
        nome+" reiniciado."
      );

      await carregar();

    }catch(e:any){

      toast.error(
        e?.message
        || "Falha ao reiniciar."
      );

    }finally{

      setBusy("");
    }
  }


  useEffect(()=>{

    carregar();

    const timer=setInterval(
      carregar,
      10000
    );

    return ()=>clearInterval(
      timer
    );

  },[]);


  const services=
    dados?.services || {};
return (
    <div className="space-y-5">

      <div className="rounded-xl border bg-white p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div>

            <h3 className="text-xl font-semibold">
              🤖 INFOSERVERSBOT
            </h3>

            <p className="text-sm text-muted-foreground">
              Administração independente do Bot Telegram antigo.
            </p>

          </div>

          <div className="flex flex-wrap gap-2">

            <Button
              variant="outline"
              onClick={carregar}
            >
              Atualizar
            </Button>

            <Button
              variant="outline"
              disabled={!!busy}
              onClick={()=>
                reiniciar(
                  "all",
                  "todos os serviços do INFOSERVERSBOT"
                )
              }
            >
              {busy==="all"
                ? "⏳ Reiniciando..."
                : "Reiniciar tudo"}
            </Button>

          </div>

        </div>

      </div>


      <div className="grid gap-4 md:grid-cols-3">

        {[
          ["bot","Bot principal"],
          ["webhook","Webhook PaggPay"],
          ["checkout","Checkout"]
        ].map(([id,nome])=>{

          const s=services[id] || {};

          const ativo=
            s.status==="active";

          return (
            <div
              key={id}
              className="rounded-xl border bg-white p-5"
            >

              <div className="text-sm text-muted-foreground">
                {nome}
              </div>

              <div className="mt-2 text-xl font-semibold">
                {ativo
                  ? "🟢 Ativo"
                  : "🔴 "+(s.status || "Inativo")}
              </div>

              <div className="mt-1 text-xs text-muted-foreground">
                {s.service || "—"}
              </div>

              <Button
                className="mt-4"
                variant="outline"
                disabled={!!busy}
                onClick={()=>
                  reiniciar(
                    id,
                    nome
                  )
                }
              >
                {busy===id
                  ? "⏳ Reiniciando..."
                  : "Reiniciar"}
              </Button>

            </div>
          );
        })}

      </div>


      <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-6">

        {[
          [
            "Clientes",
            dados?.resumo?.clientes
          ],
          [
            "Ativas",
            dados?.resumo?.assinaturas_ativas
          ],
          [
            "Aguardando",
            dados?.resumo?.aguardando_pagamento
          ],
          [
            "Pix pendentes",
            dados?.resumo?.pix_pendentes
          ],
          [
            "Pix pagos",
            dados?.resumo?.pix_pagos
          ],
          [
            "Pagamentos",
            dados?.resumo?.pagamentos
          ]
        ].map(([nome,valor])=>
          <div
            key={String(nome)}
            className="rounded-xl border bg-white p-4"
          >
            <div className="text-xs text-muted-foreground">
              {nome}
            </div>

            <div className="mt-2 text-xl font-semibold">
              {valor ?? "—"}
            </div>
          </div>
        )}

      </div>


      <div className="rounded-xl border bg-white p-5">

        <h3 className="text-lg font-semibold">
          🎛️ Menus visíveis no Telegram
        </h3>

        <p className="mt-1 text-sm text-muted-foreground">
          Oculte temporariamente funções em manutenção.
          O bot continua funcionando normalmente.
        </p>

        <div className="mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-3">

          {menus.map(
            (m:any)=>{

              const ativo=!!m.ativo;

              return (
                <div
                  key={m.chave}
                  className="rounded-lg border p-4"
                >

                  <div className="font-medium">
                    {m.nome}
                  </div>

                  <div className="mt-2 text-sm">
                    {ativo
                      ? "🟢 Visível para clientes"
                      : "🔴 Oculto para clientes"}
                  </div>

                  <Button
                    className="mt-3"
                    variant="outline"
                    disabled={!!busy}
                    onClick={()=>
                      alternarMenu(
                        m.chave,
                        ativo
                      )
                    }
                  >
                    {busy==="menu-"+m.chave
                      ? "⏳ Salvando..."
                      : ativo
                        ? "Ocultar"
                        : "Liberar"}
                  </Button>

                </div>
              );
            }
          )}

        </div>

      </div>


      <div className="rounded-xl border bg-white p-5">

        <h3 className="text-lg font-semibold">
          💳 Planos do INFOSERVERSBOT
        </h3>

        <div className="mt-4 grid gap-3 md:grid-cols-2">

          {(dados?.planos || []).map(
            (p:any)=>
              <div
                key={p.webstream_plan_id}
                className="rounded-lg border p-4"
              >

                <b>{p.nome}</b>

                <div className="mt-1 text-sm">
                  {dinheiro(p.valor_centavos)}
                  {" · "}
                  {p.dias} dias
                </div>

              </div>
          )}

        </div>

      </div>


      <div className="rounded-xl border bg-white p-5">

        <h3 className="text-lg font-semibold">
          👥 Assinaturas recentes
        </h3>

        <div className="mt-4 overflow-x-auto">

          <table className="w-full text-sm">

            <thead>
              <tr>
                <th className="text-left p-2">
                  Telegram
                </th>
                <th className="text-left p-2">
                  Status
                </th>
                <th className="text-left p-2">
                  Início
                </th>
                <th className="text-left p-2">
                  Vencimento
                </th>
              </tr>
            </thead>

            <tbody>

              {(dados?.assinaturas || []).map(
                (a:any)=>
                  <tr
                    key={a.telegram_id}
                    className="border-t"
                  >
                    <td className="p-2">
                      {a.telegram_id}
                    </td>

                    <td className="p-2">
                      {a.status}
                    </td>

                    <td className="p-2">
                      {a.inicio_em || "—"}
                    </td>

                    <td className="p-2">
                      {a.vencimento_em || "—"}
                    </td>
                  </tr>
              )}

            </tbody>

          </table>

        </div>

      </div>


      <div className="rounded-xl border bg-white p-5">

        <h3 className="text-lg font-semibold">
          ⚡ Pix recentes
        </h3>

        <div className="mt-4 overflow-x-auto">

          <table className="w-full text-sm">

            <thead>
              <tr>
                <th className="text-left p-2">
                  Telegram
                </th>
                <th className="text-left p-2">
                  Valor
                </th>
                <th className="text-left p-2">
                  Status
                </th>
                <th className="text-left p-2">
                  Criado
                </th>
                <th className="text-left p-2">
                  WEBSTREAM
                </th>
              </tr>
            </thead>

            <tbody>

              {(dados?.pix || []).map(
                (p:any)=>
                  <tr
                    key={p.id}
                    className="border-t"
                  >
                    <td className="p-2">
                      {p.telegram_id}
                    </td>

                    <td className="p-2">
                      {dinheiro(
                        p.valor_centavos
                      )}
                    </td>

                    <td className="p-2">
                      {p.status}
                    </td>

                    <td className="p-2">
                      {p.criado_em || "—"}
                    </td>

                    <td className="p-2">
                      {p.webstream_user_id
                        ? "✅ Vinculado"
                        : "⚪ Não vinculado"}
                    </td>
                  </tr>
              )}

            </tbody>

          </table>

        </div>

      </div>

    </div>
  );
}

/* INFOSERVERSBOT_ADMIN_TABS_V2 */

export default function InfoServersBotAdmin({
  call
}:{
  call:ApiCall
}){

  const [aba,setAba]=
    useState<"geral"|"modelos">(()=>{
      if(typeof window==="undefined"){
        return "geral";
      }

      return sessionStorage.getItem(
        "atualize.infoserversbot.aba"
      )==="modelos"
        ? "modelos"
        : "geral";
    });

  useEffect(()=>{

    if(typeof window!=="undefined"){

      sessionStorage.setItem(
        "atualize.infoserversbot.aba",
        aba
      );

    }

  },[aba]);


  return (

    <div className="isb-admin-wrapper">

      <div className="isb-admin-tabs">

        <button
          className={
            aba==="geral"
            ? "active"
            : ""
          }
          onClick={()=>
            setAba("geral")
          }
        >
          📊 Visão geral
        </button>

        <button
          className={
            aba==="modelos"
            ? "active"
            : ""
          }
          onClick={()=>
            setAba("modelos")
          }
        >
          🖼️ Modelos e Capas
        </button>

      </div>

      {aba==="geral"
        ? (
          <InfoServersBotOverview
            call={call}
          />
        )
        : (
          <InfoServersBotModelosAdmin
            call={call}
          />
        )
      }

    </div>

  );
}

