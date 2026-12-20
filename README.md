# Deploy Diário

[![Coleta diária](https://github.com/geovanavenera/deploy-diario/actions/workflows/coleta_diaria.yml/badge.svg)](https://github.com/geovanavenera/deploy-diario/actions/workflows/coleta_diaria.yml)

Agregador de oportunidades com prazo (eventos, hackathons, bootcamps) e, em breve, notícias de tecnologia para a comunidade dev brasileira. Projeto de portfólio de Engenharia de Dados.

## Arquitetura

Pipeline em camadas (medalhão), em Python, com banco PostgreSQL no [Neon](https://neon.tech):

```
fontes ──► Ingestão ──► Bronze ──► Silver ──► Gold ──► site
           (busca)     (cru, em   (limpa,     (tabelas e views
                        arquivo)   padroniza)  que o site lê)
```

| Camada | Onde | O que faz |
|---|---|---|
| Ingestão | `pipeline/ingestion/` | Uma função por fonte: só busca e devolve o dado cru. |
| Bronze | `data/bronze/<fonte>/<data>/` | Guarda a resposta crua de cada coleta (fora do git). |
| Silver | `pipeline/silver/` → `silver.eventos` | Limpa, padroniza e grava com upsert: nada é apagado. |
| Gold | `sql/003_carga_gold.sql` → `gold.*` | Tabelas e views do site. Só grava se os testes de qualidade passarem. |

`pipeline/run.py` orquestra tudo. As fontes são independentes: se a coleta de uma falhar, a Silver dela é refeita com o que já está na Bronze e as outras seguem.

### Fontes

| Fonte | Como é coletada |
|---|---|
| [Agenda Tech Brasil](https://agenda-tech-brasil-site.js.org) | API JSON (histórico completo a cada coleta) |
| [dev.events](https://dev.events) | Páginas do Brasil + arquivo ICS de cada evento; só eventos no Brasil |

### Qualidade dos dados

- **Nunca inventar dado:** o que a fonte não informa (prazo de inscrição, estado) fica vazio.
- Toda oportunidade guarda a fonte e o link original.
- A carga da Gold e os testes de `sql/testes/` rodam **na mesma transação**: se algum teste encontrar problema (datas invertidas, duplicados, campos obrigatórios vazios, Silver e Gold fora de sincronia…), a carga é desfeita e a Gold fica como estava.

## Como rodar

Pré-requisitos: Python 3.14 e um banco PostgreSQL (o projeto usa o Neon).

```bash
# 1. Ambiente virtual e bibliotecas
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Conexão com o banco: crie o arquivo .env na raiz (ele fica fora do git)
echo 'DATABASE_URL=postgresql://usuario:senha@host/banco?sslmode=require' > .env

# 3. Estrutura do banco (uma vez): rode no seu banco, nesta ordem,
#    sql/002_schema_gold.sql e sql/004_views_site.sql
#    (a Silver, sql/001 e sql/005, é criada pelo próprio pipeline)

# 4. Pipeline completo: coleta → Bronze → Silver → Gold + testes de qualidade
python -m pipeline.run

# 5. Testes
python -m pytest
```

O teste `tests/test_silver_upsert.py` usa o banco de verdade (e desfaz tudo no fim); sem `DATABASE_URL` ele é pulado.

## Execução diária

O workflow [`.github/workflows/coleta_diaria.yml`](.github/workflows/coleta_diaria.yml) roda o pipeline no GitHub Actions **todo dia às 6h23 (horário de Brasília)** e também pelo botão **Run workflow**:

1. instala o Python e as bibliotecas;
2. roda o `pytest`;
3. roda `python -m pipeline.run`, com a URL do banco vinda do secret `DATABASE_URL`;
4. guarda a Bronze do dia como artifact por 90 dias (mesmo se algo falhar).

## Próximos passos

- [x] Agendar a execução diária (GitHub Actions)
- [ ] Juntar eventos repetidos entre fontes
- [ ] API (FastAPI) lendo a Gold e o site
- [ ] Fontes de notícias (RSS) e Luma
- [ ] dbt para as transformações e Docker
