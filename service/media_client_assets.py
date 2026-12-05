import base64
import json
import mimetypes
import re
import urllib.parse
import urllib.request

from pathlib import Path

from fastapi import (
    Depends,
    HTTPException,
    Response,
)

from fastapi.responses import FileResponse

from pydantic import (
    BaseModel,
    Field,
)


CATALOGO=Path(
    "/opt/infoserversbot/conteudos/catalogo_modelos.json"
)

CONTEUDOS=Path(
    "/opt/infoserversbot/conteudos"
)

AUDIO_LIBRARY=(
    CONTEUDOS
    / "audio_biblioteca"
)

AUDIO_LIBRARY.mkdir(
    parents=True,
    exist_ok=True
)


CATEGORIAS_CLIENTE={
    "capas_futebol",
    "banners_futebol_rivalidade",
    "banners_futebol_mix5",
    "capas_ufc",
    "banners_ufc_rivalidade",
    "banners_ufc_mix5",
    "videos_ufc_mix5",
    "videos_ufc_rivalidade",
    "capas_video_ufc",
    "videos_futebol_mix5",
    "videos_futebol_rivalidade",
    "capas_video_futebol",
}


AUDIO_EXT={
    ".mp3",
    ".wav",
    ".m4a",
    ".aac",
    ".ogg",
}


class AudioUpload(BaseModel):

    nome:str=Field(
        min_length=1,
        max_length=150
    )

    dados:str=Field(
        min_length=20
    )


class TelegramConfig(BaseModel):

    chat_id:str=Field(
        min_length=2,
        max_length=120
    )


def _catalogo():

    try:

        d=json.loads(
            CATALOGO.read_text(
                encoding="utf-8"
            )
        )

        return (
            d
            if isinstance(d,dict)
            else {}
        )

    except Exception:

        raise HTTPException(
            503,
            "Catálogo indisponível."
        )


def _categoria(
    categoria
):

    if categoria not in CATEGORIAS_CLIENTE:

        raise HTTPException(
            404,
            "Categoria não disponível."
        )


def _item(
    categoria,
    modelo_id
):

    _categoria(
        categoria
    )

    for item in _catalogo().get(
        categoria,
        []
    ):

        if (
            int(
                item.get(
                    "id",
                    -1
                )
            )
            ==
            int(
                modelo_id
            )
            and
            bool(
                item.get(
                    "ativo",
                    1
                )
            )
        ):

            return item

    raise HTTPException(
        404,
        "Item não encontrado."
    )


def install(a):

    assets_root=(
        a.DATA
        / "media-client-assets"
    )

    assets_root.mkdir(
        parents=True,
        exist_ok=True
    )

    with a.db() as c:

        c.execute(
            """
            CREATE TABLE IF NOT EXISTS media_telegram_client (
                user_id TEXT PRIMARY KEY,
                token_secret TEXT NOT NULL DEFAULT '',
                chat_id TEXT NOT NULL DEFAULT '',
                updated INTEGER NOT NULL DEFAULT 0
            )
            """
        )


    # --------------------------------------------------------
    # GALERIA
    # --------------------------------------------------------

    @a.app.get(
        "/media/client-library"
    )
    def biblioteca(
        u=Depends(a.active)
    ):

        dados=_catalogo()

        resultado={}

        for categoria in CATEGORIAS_CLIENTE:

            resultado[categoria]=[
                {
                    "id":int(item["id"]),
                    "nome":str(
                        item.get(
                            "nome",
                            "Modelo"
                        )
                    ),
                    "categoria":categoria,
                }
                for item
                in dados.get(
                    categoria,
                    []
                )
                if bool(
                    item.get(
                        "ativo",
                        1
                    )
                )
            ]

        return {
            "categorias":
                resultado
        }


    @a.app.get(
        "/media/client-library/"
        "{categoria}/{modelo_id}/image"
    )
    def imagem(
        categoria:str,
        modelo_id:int,
        u=Depends(a.active)
    ):

        item=_item(
            categoria,
            modelo_id
        )

        caminho=Path(
            item.get("preview")
            or
            item.get("caminho")
            or
            ""
        )

        try:

            real=caminho.resolve()
            raiz=CONTEUDOS.resolve()

        except Exception:

            raise HTTPException(
                404,
                "Imagem inválida."
            )

        if (
            real != raiz
            and
            raiz not in real.parents
        ):

            raise HTTPException(
                403,
                "Caminho não autorizado."
            )

        if not real.is_file():

            raise HTTPException(
                404,
                "Imagem não encontrada."
            )

        tipo=(
            mimetypes.guess_type(
                real.name
            )[0]
            or
            "application/octet-stream"
        )

        return FileResponse(
            real,
            media_type=tipo,
            headers={
                "Cache-Control":
                    "private, max-age=120"
            }
        )


    # --------------------------------------------------------
    # AUDIO PARTICULAR
    # --------------------------------------------------------

    @a.app.post(
        "/media/audio"
    )
    def salvar_audio(
        v:AudioUpload,
        u=Depends(a.active)
    ):

        try:

            raw=base64.b64decode(
                v.dados,
                validate=True
            )

        except Exception:

            raise HTTPException(
                400,
                "Áudio inválido."
            )

        if len(raw) > 15*1024*1024:

            raise HTTPException(
                413,
                "O áudio deve ter até 15 MB."
            )

        nome=Path(
            v.nome
        ).name

        ext=Path(
            nome
        ).suffix.lower()

        if ext not in AUDIO_EXT:

            raise HTTPException(
                400,
                "Formato de áudio não permitido."
            )

        pasta=(
            assets_root
            / str(
                u["id"]
            )
        )

        pasta.mkdir(
            parents=True,
            exist_ok=True
        )

        for antigo in pasta.glob(
            "audio.*"
        ):

            antigo.unlink(
                missing_ok=True
            )

        destino=(
            pasta
            / (
                "audio"
                + ext
            )
        )

        destino.write_bytes(
            raw
        )

        return {
            "ok":True,
            "nome":nome,
        }


    @a.app.get(
        "/media/audio"
    )
    def audio_status(
        u=Depends(a.active)
    ):

        pasta=(
            assets_root
            / str(
                u["id"]
            )
        )

        arquivos=(
            [
                p
                for p
                in pasta.glob("audio.*")
                if p.is_file()
            ]
            if pasta.exists()
            else []
        )

        if not arquivos:

            return {
                "has_audio":False,
                "nome":"",
            }

        return {
            "has_audio":True,
            "nome":arquivos[0].name,
        }


    @a.app.post(
        "/media/audio/remove"
    )
    def audio_remover(
        u=Depends(a.active)
    ):

        pasta=(
            assets_root
            / str(
                u["id"]
            )
        )

        if pasta.exists():

            for arq in pasta.glob(
                "audio.*"
            ):

                arq.unlink(
                    missing_ok=True
                )

        return {
            "ok":True
        }


    # --------------------------------------------------------
    # BIBLIOTECA COMPARTILHADA DE AUDIO
    # --------------------------------------------------------

    @a.app.get(
        "/media/audio-library"
    )
    def audio_library(
        u=Depends(a.active)
    ):

        itens=[]

        for p in sorted(
            AUDIO_LIBRARY.iterdir()
        ):

            if (
                not p.is_file()
                or
                p.suffix.lower()
                not in AUDIO_EXT
            ):
                continue

            itens.append({
                "id":p.name,
                "nome":p.stem.replace(
                    "_",
                    " "
                ),
            })

        return {
            "audios":itens
        }


    @a.app.get(
        "/media/audio-library/{nome}"
    )
    def audio_library_file(
        nome:str,
        u=Depends(a.active)
    ):

        seguro=Path(
            nome
        ).name

        if seguro != nome:

            raise HTTPException(
                404,
                "Áudio não encontrado."
            )

        p=(
            AUDIO_LIBRARY
            / seguro
        )

        if (
            not p.is_file()
            or
            p.suffix.lower()
            not in AUDIO_EXT
        ):

            raise HTTPException(
                404,
                "Áudio não encontrado."
            )

        return FileResponse(
            p,
            media_type=(
                mimetypes.guess_type(
                    p.name
                )[0]
                or
                "application/octet-stream"
            ),
            headers={
                "Cache-Control":
                    "private, max-age=300"
            }
        )


    # --------------------------------------------------------
    # TELEGRAM DO CLIENTE
    # --------------------------------------------------------

    def telegram_row(
        user_id
    ):

        with a.db() as c:

            return c.execute(
                """
                SELECT
                    token_secret,
                    chat_id
                FROM media_telegram_client
                WHERE user_id=?
                """,
                (
                    user_id,
                )
            ).fetchone()


    @a.app.get(
        "/media/telegram"
    )
    def telegram_get(
        u=Depends(a.active)
    ):

        row=telegram_row(
            u["id"]
        )

        return {
            "configured":
                bool(
                    row
                    and
                    row["chat_id"]
                ),

            "chat_id":
                (
                    row["chat_id"]
                    if row
                    else ""
                ),

            "bot_username":
                "meinformebot",
        }


    @a.app.post(
        "/media/telegram"
    )
    def telegram_save(
        v:TelegramConfig,
        u=Depends(a.active)
    ):

        chat=v.chat_id.strip()

        if not chat:

            raise HTTPException(
                400,
                "Informe o ID do grupo ou canal."
            )

        with a.db() as c:

            c.execute(
                """
                INSERT INTO media_telegram_client(
                    user_id,
                    token_secret,
                    chat_id,
                    updated
                )
                VALUES(?,?,?,?)
                ON CONFLICT(user_id)
                DO UPDATE SET
                    token_secret='',
                    chat_id=excluded.chat_id,
                    updated=excluded.updated
                """,
                (
                    u["id"],
                    "",
                    chat,
                    a.now(),
                )
            )

        return {
            "ok":True,
            "configured":True,
            "chat_id":chat,
            "bot_username":"meinformebot",
        }


    @a.app.post(
        "/media/telegram/test"
    )
    def telegram_test(
        u=Depends(a.active)
    ):

        import os

        row=telegram_row(
            u["id"]
        )

        token=os.environ.get(
            "MEDIA_TELEGRAM_BOT_TOKEN",
            ""
        ).strip()

        if not token:

            raise HTTPException(
                503,
                "Bot de envio do sistema não configurado."
            )

        if (
            not row
            or
            not row["chat_id"]
        ):

            raise HTTPException(
                400,
                "Informe e salve o ID do grupo ou canal primeiro."
            )

        try:

            query=urllib.parse.urlencode({
                "chat_id":
                    row["chat_id"]
            })

            req=urllib.request.Request(
                "https://api.telegram.org/"
                f"bot{token}/getChat?"
                + query,
                headers={
                    "User-Agent":
                        "ATUALIZE/1.0"
                },
            )

            with urllib.request.urlopen(
                req,
                timeout=15
            ) as r:

                resposta=json.loads(
                    r.read().decode(
                        "utf-8"
                    )
                )

            if not resposta.get(
                "ok"
            ):

                raise RuntimeError(
                    "Telegram recusou a conexão."
                )

        except Exception:

            raise HTTPException(
                400,
                "Não foi possível acessar esse grupo/canal com o @meinformebot. "
                "Confira o ID e se o bot foi adicionado com as permissões necessárias."
            )

        return {
            "ok":True
        }
