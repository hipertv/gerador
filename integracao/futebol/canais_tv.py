#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import sys
import json
import unicodedata

from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from bs4 import (
    BeautifulSoup,
    NavigableString,
)


CACHE = Path(
    "/opt/informativos/cache/"
    "canais_tv_cache.json"
)


DEBUG = Path(
    "/opt/informativos/cache/"
    "futebol_tv_debug.html"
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


def nome_escudo(
    alt
):

    nome = limpar(
        alt
    )

    nome = re.sub(
        r"^Imagem:\s*",
        "",
        nome,
        flags=re.I
    )

    nome = re.sub(
        r"^.*?Escudo\s+",
        "",
        nome,
        flags=re.I
    )

    return nome.strip()


# ==========================================================
# NORMALIZA TIMES
# ==========================================================

def normalizar_time(
    nome
):

    nome = str(
        nome
        or ""
    ).lower()


    nome = unicodedata.normalize(
        "NFD",
        nome
    )


    nome = "".join(
        c
        for c in nome
        if unicodedata.category(
            c
        ) != "Mn"
    )


    nome = nome.replace(
        "&",
        " "
    )


    nome = re.sub(
        r"[^a-z0-9]+",
        " ",
        nome
    )


    remover = {
        "fc",
        "ec",
        "sc",
        "cf",
        "clube",
        "club",
        "futebol",
        "football",

        # feminino
        "femenino",
        "feminino",
        "women",
        "woman",
        "frauen",
        "w",
    }


    palavras = [
        x
        for x in nome.split()
        if x not in remover
    ]


    return " ".join(
        palavras
    ).strip()


def similaridade(
    a,
    b
):

    a = normalizar_time(
        a
    )

    b = normalizar_time(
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
# CANAL
# ==========================================================

def limpar_canal(
    nome
):

    nome = limpar(
        nome
    )


    nome = nome.replace(
        "(Ver ao vivo)",
        ""
    )


    nome = re.sub(
        r"\s*Ver mais.*$",
        "",
        nome,
        flags=re.I
    )


    nome = nome.strip(
        " ▻→|"
    )


    return nome.strip()


# ==========================================================
# CACHE
# ==========================================================

def salvar_cache(
    data,
    jogos
):

    try:

        CACHE.parent.mkdir(
            parents=True,
            exist_ok=True
        )


        CACHE.write_text(
            json.dumps(
                {
                    "data":
                        data,

                    "jogos":
                        jogos,
                },
                ensure_ascii=False,
                indent=2
            ),
            encoding="utf-8"
        )

    except Exception as e:

        print(
            "AVISO CACHE:",
            repr(
                e
            )
        )


def carregar_cache(
    data
):

    try:

        if not CACHE.exists():

            return []


        dados = json.loads(
            CACHE.read_text(
                encoding="utf-8"
            )
        )


        if dados.get(
            "data"
        ) != data:

            return []


        jogos = dados.get(
            "jogos",
            []
        )


        if isinstance(
            jogos,
            list
        ):

            return jogos


    except Exception:

        pass


    return []


# ==========================================================
# BUSCA NA PAGINA
#
# NOVA ESTRATEGIA:
#
# 1. localiza TODOS os escudos
# 2. troca cada imagem por um marcador textual
# 3. transforma a pagina inteira em linhas
# 4. cada par de escudos forma um jogo
# 5. texto depois do segundo time ate "Ver mais"
#    corresponde aos canais
#
# Isso evita depender da estrutura CSS/HTML dos cards.
# ==========================================================

def buscar_canais(
    data
):

    url = (
        "https://futebol.tv.br/"
        f"jogos/{data}"
    )


    print(
        "BUSCANDO:",
        url
    )


    headers = {
        "User-Agent": (
            "Mozilla/5.0 "
            "(Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 "
            "(KHTML, like Gecko) "
            "Chrome/153 Safari/537.36"
        ),

        "Accept-Language":
            "pt-BR,pt;q=0.9,en;q=0.8",
    }


    try:

        r = requests.get(
            url,
            headers=headers,
            timeout=30
        )


        print(
            "HTTP:",
            r.status_code
        )


        r.raise_for_status()


        html = r.text


    except Exception as e:

        print(
            "ERRO DOWNLOAD:",
            repr(
                e
            )
        )


        return carregar_cache(
            data
        )


    try:

        DEBUG.parent.mkdir(
            parents=True,
            exist_ok=True
        )


        DEBUG.write_text(
            html,
            encoding="utf-8"
        )


    except Exception:

        pass


    soup = BeautifulSoup(
        html,
        "html.parser"
    )


    imgs = soup.find_all(
        "img",
        alt=re.compile(
            r"Escudo",
            re.I
        )
    )


    print(
        "ESCUDOS:",
        len(
            imgs
        )
    )


    # ======================================================
    # INSERE MARCADORES DOS TIMES
    # ======================================================

    marcadores = []


    for numero, img in enumerate(
        imgs
    ):

        nome = nome_escudo(
            img.get(
                "alt",
                ""
            )
        )


        if not nome:

            continue


        token = (
            f"@@TIME:{numero}:{nome}@@"
        )


        marcadores.append(
            (
                token,
                nome
            )
        )


        img.replace_with(
            NavigableString(
                "\n"
                + token
                + "\n"
            )
        )


    texto = soup.get_text(
        "\n"
    )


    linhas = []


    for linha in texto.splitlines():

        linha = limpar(
            linha
        )

        if linha:

            linhas.append(
                linha
            )


    # ======================================================
    # LOCALIZA POSICAO DE CADA MARCADOR
    # ======================================================

    encontrados = []


    for idx, linha in enumerate(
        linhas
    ):

        if not linha.startswith(
            "@@TIME:"
        ):

            continue


        m = re.match(
            r"@@TIME:\d+:(.*?)@@$",
            linha
        )


        if not m:

            continue


        encontrados.append(
            {
                "linha":
                    idx,

                "nome":
                    m.group(
                        1
                    ).strip(),
            }
        )


    print(
        "TIMES MARCADOS:",
        len(
            encontrados
        )
    )


    resultado = []


    # ======================================================
    # TRABALHA DE DOIS EM DOIS:
    # CASA + FORA
    # ======================================================

    for numero in range(
        0,
        len(
            encontrados
        ) - 1,
        2
    ):

        casa_info = encontrados[
            numero
        ]

        fora_info = encontrados[
            numero + 1
        ]


        casa = casa_info[
            "nome"
        ]

        fora = fora_info[
            "nome"
        ]


        # ==================================================
        # HORARIO:
        # procura para tras antes do primeiro time
        # ==================================================

        horario = ""


        inicio_busca = max(
            0,
            casa_info[
                "linha"
            ] - 12
        )


        for pos in range(
            casa_info[
                "linha"
            ] - 1,
            inicio_busca - 1,
            -1
        ):

            m = re.search(
                r"\b(?:[01]\d|2[0-3]):[0-5]\d\b",
                linhas[
                    pos
                ]
            )


            if m:

                horario = m.group(
                    0
                )

                break


        if not horario:

            continue


        # ==================================================
        # SEGMENTO DE CANAIS:
        #
        # começa DEPOIS do segundo time
        # termina no próximo time ou em "Ver mais"
        # ==================================================

        inicio_segmento = (
            fora_info[
                "linha"
            ]
            + 1
        )


        if (
            numero + 2
            < len(
                encontrados
            )
        ):

            fim_segmento = encontrados[
                numero + 2
            ][
                "linha"
            ]

        else:

            fim_segmento = min(
                len(
                    linhas
                ),
                inicio_segmento + 30
            )


        canais = []


        def adicionar(
            nome
        ):

            nome = limpar_canal(
                nome
            )


            if not nome:

                return


            # duplicacao dos nomes dos times
            if normalizar_time(
                nome
            ) in {
                normalizar_time(
                    casa
                ),
                normalizar_time(
                    fora
                ),
            }:

                return


            if re.fullmatch(
                r"\d+\s+jogos?",
                nome,
                flags=re.I
            ):

                return


            if re.fullmatch(
                r"(?:[01]\d|2[0-3]):[0-5]\d",
                nome
            ):

                return


            if nome.lower() in {
                "agenda do dia",
                "próxima programação",
                "proxima programação",
                "programação",
                "programacao",
            }:

                return


            if not any(
                nome.lower()
                == existente.lower()
                for existente
                in canais
            ):

                canais.append(
                    nome
                )


        for pos in range(
            inicio_segmento,
            fim_segmento
        ):

            linha = linhas[
                pos
            ]


            # nomes duplicados que aparecem
            # ao lado dos escudos
            if normalizar_time(
                linha
            ) in {
                normalizar_time(
                    casa
                ),
                normalizar_time(
                    fora
                ),
            }:

                continue


            parar = False


            if "Ver mais" in linha:

                linha = re.split(
                    r"Ver mais",
                    linha,
                    maxsplit=1,
                    flags=re.I
                )[0]

                parar = True


            # No site os canais podem vir:
            #
            # ▻Disney+ Premium▻ESPN
            #
            # ou separados em elementos
            # individuais.
            if "▻" in linha:

                partes = linha.split(
                    "▻"
                )

                for parte in partes:

                    adicionar(
                        parte
                    )

            else:

                adicionar(
                    linha
                )


            if parar:

                break


        if not canais:

            continue


        resultado.append(
            {
                "casa":
                    casa,

                "fora":
                    fora,

                "horario":
                    horario,

                "canais":
                    canais[:6],
            }
        )


    print()
    print(
        "=============================================="
    )

    print(
        " GRADE EXTRAIDA:",
        len(
            resultado
        )
    )

    print(
        "=============================================="
    )


    for item in resultado:

        print(
            item[
                "horario"
            ],
            "-",
            item[
                "casa"
            ],
            "x",
            item[
                "fora"
            ],
            "=>",
            " | ".join(
                item[
                    "canais"
                ]
            )
        )


    if resultado:

        salvar_cache(
            data,
            resultado
        )

        return resultado


    print(
        "AVISO: nenhum canal extraido."
    )


    cache = carregar_cache(
        data
    )


    if cache:

        print(
            "USANDO CACHE:",
            len(
                cache
            )
        )


    return cache


# ==========================================================
# MATCH API -> GRADE
# ==========================================================

def encontrar_canal(
    jogo,
    lista_tv
):

    home = (
        jogo.get(
            "home_name"
        )
        or jogo.get(
            "home"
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
            "away"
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


    for tv in (
        lista_tv
        or []
    ):

        direto = (
            similaridade(
                home,
                tv.get(
                    "casa"
                )
            )
            +
            similaridade(
                away,
                tv.get(
                    "fora"
                )
            )
        ) / 2


        invertido = (
            similaridade(
                home,
                tv.get(
                    "fora"
                )
            )
            +
            similaridade(
                away,
                tv.get(
                    "casa"
                )
            )
        ) / 2


        score = max(
            direto,
            invertido
        )


        hora_tv = str(
            tv.get(
                "horario",
                ""
            )
        ).strip()


        if (
            hora
            and hora_tv
            and hora == hora_tv
        ):

            score += 0.10


        if score > melhor_score:

            melhor_score = score

            melhor = tv


    if (
        melhor
        and melhor_score >= 0.72
    ):

        canais = melhor.get(
            "canais",
            []
        )


        if isinstance(
            canais,
            str
        ):

            canais = [
                canais
            ]


        canais = [
            limpar_canal(
                c
            )
            for c in canais
            if limpar_canal(
                c
            )
        ]


        print(
            "MATCH:",
            home,
            "x",
            away,
            "=>",
            canais
        )


        return canais


    return []


def adicionar_canais(
    jogos,
    data
):

    tv = buscar_canais(
        data
    )


    for jogo in jogos:

        jogo[
            "canais"
        ] = encontrar_canal(
            jogo,
            tv
        )


    return jogos


# ==========================================================
# TESTE DIRETO
# ==========================================================

if __name__ == "__main__":

    if len(
        sys.argv
    ) >= 2:

        data = sys.argv[
            1
        ]

    else:

        data = datetime.now(
            ZoneInfo(
                "America/Sao_Paulo"
            )
        ).strftime(
            "%Y-%m-%d"
        )


    grade = buscar_canais(
        data
    )


    if not grade:

        print(
            "ERRO: GRADE VAZIA"
        )

        raise SystemExit(
            2
        )


    print()
    print(
        "TESTE OK:",
        len(
            grade
        ),
        "partidas com transmissao"
    )
