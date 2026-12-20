import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PASTA_BRONZE = Path("data/bronze")
FUSO = ZoneInfo("America/Sao_Paulo")


def salvar_bronze(dados: dict | str, fonte: str, extensao: str = "json") -> Path:
    """Salva o dado cru de uma fonte em data/bronze/<fonte>/<data>/ e devolve o caminho.

    extensao="json" (padrão): `dados` é um dicionário, gravado com json.dump.
    Qualquer outra extensão (ex.: "xml"): `dados` é texto, gravado exatamente como veio.
    """
    agora = datetime.now(FUSO)

    pasta = PASTA_BRONZE / fonte / agora.strftime("%Y-%m-%d")
    pasta.mkdir(parents=True, exist_ok=True)

    arquivo = pasta / f"eventos_{agora.strftime('%H%M%S')}.{extensao}"
    with open(arquivo, "w", encoding="utf-8") as f:
        if extensao == "json":
            json.dump(dados, f, ensure_ascii=False, indent=2)
        else:
            # Texto cru (XML): sem conversão, a Bronze guarda o que a fonte mandou.
            f.write(dados)

    return arquivo
