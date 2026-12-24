from datetime import date

from cota_ro.parse import (
    le_zip,
    normaliza_categoria,
    parse_data,
    parse_valor,
    so_digitos,
    url_https,
)


def test_parse_valor_aceita_ponto_virgula_e_vazio():
    assert parse_valor("1234.5") == 1234.5
    assert parse_valor("1.234,50") == 1234.5
    assert parse_valor("") == 0.0
    assert parse_valor(None) == 0.0


def test_parse_data():
    assert parse_data("2025-03-04T10:00:00") == date(2025, 3, 4)
    assert parse_data("") is None
    assert parse_data("lixo") is None


def test_normaliza_categoria_e_documentos():
    assert (
        normaliza_categoria("HOSPEDAGEM ,EXCETO DO PARLAMENTAR.")
        == "HOSPEDAGEM,EXCETO DO PARLAMENTAR"
    )
    assert so_digitos("11.222.333/0001-81") == "11222333000181"
    assert url_https("http://x.gov.br/a") == "https://x.gov.br/a"


def test_le_zip_ignora_liderancas_e_usa_valor_menos_glosa(zip_amostra):
    docs = list(le_zip(zip_amostra))
    assert len(docs) == 7  # a linha LID.GOV-CD (sem ideCadastro) fica de fora
    b = next(d for d in docs if d.numero == "3")
    assert b.valor == 1000.0  # 1200 - glosa 200, apesar de vlrLiquido vir negativo
    assert b.uf == "RO" and b.dep_id == 1002
    assert b.url.startswith("https://")
    assert next(d for d in docs if d.numero == "4").url == ""
