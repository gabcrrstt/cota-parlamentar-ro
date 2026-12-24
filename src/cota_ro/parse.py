"""Leitura dos arquivos anuais da CEAP (Ano-YYYY.csv.zip) da Câmara dos Deputados."""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Despesa:
    dep_id: int
    nome: str
    uf: str
    partido: str
    categoria: str
    fornecedor: str
    cnpj: str  # só dígitos
    numero: str
    ano: int
    mes: int
    data: date | None
    valor: float  # valor do documento menos a glosa (veja parse_valor)
    url: str


def parse_valor(texto: str | None) -> float:
    """Converte '1234.5' ou '1234,5' em float; vazio vira 0.

    O campo vlrLiquido dos arquivos da Câmara vem com sinal negativo (confirmado no CSV e na
    API), então o valor efetivo usado aqui é vlrDocumento - vlrGlosa.
    """
    t = (texto or "").strip()
    if not t:
        return 0.0
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def parse_data(texto: str | None) -> date | None:
    t = (texto or "").strip()
    if not t:
        return None
    try:
        return datetime.fromisoformat(t).date()
    except ValueError:
        return None


def normaliza_categoria(texto: str) -> str:
    return " ".join(texto.replace(" ,", ",").split()).rstrip(". ").strip()


def so_digitos(texto: str | None) -> str:
    return "".join(c for c in (texto or "") if c.isdigit())


def url_https(url: str) -> str:
    return "https://" + url[len("http://") :] if url.startswith("http://") else url


def linha_para_despesa(row: dict[str, str]) -> Despesa | None:
    """Converte uma linha do CSV. Devolve None para linhas sem deputado identificado
    (por exemplo, gastos de lideranças, que vêm com UF 'NA' e sem ideCadastro)."""
    try:
        dep_id = int(row["ideCadastro"])
        ano = int(row["numAno"])
        mes = int(row["numMes"])
    except (KeyError, ValueError):
        return None
    valor = parse_valor(row.get("vlrDocumento")) - parse_valor(row.get("vlrGlosa"))
    return Despesa(
        dep_id=dep_id,
        nome=row.get("txNomeParlamentar", "").strip(),
        uf=row.get("sgUF", "").strip(),
        partido=row.get("sgPartido", "").strip(),
        categoria=normaliza_categoria(row.get("txtDescricao", "")),
        fornecedor=" ".join(row.get("txtFornecedor", "").split()),
        cnpj=so_digitos(row.get("txtCNPJCPF")),
        numero=row.get("txtNumero", "").strip(),
        ano=ano,
        mes=mes,
        data=parse_data(row.get("datEmissao")),
        valor=round(valor, 2),
        url=url_https(row.get("urlDocumento", "").strip()),
    )


def le_despesas(fonte: io.TextIOBase) -> Iterator[Despesa]:
    for row in csv.DictReader(fonte, delimiter=";"):
        d = linha_para_despesa(row)
        if d is not None:
            yield d


def le_zip(caminho: Path) -> Iterator[Despesa]:
    with zipfile.ZipFile(caminho) as z:
        nome = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(nome) as f:
            yield from le_despesas(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
