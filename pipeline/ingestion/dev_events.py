"""Ingestão do dev.events: páginas do Brasil -> slugs -> ICS de cada evento.

O RSS global não serve (só traz os 100 eventos mais recentes do mundo todo).
Aqui só buscamos e devolvemos o dado cru; quem interpreta o ICS é a Silver.
Coleta educada: User-Agent próprio, timeout e 1 s de pausa entre requisições.
"""

import logging
import re
import time
from html.parser import HTMLParser

import requests

BASE = "https://dev.events"
# nome da página de origem -> caminho da listagem do Brasil
PAGINAS_BRASIL = {
    "conferencias": "/SA/BR",
    "meetups": "/meetups/SA/BR",
    "hackathons": "/hackathons/SA/BR",
}
TEMPO_LIMITE = 30  # segundos
PAUSA = 1  # segundos entre requisições
CABECALHOS = {"User-Agent": "deploy-diario-bot"}

# O slug é o que vem depois de /conferences/ no link (aceita link relativo ou completo).
RE_SLUG = re.compile(r"^(?:https://dev\.events)?/conferences/([A-Za-z0-9_-]+)/?$")

log = logging.getLogger(__name__)


class _ColetorDeLinks(HTMLParser):
    """Guarda o href de cada <a> do HTML, na ordem em que aparecem."""

    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def extrair_slugs(html: str) -> list[str]:
    """Devolve os slugs dos links /conferences/<slug>, sem repetir, na ordem da página."""
    coletor = _ColetorDeLinks()
    coletor.feed(html)
    slugs = []
    for href in coletor.hrefs:
        achou = RE_SLUG.match(href)
        if achou and achou.group(1) not in slugs:
            slugs.append(achou.group(1))
    return slugs


def _baixar(url: str) -> str:
    resposta = requests.get(url, timeout=TEMPO_LIMITE, headers=CABECALHOS)
    resposta.raise_for_status()
    # O ICS vem como text/calendar sem charset; sem isto o requests supõe ISO-8859-1
    # e "São" vira "SÃ£o". O dev.events serve tudo em UTF-8.
    resposta.encoding = "utf-8"
    return resposta.text


def buscar_eventos() -> list[dict]:
    """Busca os eventos do Brasil e devolve um dicionário por evento, com o ICS cru.

    Se uma página do Brasil falhar, o erro sobe (sem a lista não há coleta).
    Se o ICS de um evento falhar, ele é registrado no log e os outros seguem.
    """
    # 1) slug -> página de origem. Se o slug aparece em duas páginas, fica a primeira.
    origem = {}
    for nome, caminho in PAGINAS_BRASIL.items():
        html = _baixar(BASE + caminho)
        slugs = extrair_slugs(html)
        log.info("dev.events %s: %d eventos na página", nome, len(slugs))
        for slug in slugs:
            origem.setdefault(slug, nome)
        time.sleep(PAUSA)

    # 2) um ICS por evento
    eventos = []
    for slug, pagina in origem.items():
        url_ics = f"{BASE}/ical/{slug}"
        try:
            ics = _baixar(url_ics)
        except requests.RequestException as erro:
            log.warning("ICS ignorado (%s): %s", url_ics, erro)
        else:
            eventos.append({"slug": slug, "pagina_origem": pagina, "url_ics": url_ics, "ics": ics})
        time.sleep(PAUSA)

    log.info("dev.events: %d de %d ICS baixados", len(eventos), len(origem))
    return eventos
