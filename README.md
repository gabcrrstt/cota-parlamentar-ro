# 🏛️ Cota Parlamentar RO

Quanto os deputados federais de Rondônia gastam da cota parlamentar (CEAP), em quê, com quem, e como isso se compara à média nacional. Atualizado toda semana, sem servidor.

[![CI](https://github.com/gabcrrstt/cota-parlamentar-ro/actions/workflows/ci.yml/badge.svg)](https://github.com/gabcrrstt/cota-parlamentar-ro/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Site](https://img.shields.io/badge/site-HTML%20%2B%20JS%20puro-2dd4bf)
![Licença](https://img.shields.io/badge/licença-MIT-a78bfa)

**🔗 Demo: https://gabcrrstt.github.io/cota-parlamentar-ro/**

<p>
  <img src="docs/img/home.png" alt="Tela inicial no celular" width="300">
  <img src="docs/img/detalhe.png" alt="Detalhe de um deputado: meses, categorias, fornecedores" width="300">
</p>

## 📌 Sobre

A Câmara dos Deputados publica cada nota fiscal paga com a Cota para o Exercício da Atividade Parlamentar (CEAP), mas os arquivos são enormes (milhares de linhas por ano) e pouco amigáveis. Este projeto lê esses dados abertos, filtra os deputados de Rondônia e mostra o resultado de forma que dê para entender no celular.

> **Aviso importante.** Os itens marcados como *“fora do padrão, vale conferir”* vêm de regras estatísticas simples. Eles **não indicam irregularidade nem culpa**: apenas apontam documentos que merecem uma olhada no comprovante original, cujo link aparece em cada item. Gastos incomuns têm, muitas vezes, explicações perfeitamente normais.

## ✨ Funcionalidades

- Total por deputado, por **mês** (gráfico com a média nacional sobreposta) e por **categoria** (com marca da média nacional).
- **Principais fornecedores** (CNPJ; CPF de pessoa física é mascarado).
- Comparação com a **média nacional por deputado** no ano.
- **Itens fora do padrão, vale conferir**, com a explicação da regra e o **link do comprovante original** na Câmara.
- Falha da fonte não apaga nada: o site mantém os últimos dados bons e mostra “atualizado em …” honestamente.

## 🚦 Regras de sinais

Todas ficam em [`src/cota_ro/outliers.py`](src/cota_ro/outliers.py), com os limiares em constantes no topo.

| Regra | O que sinaliza |
|---|---|
| Valor acima do típico | z robusto (mediana/MAD, comparando com **todos os deputados do país** na mesma categoria) ≥ 3,5, valor ≥ percentil 99 da categoria e ≥ R$ 500. Categorias com menos de 30 documentos ou MAD = 0 ficam de fora. |
| Fornecedor compartilhado | Fornecedor usado por ≥ 3 deputados de RO, em que ≥ 60% dos deputados que o usaram no país são de RO. Ignora categorias em que é normal usar fornecedor local (combustível, hospedagem, alimentação, telefonia, táxi, passagens, correios, manutenção de escritório). |
| Fim de semana | Documento ≥ R$ 1.000 emitido em sábado ou domingo. |
| Possível repetição | ≥ 2 documentos do mesmo deputado, fornecedor, data e valor (≥ R$ 200). |

O valor usado é `vlrDocumento − vlrGlosa`: nos arquivos da Câmara (e na API) o campo `vlrLiquido` vem com sinal negativo, o que confirmei nos dados.

## 🏗 Arquitetura

```mermaid
flowchart LR
  A[Câmara: Ano-YYYY.csv.zip] --> B[fetch.py]
  API[API /deputados?siglaUf=RO] --> B
  B --> C[parse.py]
  C --> D[aggregate.py: média nacional + totais RO]
  D --> E[outliers.py: regras]
  E --> F[docs/data/*.json]
  F --> G[docs/: site estático]
  G --> H[GitHub Pages]
```

Um workflow semanal baixa os dois últimos anos, gera `docs/data/resumo.json`, `sinais.json` e `status.json`, faz commit e publica o `docs/` no Pages.

## 🛠 Tecnologias

Python 3.12 (somente biblioteca padrão em produção), pytest, ruff, HTML/CSS/JS puro, GitHub Actions e GitHub Pages.

## ▶ Como rodar

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m cota_ro.build
python3 -m http.server 8000 --bind 127.0.0.1 -d docs
```

O segundo comando baixa os arquivos e gera `docs/data/*.json`; o terceiro serve o site em http://127.0.0.1:8000. Outra UF ou outros anos: `python -m cota_ro.build --uf AC --anos 2024 2025`.

## 🧪 Testes

```bash
.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/pytest -q
```

16 testes cobrem o parsing (valores, datas, linhas de liderança ignoradas, glosa), as agregações (mês, categoria, fornecedor, média nacional), cada regra de sinal e o comportamento com a fonte fora do ar. Os testes usam uma amostra **fictícia** em `tests/fixtures/`, sem chamadas à rede.

## 📂 Estrutura

```
src/cota_ro/   parse.py, aggregate.py, outliers.py, fetch.py, build.py
tests/         testes + fixtures fictícias
docs/          site estático (index.html, app.js, style.css) e docs/data/*.json
.github/       ci.yml, update.yml (semanal + Pages)
```

## 📚 Fontes e licença dos dados

- [Gastos parlamentares (CEAP), Câmara dos Deputados](https://www.camara.leg.br/transparencia/gastos-parlamentares): arquivos `Ano-YYYY.csv.zip`.
- [API de Dados Abertos da Câmara](https://dadosabertos.camara.leg.br): lista de deputados em exercício.

Dados públicos; os pedidos usam User-Agent identificado e pausa entre downloads. Código sob licença MIT.

## 🗺 Próximos passos

- Senadores (CEAPS, dados abertos do Senado).
- Modelo opcional (IsolationForest) comparado às regras, só se melhorar de forma mensurável.
- Mais UFs pelo mesmo pipeline (`--uf` já existe; falta a interface).

## 👩‍💻 Autora

**Gabrielly Cristine**, desenvolvedora em Porto Velho (RO). [Portfólio](https://gabcrrstt.github.io/) · [GitHub](https://github.com/gabcrrstt)

<details>
<summary>🇬🇧 English summary</summary>

Static dashboard of the CEAP expense quota of Rondônia's federal deputies (Brazil), built from the Chamber of Deputies' open data. It shows totals by month and category, top suppliers, comparison with the national average, and items that are "out of pattern, worth checking" (robust z-score per category, shared suppliers, weekend receipts, possible repeats), always neutral and linked to the original receipt. A weekly GitHub Action fetches the data, rebuilds JSON and deploys to GitHub Pages. Python standard library + pytest (16 tests), plain HTML/JS front end.
</details>
