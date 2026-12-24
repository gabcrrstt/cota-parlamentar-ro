from cota_ro.aggregate import (
    Acumulador,
    media_nacional_por_ano,
    media_nacional_por_categoria,
    media_nacional_por_mes,
    totais_deputado,
)
from cota_ro.parse import le_zip


def acumula(zip_amostra):
    acc = Acumulador("RO")
    acc.add_all(le_zip(zip_amostra))
    return acc


def test_acumulador_separa_a_uf(zip_amostra):
    acc = acumula(zip_amostra)
    assert acc.ndocs == 7
    assert len(acc.docs_uf) == 4
    assert acc.deputados_por_fornecedor["11222333000181"] == {1001, 1002, 1003}


def test_totais_por_mes_categoria_e_fornecedor(zip_amostra):
    acc = acumula(zip_amostra)
    t = totais_deputado(d for d in acc.docs_uf if d.dep_id == 1001)
    assert t["docs"] == 2
    assert t["meses"] == {"2025-03": 1800.5}
    assert t["categorias"]["2025"]["DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR"] == 1500.5
    top = t["fornecedores"]["2025"][0]
    assert top["nome"] == "GRAFICA MODELO LTDA" and top["cnpj"] == "11.222.333/0001-81"


def test_media_nacional(zip_amostra):
    acc = acumula(zip_amostra)
    por_mes = media_nacional_por_mes(acc.dep_mes)
    # março: A=1800.5, B=1000, C=200 -> 3000.5/3 ; abril: B=250, C=900, D=100
    assert por_mes["2025-03"] == round(3000.5 / 3, 2)
    assert por_mes["2025-04"] == round(1250 / 3, 2)
    assert media_nacional_por_ano(acc.dep_cat_ano)[2025] == round(4250.5 / 4, 2)
    cat = media_nacional_por_categoria(acc.dep_cat_ano)[2025]
    assert cat["COMBUSTÍVEIS E LUBRIFICANTES"] == round(850 / 4, 2)  # D, A, B, C (zeros contam)
