import json
import subprocess

from fastapi import (
    Depends,
    HTTPException,
    Response,
)

from pydantic import (
    BaseModel,
    Field,
)


HELPER=(
    "/usr/local/sbin/"
    "atualize-infoserversbot-modelos-helper"
)


class ModeloNovo(BaseModel):
    categoria:str=Field(
        min_length=1,
        max_length=80
    )

    nome:str=Field(
        min_length=1,
        max_length=120
    )

    imagem:str=Field(
        min_length=20
    )


class ModeloAtualizar(BaseModel):
    nome:str|None=Field(
        default=None,
        max_length=120
    )

    ativo:bool|None=None


class ModeloImagem(BaseModel):
    imagem:str=Field(
        min_length=20
    )


def install(a):

    def executar(
        comando,
        dados=None,
        timeout=90
    ):

        try:

            proc=subprocess.run(
                [
                    "/usr/bin/sudo",
                    "-n",
                    HELPER,
                    comando,
                ],
                input=json.dumps(
                    dados or {},
                    ensure_ascii=False
                ),
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=timeout,
            )

        except subprocess.TimeoutExpired:
            raise HTTPException(
                504,
                "Tempo limite no gerenciador de modelos."
            )

        except OSError:
            raise HTTPException(
                503,
                "Gerenciador de modelos indisponível."
            )

        linhas=(
            proc.stdout
            or ""
        ).strip().splitlines()

        resposta=None

        for linha in reversed(linhas):

            try:
                obj=json.loads(linha)
            except Exception:
                continue

            if isinstance(obj,dict):
                resposta=obj
                break

        if (
            proc.returncode != 0
            or resposta is None
            or resposta.get("ok") is not True
        ):

            print(
                "[MODELOS_HELPER_ERRO]"
                f" comando={comando!r}"
                f" dados={dados!r}"
                f" returncode={proc.returncode}"
                f" stdout={proc.stdout!r}"
                f" stderr={proc.stderr!r}",
                flush=True,
            )

            detalhe=(
                resposta.get("error")
                if isinstance(
                    resposta,
                    dict
                )
                else None
            )

            raise HTTPException(
                400,
                detalhe
                or
                "Operação de modelos não concluída."
            )

        return resposta


    def executar_imagem(
        categoria,
        modelo_id
    ):

        try:

            proc=subprocess.run(
                [
                    "/usr/bin/sudo",
                    "-n",
                    HELPER,
                    "image",
                ],
                input=json.dumps({
                    "categoria":
                        categoria,

                    "id":
                        modelo_id,
                }).encode("utf-8"),
                capture_output=True,
                timeout=45,
            )

        except subprocess.TimeoutExpired:
            raise HTTPException(
                504,
                "Tempo limite ao carregar imagem."
            )

        if (
            proc.returncode != 0
            or not proc.stdout
        ):
            raise HTTPException(
                404,
                "Imagem não encontrada."
            )

        raw=proc.stdout

        if raw.startswith(
            b"\x89PNG"
        ):
            tipo="image/png"

        elif raw.startswith(
            b"\xff\xd8\xff"
        ):
            tipo="image/jpeg"

        elif (
            len(raw)>=12
            and raw[:4]==b"RIFF"
            and raw[8:12]==b"WEBP"
        ):
            tipo="image/webp"

        else:
            tipo="application/octet-stream"

        return Response(
            content=raw,
            media_type=tipo,
            headers={
                "Cache-Control":
                    "private, max-age=60"
            }
        )


    @a.app.get(
        "/admin/infoserversbot/modelos"
    )
    def modelos_listar(
        u=Depends(a.admin)
    ):

        return executar(
            "list"
        )


    @a.app.get(
        "/admin/infoserversbot/modelos/"
        "{categoria}/{modelo_id}/imagem"
    )
    def modelos_imagem(
        categoria:str,
        modelo_id:int,
        u=Depends(a.admin)
    ):

        return executar_imagem(
            categoria,
            modelo_id
        )


    @a.app.post(
        "/admin/infoserversbot/modelos"
    )
    def modelos_adicionar(
        v:ModeloNovo,
        u=Depends(a.admin)
    ):

        resposta=executar(
            "add",
            v.model_dump()
        )

        avisos={
            "capas_futebol":(
                "🖼️ Novas capas de futebol disponíveis",
                "Novas capas foram adicionadas ao Gerador de Conteúdos."
            ),
            "capas_ufc":(
                "🥊 Novas capas de UFC disponíveis",
                "Novas capas de UFC foram adicionadas ao Gerador de Conteúdos."
            ),
            "capas_video_futebol":(
                "🎬 Novas capas de vídeo de futebol",
                "Novas capas para vídeos de futebol estão disponíveis."
            ),
            "capas_video_ufc":(
                "🎬 Novas capas de vídeo de UFC",
                "Novas capas para vídeos de UFC estão disponíveis."
            ),
            "banners_futebol_rivalidade":(
                "🆚 Novos layouts Rivalidade",
                "Novos layouts Rivalidade de futebol foram adicionados."
            ),
            "banners_futebol_mix5":(
                "🧩 Novos layouts Mix 5",
                "Novos layouts Mix 5 de futebol foram adicionados."
            ),
            "banners_ufc_rivalidade":(
                "🥊 Novos layouts Rivalidade UFC",
                "Novos layouts Rivalidade de UFC foram adicionados."
            ),
            "banners_ufc_mix5":(
                "🥊 Novos layouts Mix 5 UFC",
                "Novos layouts Mix 5 de UFC foram adicionados."
            ),
        }

        aviso=avisos.get(v.categoria)

        if aviso:
            try:
                a.create_product_announcement(
                    aviso[0],
                    aviso[1],
                    "model_new",
                    v.categoria
                )
            except Exception as exc:
                print(
                    "[AVISO_MODELO_ERRO]"
                    f" categoria={v.categoria!r}"
                    f" erro={exc!r}",
                    flush=True,
                )

        return resposta


    @a.app.post(
        "/admin/infoserversbot/modelos/"
        "{categoria}/{modelo_id}"
    )
    def modelos_atualizar(
        categoria:str,
        modelo_id:int,
        v:ModeloAtualizar,
        u=Depends(a.admin)
    ):

        dados={
            "categoria":
                categoria,

            "id":
                modelo_id,
        }

        if v.nome is not None:
            dados["nome"]=v.nome

        if v.ativo is not None:
            dados["ativo"]=v.ativo

        return executar(
            "update",
            dados
        )


    @a.app.post(
        "/admin/infoserversbot/modelos/"
        "{categoria}/{modelo_id}/substituir"
    )
    def modelos_substituir(
        categoria:str,
        modelo_id:int,
        v:ModeloImagem,
        u=Depends(a.admin)
    ):

        return executar(
            "replace",
            {
                "categoria":
                    categoria,

                "id":
                    modelo_id,

                "imagem":
                    v.imagem,
            }
        )


    @a.app.post(
        "/admin/infoserversbot/modelos/"
        "{categoria}/{modelo_id}/excluir"
    )
    def modelos_excluir(
        categoria:str,
        modelo_id:int,
        u=Depends(a.admin)
    ):

        return executar(
            "delete",
            {
                "categoria":
                    categoria,

                "id":
                    modelo_id,
            }
        )
