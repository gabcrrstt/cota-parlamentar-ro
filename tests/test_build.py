import json

from cota_ro import build, fetch


def test_monta_gera_resumo_e_sinais_neutros(zip_amostra):
    resumo, sinais = build.monta("RO", {2025: zip_amostra}, [{"id": 1001}])
    assert resumo["documentos_uf"] == 4 and resumo["anos"] == [2025]
    nomes = {d["nome"]: d for d in resumo["deputados"]}
    assert nomes["Deputada Ficticia A"]["em_exercicio"] is True
    assert nomes["Deputado Ficticio B"]["em_exercicio"] is False
    assert "Ficticio C" not in " ".join(nomes)  # outra UF
    assert all("fora do padrão" in s["explicacao"].lower() for s in sinais["sinais"])


def test_fonte_fora_do_ar_mantem_dados_anteriores(tmp_path, monkeypatch):
    (tmp_path / "resumo.json").write_text('{"antigo": true}')
    (tmp_path / "status.json").write_text(
        '{"ok": true, "atualizado_em": "2025-01-01T00:00:00+00:00"}'
    )

    def falha(*a, **k):
        raise OSError("sem rede")

    monkeypatch.setattr(fetch, "baixa_ano", falha)
    assert build.main(["--anos", "2025", "--out", str(tmp_path), "--cache", str(tmp_path)]) == 0
    assert json.loads((tmp_path / "resumo.json").read_text()) == {"antigo": True}
    st = json.loads((tmp_path / "status.json").read_text())
    assert st["ok"] is False and st["atualizado_em"] == "2025-01-01T00:00:00+00:00"
