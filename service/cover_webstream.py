import io
import json
import os
import re
from datetime import date, datetime
from pathlib import Path

import httpx
from PIL import Image

MAP_PATH = Path(
    "/opt/infoserversbot/conteudos/capas_canva_webstream.json"
)

BRIDGE_URL = (
    "http://127.0.0.1:8775/api/internal/generate-cover"
)

KEY_PATH = Path("/etc/canva-bridge-internal.key")


def gerar_capa_automatica(config, day, destino, aplicar_logo):
    """
    Retorna False se o modelo ainda nao estiver habilitado.
    Gera a capa e aplica a logo apenas para modelos mapeados.
    """
    if not MAP_PATH.is_file():
        return False

    dados = json.loads(MAP_PATH.read_text(encoding="utf-8"))

    if dados.get("enabled") is not True:
        return False

    if str(config.get("_capa_categoria", "")) != "capas_futebol":
        return False

    capa = Path(str(config.get("_capa_path", "")))

    if not capa.is_file():
        return False

    match = re.fullmatch(r"CAPA\s+(\d+)\.png", capa.name, re.I)
    if not match:
        return False

    numero = match.group(1)

    modelo = (
        dados.get("models", {})
        .get("capas_futebol", {})
        .get(numero)
    )

    if not modelo:
        return False

    if modelo.get("file") != capa.name:
        return False

    design_id = modelo.get("design_id")

    modelos_permitidos = {
        "DAHXiVU8P8o": "futebol_teste_01",
        "DAHXojGM2QI": "futebol_teste_02",
    }

    model_id = modelos_permitidos.get(design_id)

    if not model_id:
        return False

    if isinstance(day, (date, datetime)):
        data_iso = day.strftime("%Y-%m-%d")
    else:
        data_iso = str(day)[:10]

    data_iso = date.fromisoformat(data_iso).isoformat()

    chave = KEY_PATH.read_text(encoding="utf-8").strip()

    with httpx.Client(timeout=600, trust_env=False) as client:
        response = client.post(
            BRIDGE_URL,
            headers={"X-Canva-Internal-Key": chave},
            json={"model_id": model_id, "date": data_iso},
        )
        response.raise_for_status()
        raw = response.content

    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Gerador retornou arquivo invalido")

    if len(raw) > 30 * 1024 * 1024:
        raise RuntimeError("Arquivo de capa excedeu limite")

    with Image.open(io.BytesIO(raw)) as imagem:
        imagem.verify()

    with Image.open(io.BytesIO(raw)) as imagem:
        if imagem.size != (941, 1672):
            raise RuntimeError("Dimensoes da capa incorretas")

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)

    temporario = destino.with_name(destino.name + ".tmp")
    temporario.write_bytes(raw)

    try:
        aplicar_logo(temporario, config)
        os.replace(temporario, destino)
    finally:
        temporario.unlink(missing_ok=True)

    return True
