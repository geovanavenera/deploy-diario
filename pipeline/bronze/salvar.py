import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PASTA_BRONZE = Path("data/bronze")
FUSO = ZoneInfo("America/Sao_Paulo")


def salvar_bronze(dados: dict, fonte: str) -> Path:
    """Salva o dado cru de uma fonte em data/bronze/<fonte>/<data>/ e devolve o caminho."""
    agora = datetime.now(FUSO)

    pasta = PASTA_BRONZE / fonte / agora.strftime("%Y-%m-%d")
    pasta.mkdir(parents=True, exist_ok=True)

    arquivo = pasta / f"eventos_{agora.strftime('%H%M%S')}.json"
    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

    return arquivo