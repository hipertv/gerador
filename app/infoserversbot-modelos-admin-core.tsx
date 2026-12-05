"use client";

import {
  useEffect,
  useMemo,
  useState
} from "react";

import {
  Button
} from "@/components/ui/button";

import {
  Input
} from "@/components/ui/input";

import {
  toast
} from "sonner";


type ApiCall = (
  path:string,
  method?:string,
  body?:unknown
) => Promise<any>;


type Categoria = {
  chave:string;
  nome:string;
  quantidade:number;
  ativos:number;
};


type Modelo = {
  id:number;
  numero?:number;
  nome:string;
  categoria:string;
  arquivo:string;
  ativo:boolean;
  compartilhado:boolean;
  existe:boolean;
};


function arquivoBase64(
  file:File
):Promise<string>{

  return new Promise(
    (resolve,reject)=>{

      const reader=
        new FileReader();

      reader.onload=()=>{

        resolve(
          String(
            reader.result || ""
          )
        );

      };

      reader.onerror=()=>
        reject(
          new Error(
            "Não foi possível ler a imagem."
          )
        );

      reader.readAsDataURL(
        file
      );

    }
  );
}


export default function InfoServersBotModelosAdmin({
  call
}:{
  call:ApiCall
}){

  const [dados,setDados]=
    useState<any>({
      categorias:[],
      modelos:{}
    });

  const [categoria,setCategoria]=
    useState("");

  const [busca,setBusca]=
    useState("");

  const [busy,setBusy]=
    useState("");

  const [versao,setVersao]=
    useState(Date.now());

  const [selecionados,setSelecionados]=
    useState<string[]>([]);


  async function carregar(){

    try{

      const r=await call(
        "/admin/infoserversbot/modelos"
      );

      setDados(r);

      setCategoria(
        atual=>{
          if(atual){
            return atual;
          }

          const preferida=
            r?.categorias?.find(
              (c:any)=>
                c.chave===
                "banners_futebol_rivalidade"
            );

          return (
            preferida?.chave
            || r?.categorias?.[0]?.chave
            || ""
          );
        }
      );

      setVersao(
        Date.now()
      );

    }catch(e:any){

      toast.error(
        e?.message
        || "Falha ao carregar modelos."
      );

    }

  }


  useEffect(()=>{

    carregar();

  },[]);


  const categorias:Categoria[]=
    dados?.categorias || [];


  const modelos:Modelo[]=
    dados?.modelos?.[categoria]
    || [];


  const filtrados=useMemo(
    ()=>{

      const q=
        busca
        .trim()
        .toLowerCase();

      if(!q){
        return modelos;
      }

      return modelos.filter(
        m=>
          String(m.nome)
          .toLowerCase()
          .includes(q)
          ||
          String(m.arquivo)
          .toLowerCase()
          .includes(q)
          ||
          String(m.id)
          .includes(q)
      );

    },
    [
      modelos,
      busca
    ]
  );


  async function adicionar(){

    const input=
      document.createElement(
        "input"
      );

    input.type="file";

    input.accept=
      "image/png,image/jpeg,image/webp";

    input.onchange=async()=>{

      const file=
        input.files?.[0];

      if(!file){
        return;
      }

      if(
        file.size >
        12*1024*1024
      ){

        toast.error(
          "A imagem deve ter no máximo 12 MB."
        );

        return;
      }

      const nome=
        window.prompt(
          "Nome do novo modelo:",
          file.name.replace(/\.[^.]+$/,"")
        );

      if(!nome?.trim()){
        return;
      }

      setBusy(
        "add"
      );

      try{

        const imagem=
          await arquivoBase64(
            file
          );

        await call(
          "/admin/infoserversbot/modelos",
          "POST",
          {
            categoria,
            nome:nome.trim(),
            imagem
          }
        );

        toast.success(
          "Modelo adicionado."
        );

        await carregar();

      }catch(e:any){

        toast.error(
          e?.message
          || "Falha ao adicionar."
        );

      }finally{

        setBusy("");

      }

    };

    input.click();

  }

  async function renomear(
    modelo:Modelo
  ){

    const nome=
      window.prompt(
        "Novo nome:",
        modelo.nome
      );

    if(
      !nome?.trim()
      ||
      nome.trim()===modelo.nome
    ){
      return;
    }

    setBusy(
      `nome-${modelo.id}`
    );

    try{

      await call(
        "/admin/infoserversbot/modelos/"
        +encodeURIComponent(
          modelo.categoria
        )
        +"/"
        +modelo.id,
        "POST",
        {
          nome:nome.trim()
        }
      );

      toast.success(
        "Nome atualizado."
      );

      await carregar();

    }catch(e:any){

      toast.error(
        e?.message
        || "Falha ao renomear."
      );

    }finally{

      setBusy("");

    }

  }


  async function alterarAtivo(
    modelo:Modelo
  ){

    setBusy(
      `ativo-${modelo.id}`
    );

    try{

      await call(
        "/admin/infoserversbot/modelos/"
        +encodeURIComponent(
          modelo.categoria
        )
        +"/"
        +modelo.id,
        "POST",
        {
          ativo:!modelo.ativo
        }
      );

      toast.success(
        modelo.ativo
        ? "Modelo ocultado."
        : "Modelo ativado."
      );

      await carregar();

    }catch(e:any){

      toast.error(
        e?.message
        || "Falha ao alterar modelo."
      );

    }finally{

      setBusy("");

    }

  }


  function substituir(
    modelo:Modelo
  ){

    const input=
      document.createElement(
        "input"
      );

    input.type="file";

    input.accept=
      "image/png,image/jpeg,image/webp";

    input.onchange=async()=>{

      const file=
        input.files?.[0];

      if(!file){
        return;
      }

      if(
        !window.confirm(
          "Substituir a imagem de "
          +modelo.nome
          +"?"
        )
      ){
        return;
      }

      if(
        file.size >
        12*1024*1024
      ){

        toast.error(
          "A imagem deve ter no máximo 12 MB."
        );

        return;
      }

      setBusy(
        `replace-${modelo.id}`
      );

      try{

        const imagem=
          await arquivoBase64(
            file
          );

        await call(
          "/admin/infoserversbot/modelos/"
          +encodeURIComponent(
            modelo.categoria
          )
          +"/"
          +modelo.id
          +"/substituir",
          "POST",
          {
            imagem
          }
        );

        toast.success(
          "Imagem substituída."
        );

        await carregar();

      }catch(e:any){

        toast.error(
          e?.message
          || "Falha ao substituir imagem."
        );

      }finally{

        setBusy("");

      }

    };

    input.click();

  }


  async function excluir(
    modelo:Modelo
  ){

    let texto=
      "Excluir o modelo "
      +modelo.nome
      +"?\n\n";

    if(
      modelo.compartilhado
    ){

      texto+=
        "Esta imagem também é usada "
        +"em outra categoria. "
        +"A entrada será removida, "
        +"mas o arquivo compartilhado "
        +"será preservado.";

    }else{

      texto+=
        "O modelo será removido "
        +"do catálogo e o arquivo "
        +"de imagem também poderá "
        +"ser apagado.";

    }

    if(
      !window.confirm(
        texto
      )
    ){
      return;
    }

    setBusy(
      `delete-${modelo.id}`
    );

    try{

      await call(
        "/admin/infoserversbot/modelos/"
        +encodeURIComponent(
          modelo.categoria
        )
        +"/"
        +modelo.id
        +"/excluir",
        "POST"
      );

      toast.success(
        "Modelo removido."
      );

      await carregar();

    }catch(e:any){

      toast.error(
        e?.message
        || "Falha ao excluir."
      );

    }finally{

      setBusy("");

    }

  }


  const chaveModelo=(modelo:Modelo)=>
    modelo.categoria+"-"+modelo.id;

  const todosVisiveisSelecionados=
    filtrados.length>0
    && filtrados.every(
      modelo=>
        selecionados.includes(
          chaveModelo(modelo)
        )
    );

  function alternarSelecionado(
    modelo:Modelo
  ){
    const chave=chaveModelo(modelo);

    setSelecionados(
      atual=>
        atual.includes(chave)
        ? atual.filter(x=>x!==chave)
        : [...atual,chave]
    );
  }

  function selecionarTodosVisiveis(){
    const chaves=
      filtrados.map(chaveModelo);

    setSelecionados(
      atual=>{
        if(
          chaves.length>0
          && chaves.every(
            chave=>atual.includes(chave)
          )
        ){
          return atual.filter(
            chave=>!chaves.includes(chave)
          );
        }

        return Array.from(
          new Set([
            ...atual,
            ...chaves
          ])
        );
      }
    );
  }

  async function excluirSelecionados(){

    const escolhidos=
      modelos.filter(
        modelo=>
          selecionados.includes(
            chaveModelo(modelo)
          )
      );

    if(!escolhidos.length){
      toast.error(
        "Selecione pelo menos um modelo."
      );
      return;
    }

    const ok=window.confirm(
      "Excluir "
      +escolhidos.length
      +" item"
      +(escolhidos.length===1 ? "" : "s")
      +" selecionado"
      +(escolhidos.length===1 ? "" : "s")
      +"?\n\n"
      +"Nada será excluído antes desta confirmação."
    );

    if(!ok){
      return;
    }

    setBusy("delete-selected");

    let removidos=0;
    const erros:string[]=[];

    try{

      for(const modelo of escolhidos){

        try{

          await call(
            "/admin/infoserversbot/modelos/"
            +encodeURIComponent(
              modelo.categoria
            )
            +"/"
            +modelo.id
            +"/excluir",
            "POST"
          );

          removidos++;

        }catch(e:any){

          erros.push(
            modelo.nome
            +": "
            +(e?.message || "erro")
          );

        }

      }

      if(removidos){
        toast.success(
          removidos
          +" item"
          +(removidos===1 ? "" : "s")
          +" removido"
          +(removidos===1 ? "" : "s")
          +"."
        );
      }

      if(erros.length){
        toast.error(
          erros.length
          +" item"
          +(erros.length===1 ? "" : "s")
          +" não puderam ser excluídos."
        );
      }

      setSelecionados([]);
      await carregar();

    }finally{

      setBusy("");

    }

  }


  const atual=
    categorias.find(
      c=>c.chave===categoria
    );


  return (

    <div className="isb-model-manager">

      <section className="isb-model-hero">

        <div>

          <span>
            BIBLIOTECA DE CONTEÚDO
          </span>

          <h3>
            Modelos e Capas
          </h3>

          <p>
            Gerencie as imagens utilizadas
            pelo INFOSERVERSBOT.
          </p>

        </div>

        <Button
          disabled={
            !categoria
            ||
            !!busy
          }
          onClick={adicionar}
        >
          {busy==="add"
            ? "Enviando..."
            : "+ Adicionar modelo"}
        </Button>

      </section>


      <section className="isb-category-grid">

        {categorias.map(
          c=>

            <button
              key={c.chave}
              className={
                categoria===c.chave
                ? "active"
                : ""
              }
              onClick={()=>{
                setCategoria(
                  c.chave
                );

                setBusca("");
                setSelecionados([]);
              }}
            >

              <strong>
                {c.nome}
              </strong>

              <span>
                {c.quantidade}
                {" "}
                modelo
                {c.quantidade===1
                  ? ""
                  : "s"}
              </span>

              <small>
                {c.ativos}
                {" "}
                ativo
                {c.ativos===1
                  ? ""
                  : "s"}
              </small>

            </button>

        )}

      </section>


      <section className="isb-model-toolbar">

        <div>

          <strong>
            {atual?.nome
              || "Categoria"}
          </strong>

          <span>
            {modelos.length}
            {" "}
            modelo
            {modelos.length===1
              ? ""
              : "s"}
          </span>

        </div>

        <Button
          variant="outline"
          disabled={
            !!busy
            || filtrados.length===0
          }
          onClick={selecionarTodosVisiveis}
        >
          {todosVisiveisSelecionados
            ? "☑ Desmarcar visíveis"
            : "☐ Selecionar visíveis"}
        </Button>

        <Input
          value={busca}
          onChange={
            e=>
              setBusca(
                e.target.value
              )
          }
          placeholder="Buscar modelo..."
        />

        <Button
          variant="outline"
          disabled={!!busy}
          onClick={carregar}
        >
          ↻ Atualizar
        </Button>

      </section>


      {filtrados.length===0
        ? (

          <div className="isb-empty-models">

            <div>
              🖼️
            </div>

            <h4>
              Nenhum modelo encontrado
            </h4>

            <p>
              Adicione a primeira imagem
              desta categoria.
            </p>

            <Button
              disabled={
                !categoria
                ||
                !!busy
              }
              onClick={adicionar}
            >
              + Adicionar modelo
            </Button>

          </div>

        )
        : (

          <div className="isb-model-grid">

            {filtrados.map(
              modelo=>

                <article
                  key={
                    modelo.categoria
                    +"-"
                    +modelo.id
                  }
                  className={
                    "isb-model-card "
                    +(
                      modelo.ativo
                      ? ""
                      : "disabled"
                    )
                  }
                >

                  <div className="isb-model-preview">

                    <label
                      style={{
                        position:"absolute",
                        top:10,
                        left:10,
                        zIndex:5,
                        display:"flex",
                        alignItems:"center",
                        gap:6,
                        background:"rgba(0,0,0,.72)",
                        color:"#fff",
                        padding:"7px 9px",
                        borderRadius:8,
                        cursor:"pointer"
                      }}
                      onClick={
                        e=>e.stopPropagation()
                      }
                    >
                      <input
                        type="checkbox"
                        checked={
                          selecionados.includes(
                            chaveModelo(modelo)
                          )
                        }
                        disabled={!!busy}
                        onChange={()=>
                          alternarSelecionado(
                            modelo
                          )
                        }
                      />
                      Selecionar
                    </label>

                    {modelo.existe
                      ? (

                        <img
                          src={
                            "/api/admin/"
                            +"infoserversbot/"
                            +"modelos/"
                            +encodeURIComponent(
                              modelo.categoria
                            )
                            +"/"
                            +modelo.id
                            +"/imagem?v="
                            +versao
                          }
                          alt={
                            modelo.nome
                          }
                          loading="lazy"
                        />

                      )
                      : (

                        <div className="isb-model-missing">
                          Imagem não encontrada
                        </div>

                      )
                    }

                    <div className="isb-model-badges">

                      <span
                        className={
                          modelo.ativo
                          ? "on"
                          : "off"
                        }
                      >
                        {modelo.ativo
                          ? "ATIVO"
                          : "OCULTO"}
                      </span>

                      {modelo.compartilhado
                        &&

                        <span className="shared">
                          COMPARTILHADO
                        </span>
                      }

                    </div>

                  </div>


                  <div className="isb-model-body">

                    <div className="isb-model-title">

                      <div>

                        <strong>
                          {modelo.nome}
                        </strong>

                        <small>
                          #{modelo.id}
                          {" · "}
                          {modelo.arquivo}
                        </small>

                      </div>

                    </div>


                    <div className="isb-model-actions">

                      <Button
                        size="sm"
                        variant="outline"
                        disabled={!!busy}
                        onClick={()=>
                          renomear(
                            modelo
                          )
                        }
                      >
                        ✏️ Renomear
                      </Button>

                      <Button
                        size="sm"
                        variant="outline"
                        disabled={!!busy}
                        onClick={()=>
                          substituir(
                            modelo
                          )
                        }
                      >
                        🔄 Substituir
                      </Button>

                      <Button
                        size="sm"
                        variant="outline"
                        disabled={!!busy}
                        onClick={()=>
                          alterarAtivo(
                            modelo
                          )
                        }
                      >
                        {modelo.ativo
                          ? "🙈 Ocultar"
                          : "👁️ Ativar"}
                      </Button>

                      <Button
                        size="sm"
                        variant="outline"
                        disabled={!!busy}
                        onClick={()=>
                          excluir(
                            modelo
                          )
                        }
                      >
                        🗑️ Excluir
                      </Button>

                    </div>

                  </div>

                </article>

            )}

          </div>

        )
      }

      {selecionados.length>0 && (
        <section
          style={{
            position:"sticky",
            bottom:12,
            zIndex:20,
            marginTop:20,
            padding:14,
            border:"1px solid rgba(239,68,68,.35)",
            borderRadius:14,
            background:"var(--background, white)",
            boxShadow:"0 8px 30px rgba(0,0,0,.16)",
            display:"flex",
            alignItems:"center",
            justifyContent:"space-between",
            gap:12,
            flexWrap:"wrap"
          }}
        >
          <strong>
            {selecionados.length}
            {" "}
            selecionado
            {selecionados.length===1 ? "" : "s"}
          </strong>

          <div
            style={{
              display:"flex",
              gap:8,
              flexWrap:"wrap"
            }}
          >
            <Button
              variant="outline"
              disabled={!!busy}
              onClick={()=>
                setSelecionados([])
              }
            >
              Desmarcar
            </Button>

            <Button
              disabled={!!busy}
              onClick={excluirSelecionados}
            >
              {busy==="delete-selected"
                ? "Excluindo..."
                : "🗑️ Excluir selecionados ("+selecionados.length+")"}
            </Button>
          </div>
        </section>
      )}

    </div>

  );
}
