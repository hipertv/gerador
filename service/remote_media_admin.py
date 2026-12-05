"""
Administracao do servidor remoto do projeto Informativos.

Somente ADM.
Nao altera IDs do XUI.
Nao reinicia canais.
"""

import json
import subprocess

from pathlib import Path

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field


HELPER = Path(
    "/opt/informativos/app/"
    "webstream_remoto_admin.py"
)

SYSTEM_PYTHON = "/usr/bin/python3"


class RemoteConfig(BaseModel):

    host: str = Field(
        min_length=1,
        max_length=255
    )

    porta: int = Field(
        default=22,
        ge=1,
        le=65535
    )

    usuario: str = Field(
        min_length=1,
        max_length=128
    )

    senha: str = ""

    pasta_destino: str = Field(
        default="/home/videos/informativos/",
        min_length=2,
        max_length=500
    )


class SendFile(BaseModel):

    arquivo: str = Field(
        min_length=1,
        max_length=2000
    )


def install(a):

    def executar(
        acao,
        dados=None,
        timeout=90
    ):

        if not HELPER.is_file():

            raise HTTPException(
                503,
                "Modulo de envio remoto "
                "nao esta instalado."
            )


        try:

            proc = subprocess.run(
                [
                    "/usr/bin/sudo",
                    "-n",
                    "/usr/local/sbin/webstream-remote-media-helper",
                    acao,
                ],
                input=json.dumps(
                    dados or {},
                    ensure_ascii=False
                ),
                text=True,
                capture_output=True,
                timeout=timeout,
            )

        except OSError:
            raise HTTPException(503, "Integração indisponível. Verifique a instalação do helper na VPS.")

        except subprocess.TimeoutExpired:

            raise HTTPException(
                504,
                "Tempo limite ao acessar "
                "o servidor remoto."
            )


        try:

            linhas = (
                proc.stdout
                or ""
            ).strip().splitlines()

            resposta = json.loads(
                linhas[-1]
            )

        except Exception:

            detalhe = (
                proc.stderr
                or proc.stdout
                or "Falha no modulo remoto."
            )

            raise HTTPException(
                502,
                "Resposta inválida do helper remoto. Confira os registros na VPS."
            )


        if (
            proc.returncode
            or not resposta.get(
                "ok",
                True
            )
        ):

            raise HTTPException(
                400,
                "O helper remoto não concluiu a operação. Confira a configuração na VPS."
            )


        return resposta


    @a.app.get(
        "/admin/remote-media"
    )
    def status(
        u=Depends(
            a.admin
        )
    ):

        return executar(
            "status"
        )


    @a.app.post(
        "/admin/remote-media/test"
    )
    def testar(
        v: RemoteConfig,
        u=Depends(
            a.admin
        )
    ):

        return executar(
            "test",
            v.model_dump(),
            60
        )


    @a.app.post(
        "/admin/remote-media/save"
    )
    def salvar(
        v: RemoteConfig,
        u=Depends(
            a.admin
        )
    ):

        return executar(
            "save",
            v.model_dump(),
            60
        )


    @a.app.post(
        "/admin/remote-media/send"
    )
    def enviar(
        v: SendFile,
        u=Depends(
            a.admin
        )
    ):

        return executar(
            "send",
            v.model_dump(),
            1200
        )


    @a.app.get(
        "/admin/remote-media/remote-files"
    )
    def arquivos_remotos(
        u=Depends(
            a.admin
        )
    ):

        return executar(
            "remote-list",
            {},
            60
        )
