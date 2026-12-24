"""Gera docs/data/*.json a partir dos arquivos anuais da CEAP.

Uso: python -m cota_ro.build [--uf RO] [--anos 2025 2026] [--out docs/data]
Se a fonte estiver fora do ar, mantém os JSON anteriores e só atualiza status.json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from . import fetch
from .aggregate import (
    Acumulador,
    media_nacional_por_ano,
    media_nacional_por_categoria,
    media_nacional_por_mes,
    totais_deputado,
)
from .outliers import linhas_de_base, mascara_doc, todos_os_sinais
from .parse import le_zip

FONTES = [
    {
        "nome": "Cota para o Exercício da Atividade Parlamentar (CEAP) — arquivos anuais",
        "url": "https://www.camara.leg.br/transparencia/gastos-parlamentares",
    },
    {
        "nome": "API de Dados Abertos da Câmara dos Deputados",
        "url": "https://dadosabertos.camara.leg.br",
    },
]


def monta(uf: str, arquivos: dict[int, Path], atuais: list[dict]) -> tuple[dict, dict]:
    acc = Acumulador(uf)
    for ano in sorted(arquivos):
        acc.add_all(le_zip(arquivos[ano]))

    base = linhas_de_base(acc.valores_categoria)
    sinais = todos_os_sinais(acc.docs_uf, base, acc.deputados_por_fornecedor)

    por_dep = defaultdict(list)
    for d in acc.docs_uf:
        por_dep[d.dep_id].append(d)
    ativos = {d["id"] for d in atuais}
    sinais_por_dep = defaultdict(int)
    for s in sinais:
        sinais_por_dep[s.dep_id] += 1

    deputados = []
    for dep_id, docs in por_dep.items():
        ultimo = max(docs, key=lambda d: (d.ano, d.mes))
        deputados.append(
            {
                "id": dep_id,
                "nome": ultimo.nome,
                "partido": ultimo.partido,
                "em_exercicio": dep_id in ativos,
                "perfil": f"https://www.camara.leg.br/deputado/{dep_id}",
                "sinais": sinais_por_dep[dep_id],
                **totais_deputado(docs),
            }
        )
    deputados.sort(key=lambda d: -sum(d["meses"].values()))

    resumo = {
        "uf": uf,
        "anos": sorted(arquivos),
        "documentos_nacionais": acc.ndocs,
        "documentos_uf": len(acc.docs_uf),
        "nacional": {
            "media_por_mes": media_nacional_por_mes(acc.dep_mes),
            "media_por_ano": {
                str(a): v for a, v in media_nacional_por_ano(acc.dep_cat_ano).items()
            },
            "media_por_categoria": {
                str(a): c for a, c in media_nacional_por_categoria(acc.dep_cat_ano).items()
            },
        },
        "deputados": deputados,
        "fontes": FONTES,
    }
    sinais_json = {
        "aviso": "Sinais estatísticos, não acusações: fora do padrão, vale conferir.",
        "sinais": [
            {
                "regra": s.regra,
                "dep_id": s.dep_id,
                "explicacao": s.explicacao,
                "data": s.despesa.data.isoformat() if s.despesa.data else None,
                "ano": s.despesa.ano,
                "categoria": s.despesa.categoria,
                "fornecedor": s.despesa.fornecedor,
                "cnpj": mascara_doc(s.despesa.cnpj),
                "valor": s.despesa.valor,
                "url": s.despesa.url or None,
            }
            for s in sinais
        ],
    }
    return resumo, sinais_json


def escreve(out: Path, resumo: dict, sinais: dict, status: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for nome, obj in (("resumo", resumo), ("sinais", sinais), ("status", status)):
        (out / f"{nome}.json").write_text(
            json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
        )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--uf", default=os.environ.get("COTA_UF", "RO"))
    hoje = datetime.now(UTC).year
    ap.add_argument("--anos", type=int, nargs="+", default=[hoje - 1, hoje])
    ap.add_argument("--out", type=Path, default=Path("docs/data"))
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    a = ap.parse_args(argv)

    agora = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        arquivos = {ano: fetch.baixa_ano(ano, a.cache) for ano in a.anos}
        atuais = fetch.deputados_da_uf(a.uf)
        resumo, sinais = monta(a.uf, arquivos, atuais)
    except Exception as e:  # fonte fora do ar: mantém os dados anteriores
        print(f"AVISO: falha ao atualizar ({e!r}); mantendo dados anteriores.", file=sys.stderr)
        antigo = a.out / "status.json"
        prev = json.loads(antigo.read_text()) if antigo.exists() else {}
        a.out.mkdir(parents=True, exist_ok=True)
        antigo.write_text(
            json.dumps(
                {
                    "ok": False,
                    "atualizado_em": prev.get("atualizado_em"),
                    "ultima_tentativa": agora,
                    "erro": type(e).__name__,
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        return 0
    escreve(a.out, resumo, sinais, {"ok": True, "atualizado_em": agora, "ultima_tentativa": agora})
    print(f"OK: {resumo['documentos_uf']} documentos de {a.uf}, {len(sinais['sinais'])} sinais.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
