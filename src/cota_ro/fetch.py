"""Download dos arquivos anuais da CEAP, com User-Agent identificado e pausa entre pedidos."""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

BASE = "https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip"
API = "https://dadosabertos.camara.leg.br/api/v2/deputados?siglaUf={uf}&itens=100"
UA = "cota-parlamentar-ro (+https://github.com/gabcrrstt/cota-parlamentar-ro)"
PAUSA_S = 2.0


def _get(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def baixa_ano(ano: int, cache: Path) -> Path:
    cache.mkdir(parents=True, exist_ok=True)
    destino = cache / f"Ano-{ano}.csv.zip"
    destino.write_bytes(_get(BASE.format(ano=ano)))
    time.sleep(PAUSA_S)
    return destino


def deputados_da_uf(uf: str) -> list[dict]:
    """Deputados em exercício na UF (API de dados abertos). Usado para a lista atual."""
    dados = json.loads(_get(API.format(uf=uf)))["dados"]
    time.sleep(PAUSA_S)
    return [{"id": d["id"], "nome": d["nome"], "partido": d["siglaPartido"]} for d in dados]
