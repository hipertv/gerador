import json
import subprocess

from fastapi import (
    Depends,
    HTTPException,
)

from pydantic import (
    BaseModel,
    Field,
)


HELPER = (
    "/usr/local/sbin/"
    "atualize-infoserversbot-modelos-bulk-helper"
)


class ImportarZip(BaseModel):

    categoria: str = Field(
        min_length=1,
        max_length=50
    )

    zip_base64: str = Field(
        min_length=10
    )

    substituir: bool = False


class ApagarCategoria(BaseModel):

    categoria: str = Field(
        min_length=1,
        max_length=50
    )

    confirmacao: str = Field(
        min_length=1,
        max_length=20
    )


def install(a):

    def executar(
        comando,
        dados=None,
        timeout=240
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
                capture_output=True,
                timeout=timeout,
            )

        except subprocess.TimeoutExpired:

            raise HTTPException(
                504,
                "Tempo limite na operação em massa."
            )

        except Exception:

            raise HTTPException(
                503,
                "Gerenciador em massa indisponível."
            )

        linhas=(
            proc.stdout
            or ""
        ).strip().splitlines()

        if not linhas:

            raise HTTPException(
                502,
                (
                    proc.stderr
                    or
                    "Helper sem resposta."
                )[-1000:]
            )

        try:

            resposta=json.loads(
                linhas[-1]
            )

        except Exception:

            raise HTTPException(
                502,
                "Resposta inválida do helper."
            )

        if (
            proc.returncode != 0
            or
            not resposta.get(
                "ok",
                False
            )
        ):

            raise HTTPException(
                400,
                resposta.get(
                    "erro",
                    "Operação não concluída."
                )
            )

        return resposta


    @a.app.get(
        "/admin/infoserversbot/modelos/bulk/status"
    )
    def bulk_status(
        u=Depends(a.admin)
    ):

        return executar(
            "status"
        )


    @a.app.post(
        "/admin/infoserversbot/modelos/bulk/import"
    )
    def bulk_import(
        v: ImportarZip,
        u=Depends(a.admin)
    ):

        if len(
            v.zip_base64
        ) > (
            55 * 1024 * 1024
        ):

            raise HTTPException(
                413,
                "ZIP grande demais."
            )

        resposta=executar(
            "import-zip",
            {
                "categoria":
                    v.categoria,

                "zip_base64":
                    v.zip_base64,

                "substituir":
                    v.substituir,
            },
            300
        )

        quantidade=int(resposta.get("adicionados",0) or 0)

        avisos={
            "capas_futebol":(
                "🖼️ Novas capas de futebol disponíveis",
                f"Foram adicionadas {quantidade} novas capas de futebol."
                if quantidade != 1 else
                "Foi adicionada 1 nova capa de futebol."
            ),
            "capas_ufc":(
                "🥊 Novas capas de UFC disponíveis",
                f"Foram adicionadas {quantidade} novas capas de UFC."
                if quantidade != 1 else
                "Foi adicionada 1 nova capa de UFC."
            ),
            "capas_video_futebol":(
                "🎬 Novas capas de vídeo de futebol",
                f"Foram adicionadas {quantidade} novas capas para vídeos de futebol."
                if quantidade != 1 else
                "Foi adicionada 1 nova capa para vídeos de futebol."
            ),
            "capas_video_ufc":(
                "🎬 Novas capas de vídeo de UFC",
                f"Foram adicionadas {quantidade} novas capas para vídeos de UFC."
                if quantidade != 1 else
                "Foi adicionada 1 nova capa para vídeos de UFC."
            ),
            "banners_futebol_rivalidade":(
                "🆚 Novos layouts Rivalidade",
                f"Foram adicionados {quantidade} novos layouts Rivalidade de futebol."
                if quantidade != 1 else
                "Foi adicionado 1 novo layout Rivalidade de futebol."
            ),
            "banners_futebol_mix5":(
                "🧩 Novos layouts Mix 5",
                f"Foram adicionados {quantidade} novos layouts Mix 5 de futebol."
                if quantidade != 1 else
                "Foi adicionado 1 novo layout Mix 5 de futebol."
            ),
            "banners_ufc_rivalidade":(
                "🥊 Novos layouts Rivalidade UFC",
                f"Foram adicionados {quantidade} novos layouts Rivalidade de UFC."
                if quantidade != 1 else
                "Foi adicionado 1 novo layout Rivalidade de UFC."
            ),
            "banners_ufc_mix5":(
                "🥊 Novos layouts Mix 5 UFC",
                f"Foram adicionados {quantidade} novos layouts Mix 5 de UFC."
                if quantidade != 1 else
                "Foi adicionado 1 novo layout Mix 5 de UFC."
            ),
        }

        aviso=avisos.get(v.categoria)

        if aviso:
            try:
                a.create_product_announcement(
                    aviso[0],
                    aviso[1],
                    "model_batch",
                    v.categoria
                )
            except Exception as exc:
                print(
                    "[AVISO_LOTE_ERRO]"
                    f" categoria={v.categoria!r}"
                    f" erro={exc!r}",
                    flush=True,
                )

        return resposta


    @a.app.post(
        "/admin/infoserversbot/modelos/bulk/delete-all"
    )
    def bulk_delete_all(
        v: ApagarCategoria,
        u=Depends(a.admin)
    ):

        return executar(
            "delete-all",
            {
                "categoria":
                    v.categoria,

                "confirmacao":
                    v.confirmacao,
            },
            180
        )
