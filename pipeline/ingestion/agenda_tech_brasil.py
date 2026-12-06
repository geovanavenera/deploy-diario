import requests

URL_EVENTOS = "https://agenda-tech-brasil-site.vercel.app/api/events"
TEMPO_LIMITE = 30  # segundos


def buscar_eventos() -> dict:
    """Busca todos os eventos da Agenda Tech Brasil e devolve o JSON cru."""
    resposta = requests.get(
        URL_EVENTOS,
        timeout=TEMPO_LIMITE,
        headers={"User-Agent": "deploy-diario/0.1"},
    )
    resposta.raise_for_status()

    dados = resposta.json()
    if not dados.get("success"):
        raise ValueError(f"A API respondeu com erro: {dados.get('error')}")

    return dados