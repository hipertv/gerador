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
    "atualize-bot-admin-helper"
)


class BotAction(BaseModel):

    action: str = Field(
        min_length=1,
        max_length=40
    )


def install(a):

    def executar(
        comando,
        dados=None,
        timeout=60
    ):

        try:

            proc = subprocess.run(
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

        except OSError:
            raise HTTPException(503, "Integração indisponível. Verifique a instalação do helper na VPS.")

        except subprocess.TimeoutExpired:

            raise HTTPException(
                504,
                "Tempo limite no módulo do bot."
            )

        linhas = (
            proc.stdout
            or ""
        ).strip().splitlines()

        try:

            resposta = json.loads(
                linhas[-1]
            )

        except Exception:

            detalhe = (
                proc.stderr
                or proc.stdout
                or
                "Resposta inválida do módulo."
            )

            raise HTTPException(
                502,
                "Resposta inválida do helper do bot. Confira os registros na VPS."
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
                "O helper do bot não concluiu a operação. Confira a configuração na VPS."
            )

        return resposta


    @a.app.get(
        "/admin/bot"
    )
    def bot_status(
        u=Depends(a.admin)
    ):

        return executar(
            "status"
        )


    @a.app.post(
        "/admin/bot/action"
    )
    def bot_action(
        v: BotAction,
        u=Depends(a.admin)
    ):

        permitido = {
            "jogos",
            "prejogo",
            "placar",
            "tabela",
            "ufc",
            "status_ufc",
        }

        if v.action not in permitido:

            raise HTTPException(
                400,
                "Ação não permitida."
            )

        return executar(
            "run",
            {
                "action": v.action
            }
        )


    @a.app.post(
        "/admin/bot/restart"
    )
    def bot_restart(
        u=Depends(a.admin)
    ):

        return executar(
            "restart"
        )
