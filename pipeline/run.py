"""Orquestra o pipeline: para cada fonte, ingestão -> Bronze -> Silver; no fim, Gold.

As fontes são independentes: se a coleta de uma falhar (site fora do ar),
a Silver dela é reconstruída com o que já está na Bronze e as outras seguem.
Se algo falhar, o programa termina com código 1, mas só depois de fazer todo o resto:
o agendador (GitHub Actions) avisa do erro e o site continua atualizado.
"""

import logging
import sys

from pipeline.bronze.salvar import salvar_bronze
from pipeline.db import conectar
from pipeline.gold.carregar import carregar_gold
from pipeline.ingestion import agenda_tech_brasil as ingestao_agenda
from pipeline.ingestion import dev_events as ingestao_dev
from pipeline.silver import agenda_tech_brasil as silver_agenda
from pipeline.silver import dev_events as silver_dev
from pipeline.silver.salvar import criar_tabela, gravar_fonte

log = logging.getLogger(__name__)

# (nome para o log, função de ingestão, módulo da Silver). O nome na Bronze é o FONTE da Silver.
FONTES = [
    ("Agenda Tech Brasil", ingestao_agenda.buscar_eventos, silver_agenda),
    ("dev.events", ingestao_dev.buscar_eventos, silver_dev),
]


def coletar(nome: str, buscar, fonte: str) -> bool:
    """Ingestão -> Bronze. Devolve False (e registra o erro) se a coleta falhar."""
    try:
        caminho = salvar_bronze(buscar(), fonte=fonte)
    except Exception:
        log.exception("Coleta de %s falhou; a Silver usa o que já está na Bronze", nome)
        return False
    print(f"✓ Bronze: {nome} salvo em {caminho}")
    return True


def atualizar_silver(nome: str, modulo) -> bool:
    """Bronze -> Silver, sempre a partir dos arquivos da Bronze (nunca da API).

    Agenda Tech: lê o arquivo mais recente. dev.events: junta todos os arquivos.
    Upsert: nada é apagado. Se falhar, a transação é desfeita e a Silver fica como estava.
    """
    try:
        linhas = modulo.gerar_silver()
        with conectar() as conn:
            criar_tabela(conn)
            total = gravar_fonte(conn, linhas)
    except Exception:
        log.exception("Silver de %s falhou; ficou a versão anterior", nome)
        return False
    print(f"✓ Silver: {nome}, {total} eventos em silver.eventos")
    return True


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    tudo_certo = True

    for nome, buscar, modulo in FONTES:
        tudo_certo &= coletar(nome, buscar, modulo.FONTE)
        tudo_certo &= atualizar_silver(nome, modulo)

    # Silver -> Gold: roda com o que estiver na Silver; os testes protegem a Gold.
    try:
        total_gold, n_testes = carregar_gold()
    except Exception:
        log.exception("Carga da Gold falhou; a Gold ficou como estava")
        return 1
    print(f"✓ Gold: {total_gold} linhas inseridas/atualizadas, {n_testes}/{n_testes} testes passaram")

    return 0 if tudo_certo else 1


if __name__ == "__main__":
    sys.exit(main())
