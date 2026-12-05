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


const CATEGORIAS = [
  {
    id:"capas_futebol",
    nome:"⚽ Banner · Capas Futebol",
    detalhe:"Capas para banner"
  },
  {
    id:"banners_futebol_rivalidade",
    nome:"⚽ Banner · Rivalidade",
    detalhe:"1 jogo por banner"
  },
  {
    id:"banners_futebol_mix5",
    nome:"⚽ Banner · Mix 5",
    detalhe:"Até 5 jogos por banner"
  },

  {
    id:"capas_video_futebol",
    nome:"🎬 Vídeo · Capas Futebol",
    detalhe:"Capas para vídeo"
  },
  {
    id:"videos_futebol_rivalidade",
    nome:"🎬 Vídeo · Rivalidade",
    detalhe:"Layout de vídeo individual"
  },
  {
    id:"videos_futebol_mix5",
    nome:"🎬 Vídeo · Mix 5",
    detalhe:"Layout de vídeo Mix"
  },

  {
    id:"capas_ufc",
    nome:"🥊 Banner · Capas UFC",
    detalhe:"Capas para banner UFC"
  },
  {
    id:"banners_ufc_rivalidade",
    nome:"🥊 Banner · Rivalidade UFC",
    detalhe:"1 luta por banner"
  },
  {
    id:"banners_ufc_mix5",
    nome:"🥊 Banner · Mix 5 UFC",
    detalhe:"Até 5 lutas por banner"
  },

  {
    id:"capas_video_ufc",
    nome:"🎬 Vídeo · Capas UFC",
    detalhe:"Capas de vídeo UFC"
  },
  {
    id:"videos_ufc_rivalidade",
    nome:"🎬 Vídeo · Rivalidade UFC",
    detalhe:"Layout de vídeo UFC"
  },
  {
    id:"videos_ufc_mix5",
    nome:"🎬 Vídeo · Mix 5 UFC",
    detalhe:"Layout Mix de vídeo UFC"
  },

  {
    id:"audio_biblioteca",
    nome:"🎵 Biblioteca de Áudio",
    detalhe:"Músicas disponíveis aos clientes"
  }
];


function arquivoParaBase64(
  file: File
): Promise<string> {

  return new Promise(
    (resolve,reject)=>{

      const reader=
        new FileReader();

      reader.onload=()=>{

        const texto=
          String(
            reader.result || ""
          );

        const pos=
          texto.indexOf(",");

        resolve(
          pos >= 0
            ? texto.slice(pos+1)
            : texto
        );
      };

      reader.onerror=()=>{
        reject(
          new Error(
            "Não consegui ler o ZIP."
          )
        );
      };

      reader.readAsDataURL(
        file
      );
    }
  );
}


export default function
InfoserversbotModelosLote({
  call
}: {
  call: ApiCall
}) {

  const [categoria,setCategoria]=
    useState("banners_status");

  const [arquivo,setArquivo]=
    useState<File|null>(null);

  const [substituir,setSubstituir]=
    useState(false);

  const [busy,setBusy]=
    useState("");

  const [status,setStatus]=
    useState<any>(null);


  async function carregar() {

    try {

      const r=await call(
        "/admin/infoserversbot/modelos/bulk/status"
      );

      setStatus(r);

    } catch(e:any) {

      console.error(e);
    }
  }


  useEffect(()=>{
    carregar();
  },[]);


  async function importar() {

    if(!arquivo) {

      toast.error(
        "Escolha um arquivo ZIP."
      );

      return;
    }

    if(
      arquivo.size
      >
      40 * 1024 * 1024
    ) {

      toast.error(
        "O ZIP deve ter no máximo 40 MB."
      );

      return;
    }

    if(
      !arquivo.name
        .toLowerCase()
        .endsWith(".zip")
    ) {

      toast.error(
        "Selecione um arquivo .zip."
      );

      return;
    }

    if(substituir) {

      const ok=window.confirm(
        "SUBSTITUIR TODOS os arquivos desta categoria?\n\n"
        +"O sistema fará backup antes de apagar os atuais."
      );

      if(!ok) return;
    }

    try {

      setBusy("importar");

      const zip_base64=
        await arquivoParaBase64(
          arquivo
        );

      const r=await call(
        "/admin/infoserversbot/modelos/bulk/import",
        "POST",
        {
          categoria,
          zip_base64,
          substituir
        }
      );

      toast.success(
        substituir
          ? `Categoria substituída: ${r.total} arquivos`
          : `${r.adicionados} arquivos adicionados`
      );

      setArquivo(null);

      const input=
        document.getElementById(
          "infoserversbot-zip"
        ) as HTMLInputElement|null;

      if(input) {
        input.value="";
      }

      await carregar();

    } catch(e:any) {

      toast.error(
        e?.message
        || "Erro ao importar ZIP."
      );

    } finally {

      setBusy("");
    }
  }


  async function apagarTudo() {

    const atual=
      CATEGORIAS.find(
        x=>x.id===categoria
      );

    const ok=window.confirm(
      "ATENÇÃO!\n\n"
      +"Apagar TODOS os arquivos de:\n"
      +(atual?.nome || categoria)
      +"?\n\n"
      +"Um backup será criado automaticamente."
    );

    if(!ok) return;

    const segunda=window.confirm(
      "Confirma novamente a exclusão completa?"
    );

    if(!segunda) return;

    try {

      setBusy("apagar");

      const r=await call(
        "/admin/infoserversbot/modelos/bulk/delete-all",
        "POST",
        {
          categoria,
          confirmacao: "APAGAR"
        }
      );

      toast.success(
        `${r.removidos} arquivos removidos. Backup criado.`
      );

      await carregar();

    } catch(e:any) {

      toast.error(
        e?.message
        || "Erro ao apagar categoria."
      );

    } finally {

      setBusy("");
    }
  }


  const grupos=
    status?.grupos || {};


  return (
    <div
      className="rounded-2xl border p-5 mb-6 space-y-5"
    >

      <div>
        <h3 className="text-xl font-semibold">
          📦 Importação em massa
        </h3>

        <p className="text-sm opacity-70 mt-1">
          Envie capas, layouts ou músicas em um único ZIP.
          O sistema cadastra os arquivos automaticamente.
        </p>
      </div>


      <div
        className="grid gap-4 md:grid-cols-2"
      >

        <div>
          <label className="text-sm font-medium">
            Categoria
          </label>

          <select
            className="mt-2 w-full rounded-lg border bg-background px-3 py-2"
            value={categoria}
            onChange={
              e=>setCategoria(
                e.target.value
              )
            }
          >
            {
              CATEGORIAS.map(
                x=>(
                  <option
                    key={x.id}
                    value={x.id}
                  >
                    {x.nome}
                  </option>
                )
              )
            }
          </select>
        </div>


        <div>
          <label className="text-sm font-medium">
            Arquivo ZIP
          </label>

          <input
            id="infoserversbot-zip"
            type="file"
            accept=".zip,application/zip"
            className="mt-2 block w-full text-sm"
            onChange={
              e=>setArquivo(
                e.target.files?.[0]
                || null
              )
            }
          />
        </div>

      </div>


      <label
        className="flex items-start gap-3 rounded-xl border p-4 cursor-pointer"
      >
        <input
          type="checkbox"
          checked={substituir}
          onChange={
            e=>setSubstituir(
              e.target.checked
            )
          }
          className="mt-1"
        />

        <span>
          <strong>
            Substituir tudo
          </strong>

          <span className="block text-sm opacity-70">
            Apaga os arquivos atuais da categoria,
            cria backup e usa somente os arquivos
            existentes no novo ZIP.
          </span>
        </span>
      </label>


      <div
        className="flex flex-wrap gap-3"
      >
        <Button
          onClick={importar}
          disabled={
            !!busy
            || !arquivo
          }
        >
          {
            busy==="importar"
              ? "Importando..."
              : (
                substituir
                  ? "📦 Substituir por ZIP"
                  : "📤 Adicionar ZIP"
              )
          }
        </Button>

        <Button
          variant="destructive"
          onClick={apagarTudo}
          disabled={!!busy}
        >
          {
            busy==="apagar"
              ? "Apagando..."
              : "🗑️ Apagar todos"
          }
        </Button>

        <Button
          variant="outline"
          onClick={carregar}
          disabled={!!busy}
        >
          🔄 Atualizar
        </Button>
      </div>


      <div
        className="grid gap-3 md:grid-cols-2 xl:grid-cols-4"
      >
        {
          CATEGORIAS.map(
            x=>{

              const d=
                grupos[x.id];

              return (
                <div
                  key={x.id}
                  className="rounded-xl border p-4"
                >
                  <div className="font-medium">
                    {x.nome}
                  </div>

                  <div className="mt-2 text-2xl font-bold">
                    {
                      d?.arquivos ?? "-"
                    }
                  </div>

                  <div className="text-xs opacity-60">
                    arquivos físicos
                  </div>

                  <div className="text-xs opacity-60 mt-2">
                    {x.detalhe}
                  </div>
                </div>
              );
            }
          )
        }
      </div>


      <div
        className="rounded-xl border p-4 text-sm space-y-1"
      >
        <div className="font-medium">
          Como montar o ZIP
        </div>

        <div>
          • Pode colocar as imagens direto no ZIP.
        </div>

        <div>
          • Também pode usar subpastas.
        </div>

        <div>
          • Imagens: PNG, JPG, JPEG e WEBP. Áudios: MP3, WAV, M4A, AAC e OGG.
        </div>

        <div>
          • Sem limite total de itens cadastrados. Você pode enviar novos ZIPs sempre que quiser.
        </div>

        <div>
          • Banner e Vídeo agora possuem bibliotecas separadas.
        </div>

        <div>
          • Você pode substituir uma biblioteca inteira usando um único ZIP.
        </div>
      </div>

    </div>
  );
}
