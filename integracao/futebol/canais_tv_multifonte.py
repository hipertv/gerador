#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import unicodedata

from datetime import (
    datetime,
    timedelta,
)

from difflib import SequenceMatcher
from zoneinfo import ZoneInfo

import requests

from bs4 import BeautifulSoup


# ==========================================================
# FONTE PRINCIPAL JA EXISTENTE
# ==========================================================

from futebol.canais_tv import (
    buscar_canais as buscar_canais_primario,
    encontrar_canal as encontrar_canal_primario,
    adicionar_canais as adicionar_canais_primario,
)


TZ = ZoneInfo(
    "America/Sao_Paulo"
)


# ==========================================================
# TEXTO
# ==========================================================

def limpar(
    valor
):

    return re.sub(
        r"\s+",
        " ",
        str(
            valor
            or ""
        )
    ).strip()


def normalizar(
    valor
):

    valor = limpar(
        valor
    ).lower()


    valor = unicodedata.normalize(
        "NFD",
        valor
    )


    valor = "".join(
        c
        for c in valor
        if unicodedata.category(
            c
        ) != "Mn"
    )


    valor = re.sub(
        r"[^a-z0-9]+",
        " ",
        valor
    )


    remover = {
        "fc",
        "ec",
        "sc",
        "cf",
        "clube",
        "club",
        "football",
        "futebol",

        "feminino",
        "femenino",
        "women",
        "woman",
        "frauen",
        "w",
    }


    palavras = [
        p
        for p in valor.split()
        if p not in remover
    ]


    return " ".join(
        palavras
    ).strip()


def similaridade(
    a,
    b
):

    a = normalizar(
        a
    )

    b = normalizar(
        b
    )


    if not a or not b:

        return 0.0


    if a == b:

        return 1.0


    if (
        a in b
        or b in a
    ):

        return 0.96


    seq = SequenceMatcher(
        None,
        a,
        b
    ).ratio()


    sa = set(
        a.split()
    )

    sb = set(
        b.split()
    )


    if sa and sb:

        jac = (
            len(
                sa & sb
            )
            /
            len(
                sa | sb
            )
        )

    else:

        jac = 0.0


    return max(
        seq,
        jac
    )


# ==========================================================
# FILTRO DOS CANAIS
# ==========================================================

def limpar_canais(
    canais
):

    if isinstance(
        canais,
        str
    ):

        canais = [
            canais
        ]


    if not isinstance(
        canais,
        list
    ):

        canais = []


    resultado = []


    for item in canais:

        if isinstance(
            item,
            dict
        ):

            nome = (
                item.get(
                    "nome"
                )
                or item.get(
                    "name"
                )
                or item.get(
                    "canal"
                )
                or item.get(
                    "channel"
                )
                or ""
            )

        else:

            nome = item


        nome = limpar(
            nome
        )


        nome = nome.replace(
            "(Ver ao vivo)",
            ""
        ).strip()


        if not nome:

            continue


        # ==================================================
        # USUARIO NAO QUER YOUTUBE
        # ==================================================

        if "youtube" in nome.lower():

            continue


        if nome.upper() in {
            "A CONFIRMAR",
            "CANAL NÃO INFORMADO",
            "CANAL NAO INFORMADO",
        }:

            continue


        if not any(
            nome.lower()
            == existente.lower()
            for existente
            in resultado
        ):

            resultado.append(
                nome
            )


    return resultado


# ==========================================================
# URL FUTEBOL NA TV
# ==========================================================

def url_futebolnatv(
    data
):

    hoje = datetime.now(
        TZ
    ).date()


    amanha = (
        hoje
        + timedelta(
            days=1
        )
    )


    try:

        alvo = datetime.strptime(
            data,
            "%Y-%m-%d"
        ).date()

    except Exception:

        return None


    if alvo == hoje:

        return (
            "https://www.futebolnatv.com.br/"
            "jogos-hoje"
        )


    if alvo == amanha:

        return (
            "https://www.futebolnatv.com.br/"
            "jogos-amanha"
        )


    return None


# ==========================================================
# SLUG DO JOGO
#
# Exemplo:
# /aovivo/sport-recife-x-juventude-HASH.html
# ==========================================================

def times_do_href(
    href
):

    href = str(
        href
        or ""
    )


    if "/aovivo/" not in href:

        return None


    slug = href.split(
        "/aovivo/",
        1
    )[1]


    slug = slug.split(
        "?",
        1
    )[0]


    slug = re.sub(
        r"\.html$",
        "",
        slug,
        flags=re.I
    )


    # remove hash final
    slug = re.sub(
        r"-[0-9a-f]{8,}$",
        "",
        slug,
        flags=re.I
    )


    if "-x-" not in slug:

        return None


    casa, fora = slug.split(
        "-x-",
        1
    )


    casa = casa.replace(
        "-",
        " "
    )


    fora = fora.replace(
        "-",
        " "
    )


    return (
        limpar(
            casa
        ),
        limpar(
            fora
        )
    )


# ==========================================================
# ENCONTRA MELHOR PARTE DE TEXTO PARA UM TIME
# ==========================================================

def melhor_indice(
    partes,
    nome,
    inicio=0
):

    melhor = None

    melhor_score = 0.0


    for i in range(
        inicio,
        len(
            partes
        )
    ):

        parte = partes[
            i
        ]


        # evita blocos enormes
        if len(
            parte
        ) > 80:

            continue


        score = similaridade(
            nome,
            parte
        )


        if score > melhor_score:

            melhor_score = score

            melhor = i


    if melhor_score >= 0.55:

        return melhor


    return None


# ==========================================================
# IDENTIFICA SE UM TEXTO PODE SER CANAL
# ==========================================================

def candidato_canal(
    texto,
    casa,
    fora
):

    texto = limpar(
        texto
    )


    if not texto:

        return False


    baixo = texto.lower()


    if "youtube" in baixo:

        return False


    if baixo.startswith(
        "ver "
    ):

        return False


    if baixo in {
        "fim de jogo",
        "int",
        "intervalo",
        "ao vivo",
        "agora",
    }:

        return False


    if re.fullmatch(
        r"\d+",
        texto
    ):

        return False


    if re.fullmatch(
        r"\d+'",
        texto
    ):

        return False


    if re.fullmatch(
        r"\d+\s*-\s*\d+",
        texto
    ):

        return False


    if re.fullmatch(
        r"(?:[01]\d|2[0-3]):[0-5]\d",
        texto
    ):

        return False


    if similaridade(
        texto,
        casa
    ) >= 0.90:

        return False


    if similaridade(
        texto,
        fora
    ) >= 0.90:

        return False


    return True


# ==========================================================
# SEGUNDA FONTE
# futebolnatv.com.br
# ==========================================================


def buscar_canais_futebolnatv(
    data
):
    # Fonte removida:
    # futebolnatv.com.br estava retornando HTTP 403
    return []

def encontrar_secundario(
    jogo,
    lista
):

    home = (
        jogo.get(
            "home_name"
        )
        or jogo.get(
            "casa"
        )
        or ""
    )


    away = (
        jogo.get(
            "away_name"
        )
        or jogo.get(
            "fora"
        )
        or ""
    )


    hora = str(
        jogo.get(
            "hora"
        )
        or jogo.get(
            "horario"
        )
        or ""
    ).strip()


    melhor = None

    melhor_score = 0.0


    for item in lista:

        direto = (
            similaridade(
                home,
                item.get(
                    "casa"
                )
            )
            +
            similaridade(
                away,
                item.get(
                    "fora"
                )
            )
        ) / 2


        invertido = (
            similaridade(
                home,
                item.get(
                    "fora"
                )
            )
            +
            similaridade(
                away,
                item.get(
                    "casa"
                )
            )
        ) / 2


        score = max(
            direto,
            invertido
        )


        if (
            hora
            and item.get(
                "horario"
            )
            and hora == str(
                item.get(
                    "horario"
                )
            )
        ):

            score += 0.10


        if score > melhor_score:

            melhor_score = score

            melhor = item


    if (
        melhor
        and melhor_score >= 0.68
    ):

        canais = limpar_canais(
            melhor.get(
                "canais",
                []
            )
        )


        if canais:

            print(
                "FALLBACK FONTE 2:",
                home,
                "x",
                away,
                "=>",
                canais
            )


            return canais


    return []


# ==========================================================
# API COMPATIVEL
# ==========================================================


def buscar_canais(
    data
):
    try:
        return (
            buscar_canais_primario(
                data
            )
            or []
        )

    except Exception as e:

        print(
            "AVISO FONTE 1:",
            repr(e)
        )

        return []

def encontrar_canal(
    jogo,
    lista_tv
):

    # matcher genérico da segunda fonte
    return encontrar_secundario(
        jogo,
        lista_tv
    )



# ==========================================================
# FONTE 3 - 365SCORES
#
# Pagina especifica de transmissao:
# https://www.365scores.com/pt-br/where-to-watch
# ==========================================================


def buscar_canais_365scores(
    data
):

    from datetime import datetime

    print()
    print(
        "FONTE 2 - 365SCORES API"
    )

    try:

        data_api = datetime.strptime(
            data,
            "%Y-%m-%d"
        ).strftime(
            "%d/%m/%Y"
        )

    except Exception:

        data_api = data


    url = (
        "https://webws.365scores.com/"
        "web/games/"
    )


    params = {
        "langId": 31,
        "timezoneName": "America/Sao_Paulo",
        "userCountryId": 21,
        "appTypeId": 5,
        "sports": 1,
        "startDate": data_api,
        "endDate": data_api,
    }


    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
    }


    try:

        r = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=30
        )

        print(
            "365 API HTTP:",
            r.status_code
        )

        r.raise_for_status()

        dados = r.json()

    except Exception as e:

        print(
            "ERRO 365 API:",
            repr(e)
        )

        return []


    jogos_api = dados.get(
        "games",
        []
    )


    print(
        "365 TOTAL JOGOS:",
        len(jogos_api)
    )


    resultado = []


    for jogo in jogos_api:

        if not jogo.get(
            "hasTVNetworks",
            False
        ):

            continue


        game_id = jogo.get(
            "id"
        )


        casa = (
            jogo.get(
                "homeCompetitor",
                {}
            )
            .get(
                "name",
                ""
            )
        )


        fora = (
            jogo.get(
                "awayCompetitor",
                {}
            )
            .get(
                "name",
                ""
            )
        )


        if not game_id:
            continue


        detalhe_url = (
            "https://webws.365scores.com/"
            "web/game/"
        )


        detalhe_params = {
            "appTypeId": 5,
            "langId": 31,
            "timezoneName": "America/Sao_Paulo",
            "userCountryId": 21,
            "gameId": game_id,
        }


        try:

            rd = requests.get(
                detalhe_url,
                params=detalhe_params,
                headers=headers,
                timeout=20
            )

            rd.raise_for_status()

            jd = rd.json()

        except Exception as e:

            print(
                "ERRO DETALHE 365:",
                game_id,
                repr(e)
            )

            continue


        game = jd.get(
            "game",
            {}
        )


        redes = game.get(
            "tvNetworks",
            []
        )


        canais = []


        for rede in redes:

            nome = str(
                rede.get(
                    "name",
                    ""
                )
            ).strip()


            if not nome:
                continue


            # usuario nao quer Youtube
            if "youtube" in nome.lower():
                continue


            if not any(
                nome.lower()
                == existente.lower()
                for existente
                in canais
            ):

                canais.append(
                    nome
                )


        if not canais:
            continue


        resultado.append(
            {
                "casa": casa,
                "fora": fora,
                "horario": "",
                "canais": canais,
                "fonte": "365scores.com",
                "game_id": game_id,
            }
        )


    print()
    print(
        "365 COM TRANSMISSAO:",
        len(resultado)
    )


    for item in resultado:

        print(
            item["casa"],
            "x",
            item["fora"],
            "=>",
            item["canais"]
        )


    return resultado


def encontrar_365scores(
    jogo,
    lista
):

    home = (
        jogo.get("home_name")
        or jogo.get("casa")
        or ""
    )

    away = (
        jogo.get("away_name")
        or jogo.get("fora")
        or ""
    )


    melhor = None
    melhor_score = 0.0


    for item in lista:

        direto = (
            similaridade(
                home,
                item.get("casa")
            )
            +
            similaridade(
                away,
                item.get("fora")
            )
        ) / 2


        invertido = (
            similaridade(
                home,
                item.get("fora")
            )
            +
            similaridade(
                away,
                item.get("casa")
            )
        ) / 2


        score = max(
            direto,
            invertido
        )


        if score > melhor_score:

            melhor_score = score
            melhor = item


    if (
        melhor
        and melhor_score >= 0.68
    ):

        canais = limpar_canais(
            melhor.get(
                "canais",
                []
            )
        )


        if canais:

            print(
                "365 MATCH:",
                home,
                "x",
                away,
                "=>",
                canais,
                "|",
                round(
                    melhor_score,
                    3
                )
            )

            return canais


    return []

def adicionar_canais(
    jogos,
    data
):

    # ======================================================
    # FONTE 1
    # futebol.tv.br
    # ======================================================

    try:

        resultado = adicionar_canais_primario(
            jogos,
            data
        )

        if resultado is not None:
            jogos = resultado

    except Exception as e:

        print(
            "AVISO FONTE 1:",
            repr(e)
        )


    # ======================================================
    # FONTE 2
    # 365Scores
    # ======================================================

    try:

        fonte365 = buscar_canais_365scores(
            data
        )

    except Exception as e:

        print(
            "AVISO 365SCORES:",
            repr(e)
        )

        fonte365 = []


    qtd_fonte1 = 0
    qtd_365 = 0
    qtd_sem = 0


    for jogo in jogos:

        # ==================================================
        # CANAIS JA ENCONTRADOS NO futebol.tv.br
        # ==================================================

        existentes = limpar_canais(
            jogo.get(
                "canais",
                []
            )
        )


        if existentes:

            jogo[
                "canais"
            ] = existentes[:3]

            jogo[
                "fonte_canais"
            ] = "futebol.tv.br"

            qtd_fonte1 += 1

            continue


        # ==================================================
        # NAO ACHOU NA FONTE 1:
        # PROCURA NO 365SCORES
        # ==================================================

        canais365 = encontrar_365scores(
            jogo,
            fonte365
        )


        if canais365:

            jogo[
                "canais"
            ] = canais365[:3]

            jogo[
                "fonte_canais"
            ] = "365scores.com"

            qtd_365 += 1

            continue


        # ==================================================
        # NAO ACHOU EM NENHUMA DAS DUAS
        # ==================================================

        jogo[
            "canais"
        ] = []

        jogo[
            "fonte_canais"
        ] = ""

        qtd_sem += 1


    print()
    print(
        "=============================================="
    )

    print(
        " RESULTADO DAS FONTES"
    )

    print(
        "=============================================="
    )

    print(
        "FONTE 1 futebol.tv.br =",
        qtd_fonte1
    )

    print(
        "FONTE 2 365Scores =",
        qtd_365
    )

    print(
        "SEM CANAL =",
        qtd_sem
    )


    return jogos

