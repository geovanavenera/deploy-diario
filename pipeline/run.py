import logging

from pipeline.bronze.salvar import salvar_bronze
from pipeline.db import conectar
from pipeline.gold.carregar import carregar_gold
from pipeline.ingestion.agenda_tech_brasil import buscar_eventos
from pipeline.silver import agenda_tech_brasil as silver_agenda
from pipeline.silver.salvar import criar_tabela, substituir_fonte


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # Ingestão -> Bronze
    dados = buscar_eventos()
    caminho = salvar_bronze(dados, fonte="agenda_tech_brasil")
    print(f"✓ Bronze: Agenda Tech Brasil, {len(dados['data'])} anos salvos em {caminho}")

    # Bronze -> Silver (lê o arquivo que acabou de ser salvo, nunca a API)
    linhas = silver_agenda.gerar_silver(caminho)
    with conectar() as conn:
        criar_tabela(conn)
        total = substituir_fonte(conn, silver_agenda.FONTE, linhas)
    print(f"✓ Silver: {total} eventos gravados em silver.eventos")

    # Silver -> Gold. Só chega aqui se tudo acima deu certo: qualquer erro
    # antes levanta exceção e interrompe o main().
    total_gold, n_testes = carregar_gold()
    print(f"✓ Gold: {total_gold} linhas inseridas/atualizadas, {n_testes}/{n_testes} testes passaram")


if __name__ == "__main__":
    main()
