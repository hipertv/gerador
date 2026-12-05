"use client";

import {
  useEffect,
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


type R = Record<string, any>;


function tamanho(n: number) {

  if (n >= 1024 * 1024) {
    return (
      (n / 1024 / 1024).toFixed(1)
      + " MB"
    );
  }

  if (n >= 1024) {
    return (
      (n / 1024).toFixed(1)
      + " KB"
    );
  }

  return n + " B";
}


export default function RemoteMediaAdmin({
  call
}: {
  call: (
    p: string,
    m?: string,
    b?: any
  ) => Promise<any>
}) {

  const [
    data,
    setData
  ] = useState<R>({});

  const [
    remotos,
    setRemotos
  ] = useState<R[]>([]);

  const [
    busy,
    setBusy
  ] = useState(false);

  const [
    sending,
    setSending
  ] = useState("");

  async function remoteCall(
    path: string,
    method = "GET",
    body?: any
  ) {

    const resposta = await fetch(
      "/api" + path,
      {
        method,
        credentials: "include",
        headers: {
          "Content-Type":
            "application/json"
        },
        body:
          body === undefined
            ? undefined
            : JSON.stringify(body)
      }
    );

    const texto =
      await resposta.text();

    let dados: any = {};

    try {

      dados = texto
        ? JSON.parse(texto)
        : {};

    } catch {

      throw new Error(
        "A API retornou uma resposta invalida. "
        + "HTTP "
        + resposta.status
      );
    }

    if (!resposta.ok) {

      throw new Error(
        dados.detail
        || dados.erro
        || "Falha na operacao remota."
      );
    }

    return dados;
  }


  const [
    form,
    setForm
  ] = useState<R>({
    host: "",
    porta: 22,
    usuario: "root",
    senha: "",
    pasta_destino:
      "/home/videos/informativos/"
  });


  async function carregar() {

    const resposta = await remoteCall(
      "/admin/remote-media"
    );

    setData(
      resposta
    );

    setForm(
      antigo => ({
        ...antigo,
        ...resposta.config,
        senha: ""
      })
    );
  }


  useEffect(() => {

    carregar().catch(
      erro => toast.error(
        erro.message
      )
    );

  }, []);


  async function executar(
    funcao: () => Promise<void>
  ) {

    setBusy(
      true
    );

    try {

      await funcao();

    } catch (erro) {

      toast.error(
        (erro as Error).message
      );

    } finally {

      setBusy(
        false
      );
    }
  }


  function configuracao() {

    return {
      host: form.host,
      porta: Number(
        form.porta || 22
      ),
      usuario: form.usuario,
      senha: form.senha || "",
      pasta_destino:
        form.pasta_destino
    };
  }


  return (
    <div className="ws-two">

      <section className="panel ws-projects">

        <h3>
          Servidor remoto dos Informativos
        </h3>

        <p>
          Troque a máquina sem editar arquivos
          pelo terminal. O novo destino é criado,
          testado e validado antes de salvar.
        </p>


        <label>
          IP / Host

          <Input
            value={form.host || ""}
            onChange={e =>
              setForm({
                ...form,
                host: e.target.value
              })
            }
          />
        </label>


        <label>
          Porta

          <Input
            type="number"
            min="1"
            max="65535"
            value={form.porta || 22}
            onChange={e =>
              setForm({
                ...form,
                porta: e.target.value
              })
            }
          />
        </label>


        <label>
          Usuário

          <Input
            value={form.usuario || ""}
            onChange={e =>
              setForm({
                ...form,
                usuario: e.target.value
              })
            }
          />
        </label>


        <label>
          Senha

          <Input
            type="password"
            autoComplete="new-password"
            value={form.senha || ""}
            onChange={e =>
              setForm({
                ...form,
                senha: e.target.value
              })
            }
            placeholder={
              data.config?.senha_configurada
                ? "Configurada · em branco mantém a atual"
                : "Informe a senha"
            }
          />
        </label>


        <label>
          Pasta destino

          <Input
            value={
              form.pasta_destino || ""
            }
            onChange={e =>
              setForm({
                ...form,
                pasta_destino:
                  e.target.value
              })
            }
          />
        </label>


        <div className="ws-scenes">

          <Button
            variant="outline"
            disabled={busy}
            onClick={() =>
              executar(
                async () => {

                  await remoteCall(
                    "/admin/remote-media/test",
                    "POST",
                    configuracao()
                  );

                  toast.success(
                    "SSH, SFTP, pasta e gravação: OK."
                  );
                }
              )
            }
          >
            Testar conexão
          </Button>


          <Button
            disabled={busy}
            onClick={() =>
              executar(
                async () => {

                  await remoteCall(
                    "/admin/remote-media/save",
                    "POST",
                    configuracao()
                  );

                  setForm({
                    ...form,
                    senha: ""
                  });

                  await carregar();

                  toast.success(
                    "Novo servidor salvo e validado."
                  );
                }
              )
            }
          >
            Salvar e usar servidor
          </Button>

        </div>


        <p>
          <b>Servidor atual:</b>{" "}
          {data.config?.usuario || "—"}
          @
          {data.config?.host || "—"}
          :
          {data.config?.porta || "—"}
          {" · "}
          {data.config?.pasta_destino || "—"}
        </p>


        <p className="muted">
          Esta tela NÃO altera IDs e NÃO
          reinicia canais do XUI.
        </p>

      </section>


      <section className="panel ws-projects">

        <h3>
          Arquivos no servidor remoto
        </h3>

        <Button
          variant="outline"
          disabled={busy}
          onClick={() =>
            executar(
              async () => {

                const resposta = await remoteCall(
                  "/admin/remote-media/remote-files"
                );

                setRemotos(
                  resposta.arquivos_remotos
                  || []
                );
              }
            )
          }
        >
          Atualizar lista remota
        </Button>


        {
          remotos.length
          ? remotos.map(
              (arquivo: R) => (

                <div key={arquivo.name}>

                  <b>
                    {arquivo.name}
                  </b>

                  <small>
                    {tamanho(arquivo.size)}
                    {" · "}
                    {
                      new Date(
                        arquivo.mtime * 1000
                      ).toLocaleString(
                        "pt-BR"
                      )
                    }
                  </small>

                </div>

              )
            )
          : (
              <p className="muted">
                Clique em Atualizar lista
                remota para consultar o destino.
              </p>
            )
        }

      </section>


      <section
        className="panel ws-projects"
        style={{
          gridColumn: "1 / -1"
        }}
      >

        <h3>
          Enviar arquivos gerados
        </h3>

        <p>
          Arquivos existentes do Informativos.
          O envio cria primeiro um arquivo .novo,
          confere o tamanho e só então substitui
          o arquivo remoto. O arquivo local é
          preservado.
        </p>


        <Button
          variant="outline"
          disabled={busy}
          onClick={() =>
            executar(
              carregar
            )
          }
        >
          Atualizar arquivos locais
        </Button>


        <div className="ops-table-wrap">

          <table>

            <thead>
              <tr>
                <th>Arquivo</th>
                <th>Tamanho</th>
                <th>Modificado</th>
                <th></th>
              </tr>
            </thead>

            <tbody>

              {
                (
                  data.arquivos_locais
                  || []
                ).map(
                  (arquivo: R) => (

                    <tr key={arquivo.path}>

                      <td>

                        <b>
                          {arquivo.name}
                        </b>

                        <small>
                          {arquivo.path}
                        </small>

                      </td>

                      <td>
                        {tamanho(
                          arquivo.size
                        )}
                      </td>

                      <td>
                        {
                          new Date(
                            arquivo.mtime
                            * 1000
                          ).toLocaleString(
                            "pt-BR"
                          )
                        }
                      </td>

                      <td>

                        <Button
                          disabled={
                            !!sending
                          }
                          onClick={
                            async () => {

                              setSending(
                                arquivo.path
                              );

                              try {

                                const resposta =
                                  await remoteCall(
                                    "/admin/remote-media/send",
                                    "POST",
                                    {
                                      arquivo:
                                        arquivo.path
                                    }
                                  );

                                toast.success(
                                  "Enviado: "
                                  + resposta.arquivo
                                );


                                const lista =
                                  await call(
                                    "/admin/remote-media/remote-files"
                                  );

                                setRemotos(
                                  lista.arquivos_remotos
                                  || []
                                );

                              } catch (erro) {

                                toast.error(
                                  (
                                    erro as Error
                                  ).message
                                );

                              } finally {

                                setSending(
                                  ""
                                );
                              }
                            }
                          }
                        >
                          {
                            sending
                            === arquivo.path
                              ? "Enviando..."
                              : "Enviar remoto"
                          }
                        </Button>

                      </td>

                    </tr>

                  )
                )
              }

            </tbody>

          </table>

        </div>

      </section>

    </div>
  );
}
