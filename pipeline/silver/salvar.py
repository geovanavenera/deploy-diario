"""Grava as linhas da Silver na tabela silver.eventos do Neon.

A tabela é a mesma para todas as fontes; a coluna `fonte` diz de onde veio cada linha.
"""

from pathlib import Path

import psycopg

# A estrutura da tabela mora só no arquivo SQL; aqui só apontamos para ele.
# parents[2] sobe de pipeline/silver/salvar.py até a raiz do projeto.
SQL_SCHEMA = Path(__file__).resolve().parents[2] / "sql" / "001_schema_silver.sql"

COLUNAS = [
    "id_evento", "fonte", "nome", "data_inicio", "data_fim", "prazo_inscricao",
    "cidade", "uf", "modalidade", "url_original", "coletado_em",
]

# Monta: INSERT INTO silver.eventos (id_evento, ...) VALUES (%(id_evento)s, ...)
# Os %(nome)s são preenchidos pelo psycopg a partir de cada dicionário, com segurança:
# nunca montar SQL juntando texto com valores (risco de SQL injection).
INSERIR = (
    f"INSERT INTO silver.eventos ({', '.join(COLUNAS)}) "
    f"VALUES ({', '.join(f'%({c})s' for c in COLUNAS)})"
)


def criar_tabela(conn: psycopg.Connection) -> None:
    """Cria o schema e a tabela se ainda não existirem (pode rodar sempre)."""
    conn.execute(SQL_SCHEMA.read_text(encoding="utf-8"))


def substituir_fonte(conn: psycopg.Connection, fonte: str, linhas: list[dict]) -> int:
    """Troca todas as linhas de uma fonte pelas novas, numa transação só.

    Se qualquer passo falhar, nada é gravado e a tabela fica como estava.
    Quem consulta nunca vê a fonte vazia no meio da troca.
    """
    with conn.transaction():
        conn.execute("DELETE FROM silver.eventos WHERE fonte = %s", (fonte,))
        with conn.cursor() as cur:
            cur.executemany(INSERIR, linhas)
    return len(linhas)
