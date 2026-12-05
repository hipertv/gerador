#!/usr/bin/env python3
import contextlib
import json
import re
import sys
import unicodedata

sys.path.insert(0, "/opt/informativos")

from futebol.canais_tv import buscar_canais as buscar_primario
from futebol.canais_tv_multifonte import buscar_canais_365scores


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFKD", str(texto or "").casefold()
    )
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def horario(valor):
    valor = str(valor or "").strip()
    return valor[:5] if re.fullmatch(
        r"\d{2}:\d{2}(:\d{2})?", valor
    ) else ""


def canais_lista(valor):
    if isinstance(valor, str):
        valor = [valor]
    if not isinstance(valor, list):
        return []

    saida = []
    for item in valor:
        if isinstance(item, dict):
            item = item.get("name") or item.get("nome") or ""
        nome = str(item or "").strip()
        if nome and nome not in saida:
            saida.append(nome)
    return saida[:3]


def corresponder(jogo, grade):
    aliases = {
        "athletico paranaense": "athletico paranaense",
        "atletico paranaense": "athletico paranaense",
        "athletico pr": "athletico paranaense",
        "atletico pr": "athletico paranaense",
        "atletico mg": "atletico mineiro",
        "atletico mineiro": "atletico mineiro",
        "atl nacional": "atletico nacional",
        "atletico nacional": "atletico nacional",
        "deportes tolima": "deportes tolima",
        "tolima": "deportes tolima",
        "ceara sc": "ceara",
        "ceara": "ceara",
        "fortaleza ec": "fortaleza",
        "fortaleza": "fortaleza",
        "fortaleza fc": "fortaleza",
        "fluminense fc": "fluminense",
        "fluminense": "fluminense",
        "coritiba fc": "coritiba",
        "coritiba": "coritiba",
    }

    def clube(nome):
        chave = normalizar(nome)
        return aliases.get(chave, chave)

    def minutos(valor):
        h = horario(valor)
        if not h:
            return None
        hh, mm = map(int, h.split(":"))
        if hh > 23 or mm > 59:
            return None
        return hh * 60 + mm

    casa = clube(jogo.get("home"))
    fora = clube(jogo.get("away"))
    inicio = minutos(jogo.get("time"))

    if not casa or not fora or inicio is None:
        return []

    candidatos = []

    for partida in grade:
        if not isinstance(partida, dict):
            continue

        if (
            clube(partida.get("casa")) != casa
            or clube(partida.get("fora")) != fora
        ):
            continue

        hora_fonte = minutos(
            partida.get("horario")
            or partida.get("hora")
            or partida.get("time")
        )

        # Ate dez minutos de diferenca, nunca horarios distantes.
        if (
            hora_fonte is not None
            and abs(hora_fonte - inicio) > 10
        ):
            continue

        canais = canais_lista(partida.get("canais"))
        if canais:
            candidatos.append(canais)

    if not candidatos:
        return []

    unicos = {
        tuple(sorted(normalizar(c) for c in canais))
        for canais in candidatos
    }

    # Ambiguidade: nao inventar canais.
    if len(unicos) != 1:
        return []

    return candidatos[0]



def consultar(jogos, data):
    fontes = []

    for nome, funcao in (
        ("futebol.tv.br", buscar_primario),
        ("365Scores", buscar_canais_365scores),
    ):
        try:
            with contextlib.redirect_stdout(sys.stderr):
                grade = funcao(data)
            fontes.append(
                (nome, grade if isinstance(grade, list) else [])
            )
        except Exception as exc:
            print(
                f"AVISO {nome}: {type(exc).__name__}",
                file=sys.stderr,
            )

    resultados = []

    for jogo in jogos:
        canais = canais_lista(jogo.get("channels"))
        fonte = "existente" if canais else ""

        if not canais:
            for nome, grade in fontes:
                canais = corresponder(jogo, grade)
                if canais:
                    fonte = nome
                    break

        resultados.append({
            "channels": canais,
            "fonte": fonte,
        })

    return resultados


def main():
    entrada = json.load(sys.stdin)
    data = entrada["date"]
    jogos = entrada["games"]

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data):
        raise ValueError("Data invalida")

    if not isinstance(jogos, list) or len(jogos) > 160:
        raise ValueError("Lista de jogos invalida")

    print(json.dumps(
        {"games": consultar(jogos, data)},
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
