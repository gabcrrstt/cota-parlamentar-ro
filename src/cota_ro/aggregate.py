"""Agregações: totais por deputado/mês/categoria, top fornecedores e média nacional."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

from .outliers import mascara_doc
from .parse import Despesa


def ym(d: Despesa) -> str:
    return f"{d.ano:04d}-{d.mes:02d}"


@dataclass
class Acumulador:
    """Passa uma vez pelo arquivo nacional guardando só o necessário.

    Os documentos completos são mantidos apenas para a UF analisada.
    """

    uf: str
    docs_uf: list[Despesa] = field(default_factory=list)
    dep_mes: dict[tuple[int, str], float] = field(default_factory=lambda: defaultdict(float))
    dep_cat_ano: dict[tuple[int, int, str], float] = field(
        default_factory=lambda: defaultdict(float)
    )
    valores_categoria: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    deputados_por_fornecedor: dict[str, set[int]] = field(default_factory=lambda: defaultdict(set))
    ndocs: int = 0

    def add(self, d: Despesa) -> None:
        self.ndocs += 1
        self.dep_mes[(d.dep_id, ym(d))] += d.valor
        self.dep_cat_ano[(d.dep_id, d.ano, d.categoria)] += d.valor
        self.valores_categoria[d.categoria].append(d.valor)
        if d.cnpj:
            self.deputados_por_fornecedor[d.cnpj].add(d.dep_id)
        if d.uf == self.uf:
            self.docs_uf.append(d)

    def add_all(self, despesas: Iterable[Despesa]) -> None:
        for d in despesas:
            self.add(d)


def media_nacional_por_mes(dep_mes: dict[tuple[int, str], float]) -> dict[str, float]:
    """Média, por deputado com algum gasto no mês, do total gasto no mês."""
    soma: dict[str, float] = defaultdict(float)
    n: dict[str, int] = defaultdict(int)
    for (_, mes), v in dep_mes.items():
        soma[mes] += v
        n[mes] += 1
    return {m: round(soma[m] / n[m], 2) for m in sorted(soma)}


def media_nacional_por_categoria(
    dep_cat_ano: dict[tuple[int, int, str], float],
) -> dict[int, dict[str, float]]:
    """Por ano: média, entre todos os deputados com algum gasto no ano, do total por categoria
    (quem não gastou na categoria entra com zero)."""
    deps_ano: dict[int, set[int]] = defaultdict(set)
    soma: dict[int, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for (dep, ano, cat), v in dep_cat_ano.items():
        deps_ano[ano].add(dep)
        soma[ano][cat] += v
    return {
        ano: {c: round(v / len(deps_ano[ano]), 2) for c, v in sorted(cats.items())}
        for ano, cats in soma.items()
    }


def media_nacional_por_ano(dep_cat_ano) -> dict[int, float]:
    total: dict[int, float] = defaultdict(float)
    deps: dict[int, set[int]] = defaultdict(set)
    for (dep, ano, _), v in dep_cat_ano.items():
        total[ano] += v
        deps[ano].add(dep)
    return {a: round(total[a] / len(deps[a]), 2) for a in sorted(total)}


def totais_deputado(docs: Iterable[Despesa]) -> dict:
    """Totais de um deputado: por mês, por ano/categoria e top fornecedores por ano."""
    meses: dict[str, float] = defaultdict(float)
    cats: dict[int, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    forn: dict[int, dict[str, dict]] = defaultdict(dict)
    n = 0
    for d in docs:
        n += 1
        meses[ym(d)] += d.valor
        cats[d.ano][d.categoria] += d.valor
        chave = d.cnpj or d.fornecedor
        f = forn[d.ano].setdefault(
            chave,
            {"cnpj": mascara_doc(d.cnpj), "nome": d.fornecedor, "total": 0.0, "docs": 0},
        )
        f["total"] += d.valor
        f["docs"] += 1
    return {
        "docs": n,
        "meses": {m: round(v, 2) for m, v in sorted(meses.items())},
        "categorias": {
            str(a): {c: round(v, 2) for c, v in sorted(cs.items(), key=lambda kv: -kv[1])}
            for a, cs in sorted(cats.items())
        },
        "fornecedores": {
            str(a): [
                {**f, "total": round(f["total"], 2)}
                for f in sorted(fs.values(), key=lambda f: -f["total"])[:10]
            ]
            for a, fs in sorted(forn.items())
        },
    }
