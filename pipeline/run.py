from pipeline.bronze.salvar import salvar_bronze
from pipeline.ingestion.agenda_tech_brasil import buscar_eventos


def main():
    dados = buscar_eventos()
    caminho = salvar_bronze(dados, fonte="agenda_tech_brasil")
    print(f"✓ Agenda Tech Brasil: {len(dados['data'])} anos salvos em {caminho}")


if __name__ == "__main__":
    main()