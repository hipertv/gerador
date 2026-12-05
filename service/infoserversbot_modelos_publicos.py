import hashlib
import hmac
import os
import time
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse


BASE = Path("/opt/infoserversbot/conteudos").resolve()

SECRET_FILE = Path(
    "/opt/infoserversbot/config/modelos_publicos.secret"
)


def _secret():

    if (
        not SECRET_FILE.exists()
        or not SECRET_FILE.read_text().strip()
    ):

        SECRET_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        SECRET_FILE.write_text(
            os.urandom(32).hex() + "\n"
        )

    valor = SECRET_FILE.read_text().strip()

    if not valor:
        raise RuntimeError(
            "Secret de modelos temporários vazio."
        )

    return valor


def _assinatura(path, expira):

    msg=f"{path}|{expira}".encode()

    return hmac.new(
        _secret().encode(),
        msg,
        hashlib.sha256
    ).hexdigest()


def assinar(path, segundos=900):

    p=Path(path).resolve()

    if (
        p != BASE
        and BASE not in p.parents
    ):
        raise ValueError(
            "Arquivo fora da pasta permitida."
        )

    if not p.is_file():
        raise ValueError(
            "Arquivo não encontrado."
        )

    rel=str(
        p.relative_to(BASE)
    )

    expira=int(
        time.time()
    ) + segundos

    sig=_assinatura(
        rel,
        expira
    )

    return rel,expira,sig


def install(a):

    @a.app.get(
        "/public/modelo-temp"
    )
    def modelo_temp(
        path:str,
        exp:int,
        sig:str
    ):

        if exp < int(time.time()):
            raise HTTPException(
                410,
                "Link expirado."
            )

        esperado=_assinatura(
            path,
            exp
        )

        if not hmac.compare_digest(
            esperado,
            sig
        ):
            raise HTTPException(
                403,
                "Assinatura inválida."
            )

        p=(BASE / path).resolve()

        if (
            p != BASE
            and BASE not in p.parents
        ):
            raise HTTPException(
                403,
                "Caminho inválido."
            )

        if not p.is_file():
            raise HTTPException(
                404,
                "Arquivo não encontrado."
            )

        return FileResponse(
            p,
            headers={
                "Cache-Control":
                    "private, max-age=300"
            }
        )


    @a.app.get(
        "/public/badge-temp"
    )
    def badge_temp(
        team_id:int,
        exp:int,
        sig:str
    ):

        if exp < int(time.time()):
            raise HTTPException(
                410,
                "Link expirado."
            )

        if team_id <= 0:
            raise HTTPException(
                400,
                "Time inválido."
            )

        badge_base=Path(
            "/var/lib/xui-gestor-teste/media/badge-cache"
        ).resolve()

        identificador=f"badge:{team_id}"

        esperado=hmac.new(
            _secret().encode(),
            f"{identificador}|{exp}".encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            esperado,
            sig
        ):
            raise HTTPException(
                403,
                "Assinatura inválida."
            )

        p=(
            badge_base /
            f"{team_id}.png"
        ).resolve()

        if (
            p != badge_base
            and badge_base not in p.parents
        ):
            raise HTTPException(
                403,
                "Caminho inválido."
            )

        if not p.is_file():
            raise HTTPException(
                404,
                "Escudo não encontrado."
            )

        return FileResponse(
            p,
            media_type="image/png",
            headers={
                "Cache-Control":
                    "private, max-age=300"
            }
        )
