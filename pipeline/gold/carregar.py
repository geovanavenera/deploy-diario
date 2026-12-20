"""Carga Silver -> Gold, com testes de qualidade antes de gravar.

Etapas:
1. rodar_carga:   executa sql/003_carga_gold.sql (upsert em gold.opportunities).
2. rodar_testes:  executa cada consulta de sql/testes/; zero linhas = passou.
3. rodar_avisos:  executa cada consulta de sql/avisos/; só registra no log, nunca falha.
4. carregar_gold: faz 1, 2 e 3 numa transação só. Se algum teste falhar,
                  a carga é desfeita e a Gold fica como estava.
"""

import logging
import sys
from pathlib import Path

import psycopg

from pipeline.db import conectar

# parents[2] sobe de pipeline/gold/carregar.py até a raiz do projeto.
PASTA_SQL = Path(__file__).resolve().parents[2] / "sql"
SQL_CARGA = PASTA_SQL / "003_carga_gold.sql"
PASTA_TESTES = PASTA_SQL / "testes"
PASTA_AVISOS = PASTA_SQL / "avisos"

log = logging.getLogger(__name__)


class TestesFalharam(Exception):
    """Algum teste de qualidade devolveu linhas: a carga não pode ser gravada."""


def arquivos_de_teste(pasta: Path = PASTA_TESTES) -> list[Path]:
    """Lista os .sql de testes em ordem alfabética (a ordem fica sempre igual)."""
    return sorted(pasta.glob("*.sql"))


def rodar_carga(conn: psycopg.Connection) -> int:
    """Executa a carga da Gold e devolve quantas linhas foram inseridas ou atualizadas."""
    with conn.cursor() as cur:
        cur.execute(SQL_CARGA.read_text(encoding="utf-8"))
        return cur.rowcount


def rodar_testes(conn: psycopg.Connection) -> list[tuple[str, int]]:
    """Roda cada teste e devolve os que falharam como (nome do arquivo, linhas).

    Cada arquivo tem UMA consulta que devolve as linhas com problema.
    Zero linhas = o teste passou.
    """
    falhas = []
    for arquivo in arquivos_de_teste():
        with conn.cursor() as cur:
            cur.execute(arquivo.read_text(encoding="utf-8"))
            linhas = len(cur.fetchall())
        if linhas == 0:
            log.info("✓ %s", arquivo.name)
        else:
            log.error("✗ %s: %d linhas", arquivo.name, linhas)
            falhas.append((arquivo.name, linhas))
    return falhas


def rodar_avisos(conn: psycopg.Connection) -> None:
    """Roda cada consulta de sql/avisos/ e só registra no log. Nunca falha a carga.

    Aviso é para o que precisa de atenção mas não é dado errado
    (ex.: cidade nova que ainda não está no mapa de cidades).
    """
    for arquivo in sorted(PASTA_AVISOS.glob("*.sql")):
        with conn.cursor() as cur:
            cur.execute(arquivo.read_text(encoding="utf-8"))
            linhas = cur.fetchall()
        if linhas:
            log.warning("⚠ %s: %d linhas: %s", arquivo.name, len(linhas), linhas)
        else:
            log.info("✓ aviso %s: nada a reportar", arquivo.name)


def carregar_gold() -> tuple[int, int]:
    """Faz carga + testes numa transação só e devolve (linhas carregadas, total de testes).

    Os testes enxergam a carga que acabou de ser feita, mesmo antes de ela
    ser gravada de vez. Se algum falhar, a exceção sai de dentro do
    `with conn.transaction()` e o psycopg desfaz tudo (rollback):
    dado ruim nunca fica gravado na Gold.
    """
    with conectar() as conn:
        with conn.transaction():
            total = rodar_carga(conn)
            falhas = rodar_testes(conn)
            rodar_avisos(conn)  # depois dos testes, enxergando a carga nova; só informa
            if falhas:
                nomes = ", ".join(nome for nome, _ in falhas)
                raise TestesFalharam(f"Testes da Gold falharam: {nomes}. Carga desfeita.")
    return total, len(arquivos_de_teste())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        total, n_testes = carregar_gold()
    except Exception as erro:
        log.error("%s", erro)
        sys.exit(1)  # código diferente de 0 avisa quem chamou (ex.: GitHub Actions) que deu erro
    print(f"✓ Gold: {total} linhas inseridas/atualizadas, {n_testes}/{n_testes} testes passaram")
