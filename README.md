# 🚀 Deploy Diário

[![Coleta diária](https://github.com/geovanavenera/deploy-diario/actions/workflows/coleta_diaria.yml/badge.svg)](https://github.com/geovanavenera/deploy-diario/actions/workflows/coleta_diaria.yml)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)
![pytest](https://img.shields.io/badge/testes-pytest%20%2B%20SQL-0A9EDC?logo=pytest&logoColor=white)

Agregador de oportunidades com prazo (eventos, hackathons, bootcamps) para a comunidade dev brasileira. Projeto de portfólio de Engenharia de Dados.

## 🏗️ Arquitetura

```mermaid
flowchart LR
    A[🌐 Fontes] --> B[📥 Ingestão]
    B --> C[🥉 Bronze<br/>arquivos crus]
    C --> D[🥈 Silver<br/>silver.eventos]
    D --> E[🥇 Gold<br/>tabelas + views]
    E --> F[💻 Site]
    T{{🧪 Testes SQL}} -. protegem .-> E
```

| Camada | Onde | O que faz |
|---|---|---|
| 📥 Ingestão | `pipeline/ingestion/` | Busca o dado cru de cada fonte |
| 🥉 Bronze | `data/bronze/<fonte>/<data>/` | Guarda cada coleta como veio (fora do git) |
| 🥈 Silver | `pipeline/silver/` | Limpa e padroniza; grava com upsert, nunca apaga |
| 🥇 Gold | `sql/003_carga_gold.sql` + views em `sql/004` | O que o site lê; só grava se os testes passarem |

As fontes são independentes: se uma cair, a Silver dela é refeita com a Bronze que já existe e as outras seguem.

## 📡 Fontes

| Fonte | Coleta | Filtro |
|---|---|---|
| [Agenda Tech Brasil](https://agenda-tech-brasil-site.js.org) | API JSON | todos os eventos |
| [dev.events](https://dev.events) | páginas do Brasil + ICS de cada evento | só eventos no Brasil |

## 🧪 Qualidade dos dados

| | Onde | Se encontrar problema |
|---|---|---|
| ✅ Testes | `sql/testes/` | a carga da Gold é **desfeita** |
| ⚠️ Avisos | `sql/avisos/` | só aparece no log |
| 🐍 pytest | `tests/` | o pipeline nem roda (no Actions) |

Os testes rodam **na mesma transação** da carga: dado ruim nunca chega ao site.
Eles checam datas invertidas, duplicados, campos obrigatórios, Silver e Gold em sincronia e evento passado na lista do site.

## 🧭 Decisões

<details>
<summary><b>🚫 Nunca inventar dado</b></summary>

O que a fonte não informa (prazo de inscrição, estado) fica vazio. Toda oportunidade guarda a fonte e o link original. A Silver guarda o que a fonte mandou; a limpeza para exibição é toda na Gold.
</details>

<details>
<summary><b>📅 Quando um evento "já aconteceu"</b></summary>

Quando a data de fim (ou, sem fim, a de início) é anterior a hoje, no fuso de São Paulo. Evento em andamento continua na lista, com `em_andamento = true`.
</details>

<details>
<summary><b>🏙️ Cidades com acento e UF</b></summary>

A tabela `gold.ref_cidades` traduz o nome que chega para o nome de exibição:

| chega | vira |
|---|---|
| `Sao Paulo` | São Paulo / SP |
| `Brasilia` | Brasília / DF |
| `Setor Leste Universitario` | Goiânia / GO |

A UF que a fonte já manda nunca é trocada. Cidade fora do mapa fica como veio e gera um aviso.
</details>

<details>
<summary><b>🔁 Mesmo evento em duas fontes</b></summary>

As duas linhas ficam na Gold; o site mostra uma só (`gold.vw_oportunidades_unicas`).

- **Mesmo evento** = nome + data de início + cidade, normalizados.
- **Vence** a fonte com menor `priority`: hoje o dev.events, que traz a data de fim real.

**Caso conhecido:** o dev.events tem "Agile Trends 2027" e "Trends São Paulo 2027" na mesma data e cidade. Parecem o mesmo evento, mas os nomes são diferentes e juntar só por data + cidade uniria eventos distintos. Ficam os dois.
</details>

<details>
<summary><b>💾 Silver com upsert</b></summary>

Evento novo entra, evento existente é atualizado, nada é apagado. Assim um evento que sai da página da fonte (porque já aconteceu) continua no histórico.
</details>

## ▶️ Como rodar

```bash
# 1. Ambiente e bibliotecas
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Conexão: arquivo .env na raiz (fica fora do git)
echo 'DATABASE_URL=postgresql://usuario:senha@host/banco?sslmode=require' > .env

# 3. Pipeline completo e testes
python -m pipeline.run
python -m pytest
```

<details>
<summary><b>🗄️ Preparar o banco (uma vez)</b></summary>

Rode no banco, nesta ordem:

| # | Arquivo | Cria |
|---|---|---|
| 1 | `sql/002_schema_gold.sql` | tabelas da Gold e fontes |
| 2 | `sql/006_normalizar.sql` | extensão `unaccent` e `gold.normalizar()` |
| 3 | `sql/007_ref_cidades.sql` | mapa de cidades |
| 4 | `sql/008_fontes_prioridade.sql` | prioridade das fontes |
| 5 | `sql/004_views_site.sql` | views do site |

A Silver (`001` e `005`) é criada pelo próprio pipeline.
</details>

## ⏰ Execução diária

O workflow [`coleta_diaria.yml`](.github/workflows/coleta_diaria.yml) roda no GitHub Actions **todo dia às 6h23 (Brasília)** ou pelo botão **Run workflow**:

`pytest` → `python -m pipeline.run` (banco via secret `DATABASE_URL`) → Bronze do dia guardada como artifact por 90 dias.

## 🗺️ Próximos passos

- [x] Agendar a execução diária
- [x] Juntar eventos repetidos entre fontes
- [ ] API (FastAPI) lendo a Gold e o site
- [ ] Fontes de notícias (RSS) e Luma
- [ ] dbt para as transformações e Docker
