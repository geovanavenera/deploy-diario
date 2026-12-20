"""Grava as linhas da Silver na tabela silver.eventos do Neon.

A tabela é a mesma para todas as fontes; a coluna `fonte` diz de onde veio cada linha.
"""

from pathlib import Path

import psycopg

# A estrutura da tabela mora só nos arquivos SQL; aqui só apontamos para eles.
# parents[2] sobe de pipeline/silver/salvar.py até a raiz do projeto.
# A ordem importa: 001 cria a tabela, 005 acrescenta a coluna tipo.
PASTA_SQL = Path(__file__).resolve().parents[2] / "sql"
SQL_SCHEMAS = [PASTA_SQL / "001_schema_silver.sql", PASTA_SQL / "005_silver_tipo.sql"]

COLUNAS = [
    "id_evento", "fonte", "nome", "data_inicio", "data_fim", "prazo_inscricao",
    "cidade", "uf", "modalidade", "url_original", "coletado_em", "tipo",
]

# Monta o upsert:
#   INSERT INTO silver.eventos (id_evento, ...) VALUES (%(id_evento)s, ...)
#   ON CONFLICT (id_evento) DO UPDATE SET nome = EXCLUDED.nome, ...
# Os %(nome)s são preenchidos pelo psycopg a partir de cada dicionário, com segurança:
# nunca montar SQL juntando texto com valores (risco de SQL injection).
# EXCLUDED = a linha que tentamos inserir agora. id_evento não entra no SET: é a própria chave.
UPSERT = (
    f"INSERT INTO silver.eventos ({', '.join(COLUNAS)}) "
    f"VALUES ({', '.join(f'%({c})s' for c in COLUNAS)}) "
    f"ON CONFLICT (id_evento) DO UPDATE SET "
    + ", ".join(f"{c} = EXCLUDED.{c}" for c in COLUNAS if c != "id_evento")
)


def criar_tabela(conn: psycopg.Connection) -> None:
    """Cria o schema, a tabela e as colunas novas se ainda não existirem (pode rodar sempre)."""
    for arquivo in SQL_SCHEMAS:
        conn.execute(arquivo.read_text(encoding="utf-8"))


def gravar_fonte(conn: psycopg.Connection, linhas: list[dict]) -> int:
    """Grava as linhas com upsert, numa transação só, e devolve quantas foram enviadas.

    Evento novo entra; evento que já existe (mesmo id_evento) é atualizado.
    Nada é apagado: evento que sumiu da fonte continua na Silver
    (regra: oportunidades vencidas não são apagadas da Silver).
    Se qualquer linha falhar, nada é gravado e a tabela fica como estava.
    """
    with conn.transaction():
        with conn.cursor() as cur:
            cur.executemany(UPSERT, linhas)
    return len(linhas)
