import json
import subprocess

from fastapi import Depends, HTTPException


HELPER = (
    "/usr/local/sbin/"
    "atualize-infoserversbot-admin-helper"
)


def install(a):

    def executar(comando, timeout=45):

        try:
            proc = subprocess.run(
                [
                    "/usr/bin/sudo",
                    "-n",
                    HELPER,
                    comando,
                ],
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=timeout,
            )

        except OSError:
            raise HTTPException(
                503,
                "Módulo INFOSERVERSBOT indisponível."
            )

        except subprocess.TimeoutExpired:
            raise HTTPException(
                504,
                "Tempo limite no INFOSERVERSBOT."
            )

        resposta = None

        for linha in (
            proc.stdout or ""
        ).strip().splitlines()[::-1]:

            linha = linha.strip()

            if not linha:
                continue

            try:
                candidato = json.loads(linha)
            except Exception:
                continue

            if isinstance(candidato, dict):
                resposta = candidato
                break

        if resposta is None:

            if proc.returncode != 0:
                raise HTTPException(
                    400,
                    "O helper do INFOSERVERSBOT "
                    "não concluiu a operação."
                )

            raise HTTPException(
                502,
                "O helper do INFOSERVERSBOT "
                "não retornou uma resposta válida."
            )

        if proc.returncode != 0:
            raise HTTPException(
                400,
                resposta.get(
                    "error",
                    "Operação não concluída."
                )
            )

        if resposta.get("ok") is not True:
            raise HTTPException(
                400,
                resposta.get(
                    "error",
                    "Operação não concluída."
                )
            )

        return resposta


    @a.app.get(
        "/admin/infoserversbot"
    )
    def infoserversbot_status(
        u=Depends(a.admin)
    ):
        return executar("status")


    @a.app.post(
        "/admin/infoserversbot/restart/{target}"
    )
    def infoserversbot_restart(
        target: str,
        u=Depends(a.admin)
    ):

        permitido = {
            "bot",
            "webhook",
            "checkout",
            "all",
        }

        if target not in permitido:
            raise HTTPException(
                400,
                "Serviço inválido."
            )

        return executar(
            "restart-" + target
        )


    @a.app.get(
        "/admin/infoserversbot/menus"
    )
    def infoserversbot_menus(
        u=Depends(a.admin)
    ):
        return executar("menus")


    @a.app.post(
        "/admin/infoserversbot/menus/{chave}/{valor}"
    )
    def infoserversbot_menu_set(
        chave: str,
        valor: int,
        u=Depends(a.admin)
    ):

        permitido = {
            "status",
            "servidores",
            "logo",
            "audio",
            "envios",
            "assinatura",
            "suporte",
            "compartilhar",
            "jogos_status",
            "ufc",
        }

        if valor not in {0, 1}:
            raise HTTPException(
                400,
                "Valor inválido."
            )

        if chave not in permitido:
            raise HTTPException(
                400,
                "Menu inválido."
            )

        return executar(
            f"menu-set:{chave}:{valor}"
        )
