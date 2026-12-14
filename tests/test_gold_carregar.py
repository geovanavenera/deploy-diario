"""Testes do pipeline/gold/carregar.py que não precisam de banco."""

from pipeline.gold.carregar import SQL_CARGA, arquivos_de_teste


def test_sql_da_carga_existe():
    assert SQL_CARGA.is_file()


def test_arquivos_de_teste_encontrados_e_nao_vazios():
    arquivos = arquivos_de_teste()
    assert arquivos, "nenhum .sql em sql/testes/"
    for arquivo in arquivos:
        assert arquivo.read_text(encoding="utf-8").strip(), f"{arquivo.name} está vazio"


def test_arquivos_de_teste_em_ordem_alfabetica():
    nomes = [a.name for a in arquivos_de_teste()]
    assert nomes == sorted(nomes)
