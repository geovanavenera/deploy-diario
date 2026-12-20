"""Prova que a gravação da Silver é upsert: atualiza, não duplica e não apaga.

Precisa de um banco de verdade (quem executa o ON CONFLICT é o PostgreSQL).
Sem DATABASE_URL (ex.: no passo de testes do GitHub Actions) o teste é pulado.
Usa uma fonte falsa e desfaz tudo no fim (rollback): nada fica gravado.
"""

import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

import psycopg
import pytest

from pipeline.db import conectar
from pipeline.silver.salvar import criar_tabela, gravar_fonte

pytestmark = pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="sem DATABASE_URL")

FONTE = "teste_pytest"
QUANDO = datetime(2026, 12, 20, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))


def linha(id_evento: str, nome: str) -> dict:
    return {
        "id_evento": id_evento, "fonte": FONTE, "nome": nome,
        "data_inicio": date(2027, 1, 1), "data_fim": None, "prazo_inscricao": None,
        "cidade": "Campinas", "uf": None, "modalidade": "presencial",
        "url_original": "https://exemplo", "coletado_em": QUANDO, "tipo": "evento",
    }


def ler(conn) -> dict:
    linhas = conn.execute(
        "SELECT id_evento, nome FROM silver.eventos WHERE fonte = %s", (FONTE,)
    ).fetchall()
    return dict(linhas)


def test_evento_ausente_da_coleta_nova_continua_na_silver():
    with conectar() as conn:
        criar_tabela(conn)
        # Tudo dentro desta transação é desfeito no fim, com psycopg.Rollback.
        with conn.transaction():
            # 1ª coleta: eventos A e B
            gravar_fonte(conn, [linha("teste-A", "Evento A"), linha("teste-B", "Evento B")])
            assert ler(conn) == {"teste-A": "Evento A", "teste-B": "Evento B"}

            # 2ª coleta: A sumiu da fonte, B mudou de nome
            gravar_fonte(conn, [linha("teste-B", "Evento B (nome corrigido)")])

            assert ler(conn) == {
                "teste-A": "Evento A",                   # continua: nada é apagado
                "teste-B": "Evento B (nome corrigido)",  # atualizado, sem duplicar
            }
            raise psycopg.Rollback()

        assert ler(conn) == {}  # o rollback desfez tudo
