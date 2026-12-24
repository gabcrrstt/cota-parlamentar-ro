"""Regras simples e explicáveis de "fora do padrão, vale conferir".

Nenhuma regra afirma irregularidade: são sinais estatísticos para quem quiser conferir o
documento original. Todos os limiares ficam nas constantes abaixo.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .parse import Despesa

Z_MIN = 3.5  # limiar clássico de Iglewicz-Hoaglin para z robusto
VALOR_MIN_Z = 500.0  # ignora valores pequenos mesmo que a categoria seja homogênea
MIN_AMOSTRA = 30  # documentos nacionais mínimos na categoria para ter linha de base
FDS_VALOR_MIN = 1000.0
FORNECEDOR_MIN_DEPUTADOS = 3
FORNECEDOR_CONCENTRACAO_MIN = 0.6
# Categorias em que é normal vários deputados da mesma UF usarem o mesmo fornecedor local
# (posto, hotel, restaurante, operadora); a regra de fornecedor compartilhado as ignora.
CATEGORIAS_LOCAIS = (
    "COMBUSTÍVEIS",
    "HOSPEDAGEM",
    "ALIMENTAÇÃO",
    "TELEFONIA",
    "TÁXI",
    "PASSAGE",
    "SERVIÇOS POSTAIS",
    "MANUTENÇÃO DE ESCRITÓRIO",
)
PERCENTIL_MIN = 0.99
REPETICAO_VALOR_MIN = 200.0

PREFIXO = "Fora do padrão, vale conferir: "


@dataclass(frozen=True, slots=True)
class Sinal:
    regra: str
    dep_id: int
    explicacao: str
    despesa: Despesa
    score: float = 0.0


def categoria_local(categoria: str) -> bool:
    return any(k in categoria for k in CATEGORIAS_LOCAIS)


def mascara_doc(digitos: str) -> str:
    """CPF (11 dígitos) é mascarado; CNPJ (14) é formatado. Outros tamanhos ficam como vieram."""
    if len(digitos) == 11:
        return f"***.{digitos[3:6]}.{digitos[6:9]}-**"
    if len(digitos) == 14:
        d = digitos
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return digitos


def cnpj_valido_para_regra(digitos: str) -> bool:
    """Descarta vazio e placeholders como 000.000.000/0000-6."""
    return len(digitos) in (11, 14) and len(set(digitos[:-2])) > 1


def z_robusto(x: float, mediana: float, mad: float) -> float:
    """z modificado = 0,6745 * (x - mediana) / MAD."""
    return 0.6745 * (x - mediana) / mad


def linhas_de_base(valores_por_categoria: Mapping[str, Iterable[float]]):
    """{categoria: (mediana, MAD, n, p99)} só para categorias com amostra e MAD > 0."""
    base = {}
    for cat, vals in valores_por_categoria.items():
        v = [x for x in vals if x > 0]
        if len(v) < MIN_AMOSTRA:
            continue
        med = statistics.median(v)
        mad = statistics.median(abs(x - med) for x in v)
        if mad > 0:
            v.sort()
            p99 = v[min(len(v) - 1, int(len(v) * PERCENTIL_MIN))]
            base[cat] = (med, mad, len(v), p99)
    return base


def regra_valor_atipico(despesas: Iterable[Despesa], base) -> list[Sinal]:
    out = []
    for d in despesas:
        if d.categoria not in base or d.valor < VALOR_MIN_Z:
            continue
        med, mad, n, p99 = base[d.categoria]
        z = z_robusto(d.valor, med, mad)
        if z >= Z_MIN and d.valor >= p99:
            out.append(
                Sinal(
                    "valor_atipico",
                    d.dep_id,
                    f"{PREFIXO}valor de R$ {d.valor:,.2f} em '{d.categoria}', bem acima do "
                    f"típico nacional da categoria (mediana R$ {med:,.2f}; z robusto {z:.1f}; "
                    f"acima do percentil 99, R$ {p99:,.2f}; {n} documentos de comparação).",
                    d,
                    round(z, 2),
                )
            )
    return out


def regra_fornecedor_compartilhado(
    despesas: Iterable[Despesa], deputados_por_fornecedor_nacional: Mapping[str, set[int]]
) -> list[Sinal]:
    """Fornecedor usado por vários deputados da UF e quase só por eles no país."""
    ro: dict[str, set[int]] = defaultdict(set)
    docs: dict[str, list[Despesa]] = defaultdict(list)
    for d in despesas:
        if cnpj_valido_para_regra(d.cnpj) and not categoria_local(d.categoria):
            ro[d.cnpj].add(d.dep_id)
            docs[d.cnpj].append(d)
    out = []
    for cnpj, deps in ro.items():
        total = len(deputados_por_fornecedor_nacional.get(cnpj, deps))
        concentracao = len(deps) / total
        if len(deps) >= FORNECEDOR_MIN_DEPUTADOS and concentracao >= FORNECEDOR_CONCENTRACAO_MIN:
            for dep in sorted(deps):
                meus = [x for x in docs[cnpj] if x.dep_id == dep]
                maior = max(meus, key=lambda x: x.valor)
                out.append(
                    Sinal(
                        "fornecedor_compartilhado",
                        dep,
                        f"{PREFIXO}o fornecedor {maior.fornecedor} ({mascara_doc(cnpj)}) "
                        f"aparece em despesas de {len(deps)} deputados da UF, e {concentracao:.0%}"
                        f" dos deputados que o usaram no país são dessa UF. Maior documento deste "
                        f"deputado: R$ {maior.valor:,.2f}.",
                        maior,
                        round(sum(x.valor for x in meus), 2),
                    )
                )
    return out


def regra_fim_de_semana(despesas: Iterable[Despesa]) -> list[Sinal]:
    out = []
    for d in despesas:
        if d.data and d.data.weekday() >= 5 and d.valor >= FDS_VALOR_MIN:
            dia = "sábado" if d.data.weekday() == 5 else "domingo"
            out.append(
                Sinal(
                    "fim_de_semana",
                    d.dep_id,
                    f"{PREFIXO}documento de R$ {d.valor:,.2f} emitido em {dia} "
                    f"({d.data.strftime('%d/%m/%Y')}). Pode ser normal (ex.: viagem), mas "
                    f"vale ver o comprovante.",
                    d,
                    d.valor,
                )
            )
    return out


def regra_possivel_repeticao(despesas: Iterable[Despesa]) -> list[Sinal]:
    grupos: dict[tuple, list[Despesa]] = defaultdict(list)
    for d in despesas:
        if d.data and d.valor >= REPETICAO_VALOR_MIN and cnpj_valido_para_regra(d.cnpj):
            grupos[(d.dep_id, d.cnpj, d.data, d.valor)].append(d)
    out = []
    for g in grupos.values():
        if len(g) >= 2:
            d = g[0]
            out.append(
                Sinal(
                    "possivel_repeticao",
                    d.dep_id,
                    f"{PREFIXO}{len(g)} documentos do mesmo fornecedor ({d.fornecedor}), "
                    f"na mesma data ({d.data.strftime('%d/%m/%Y')}) e com o mesmo valor "
                    f"(R$ {d.valor:,.2f}). Podem ser compras distintas.",
                    d,
                    d.valor * len(g),
                )
            )
    return out


def todos_os_sinais(despesas: list[Despesa], base, fornecedores_nacionais) -> list[Sinal]:
    sinais = (
        regra_valor_atipico(despesas, base)
        + regra_fornecedor_compartilhado(despesas, fornecedores_nacionais)
        + regra_fim_de_semana(despesas)
        + regra_possivel_repeticao(despesas)
    )
    return sorted(sinais, key=lambda s: (s.regra, -s.score))
