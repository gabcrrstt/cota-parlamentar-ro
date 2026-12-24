from datetime import date

from cota_ro import outliers as o
from cota_ro.parse import Despesa


def desp(dep=1, valor=100.0, data=date(2025, 3, 5), cat="X", cnpj="11222333000181", forn="F"):
    return Despesa(
        dep,
        f"D{dep}",
        "RO",
        "P",
        cat,
        forn,
        cnpj,
        "1",
        data.year,
        data.month,
        data,
        valor,
        "https://exemplo/doc",
    )


def test_z_robusto():
    assert round(o.z_robusto(110, 100, 6.745), 2) == 1.0


def test_linhas_de_base_exige_amostra_e_mad_positiva():
    vals = {"A": [100.0 + i % 5 for i in range(40)], "B": [1.0] * 40, "C": [5.0] * 10}
    base = o.linhas_de_base(vals)
    assert set(base) == {"A"}  # B tem MAD 0, C tem amostra pequena
    med, mad, n, p99 = base["A"]
    assert (med, n) == (102.0, 40) and mad > 0 and p99 == 104.0


def test_valor_atipico_so_acima_de_z_p99_e_minimo():
    base = {"X": (200.0, 50.0, 1000, 900.0)}
    docs = [desp(valor=5000.0), desp(valor=800.0), desp(valor=400.0)]
    sinais = o.regra_valor_atipico(docs, base)
    assert [s.despesa.valor for s in sinais] == [5000.0]  # 800 < p99; 400 < mínimo
    assert sinais[0].explicacao.startswith("Fora do padrão, vale conferir")


def test_fornecedor_compartilhado_concentrado_e_categorias_locais():
    docs = [desp(dep=d, cat="DIVULGAÇÃO") for d in (1, 2, 3)]
    nac = {"11222333000181": {1, 2, 3, 9}}
    assert len(o.regra_fornecedor_compartilhado(docs, nac)) == 3  # 3/4 = 75% >= 60%
    assert o.regra_fornecedor_compartilhado(docs, {"11222333000181": set(range(1, 30))}) == []
    locais = [desp(dep=d, cat="COMBUSTÍVEIS E LUBRIFICANTES") for d in (1, 2, 3)]
    assert o.regra_fornecedor_compartilhado(locais, {}) == []
    dois = [desp(dep=d) for d in (1, 2)]
    assert o.regra_fornecedor_compartilhado(dois, {}) == []  # abaixo do mínimo de deputados


def test_fim_de_semana():
    sab, seg = date(2025, 3, 8), date(2025, 3, 10)
    docs = [desp(valor=2000, data=sab), desp(valor=2000, data=seg), desp(valor=50, data=sab)]
    sinais = o.regra_fim_de_semana(docs)
    assert len(sinais) == 1 and "sábado" in sinais[0].explicacao


def test_possivel_repeticao():
    docs = [desp(valor=500), desp(valor=500), desp(valor=500, data=date(2025, 3, 6))]
    assert len(o.regra_possivel_repeticao(docs)) == 1
    assert o.regra_possivel_repeticao([desp(valor=50), desp(valor=50)]) == []


def test_mascara_e_placeholder():
    assert o.mascara_doc("12345678901") == "***.456.789-**"
    assert o.mascara_doc("11222333000181") == "11.222.333/0001-81"
    assert not o.cnpj_valido_para_regra("00000000000006")
    assert not o.cnpj_valido_para_regra("")
