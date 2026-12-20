"""Testes do dev.events que não precisam de rede nem de banco."""

from datetime import date, datetime

from pipeline.ingestion.dev_events import extrair_slugs
from pipeline.silver.dev_events import interpretar_local, ler_ics, limpar


def montar_ics(dtstart: str, dtend: str | None, location: str, url: str | None = "https://x") -> str:
    """Monta um ICS mínimo no formato do dev.events (datas de dia inteiro)."""
    linhas = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//teste//EN", "BEGIN:VEVENT",
        "UID:teste", "DTSTAMP:20261220T000000Z",
        f"DTSTART;VALUE=DATE:{dtstart}",
    ]
    if dtend:
        linhas.append(f"DTEND;VALUE=DATE:{dtend}")
    linhas += ["SUMMARY:Evento Teste", f"LOCATION:{location}"]
    if url:
        linhas.append(f"URL:{url}")
    linhas += ["END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(linhas)


# ---------- extração de slugs ----------

def test_extrair_slugs_relativo_absoluto_sem_repetir():
    html = """
    <a href="/conferences/trends-gov-2027-hwurm5o9">Trends Gov</a>
    <a class="x" href='https://dev.events/conferences/web-summit-rio-awbqpsdb'>Web Summit</a>
    <a href="/conferences/trends-gov-2027-hwurm5o9">de novo</a>
    <a href="/meetups/SA/BR/php">filtro de tema, não é evento</a>
    <a>sem href</a>
    """
    assert extrair_slugs(html) == ["trends-gov-2027-hwurm5o9", "web-summit-rio-awbqpsdb"]


def test_extrair_slugs_pagina_sem_eventos():
    assert extrair_slugs("<html><body><p>Nada aqui</p></body></html>") == []


# ---------- local ----------

def test_local_presencial_no_brasil():
    assert interpretar_local("Campinas, Brazil") == (True, "Campinas", "presencial")


def test_local_so_online_fica_de_fora():
    assert interpretar_local("Online") == (False, None, None)


def test_local_hibrido_com_espaco_no_comeco():
    assert interpretar_local(" Curitiba, Brazil and Online") == (True, "Curitiba", "híbrido")


def test_local_fora_do_brasil():
    assert interpretar_local("Singapore, Singapore")[0] is False


# ---------- datas do ICS ----------

def test_dtend_exclusivo_hackathon_sao_paulo():
    ics = ler_ics(montar_ics("20261216", "20261219", "Sao Paulo\\, Brazil"))
    assert ics["data_inicio"] == date(2026, 12, 16)
    assert ics["data_fim"] == date(2026, 12, 18)
    assert ics["local"] == "Sao Paulo, Brazil"


def test_dtend_igual_dtstart_nao_inverte_datas():
    ics = ler_ics(montar_ics("20270515", "20270515", "Belo Horizonte\\, Brazil"))
    assert ics["data_fim"] == date(2027, 5, 15)


def test_sem_dtend_fica_none():
    assert ler_ics(montar_ics("20270515", None, "Campinas\\, Brazil"))["data_fim"] is None


# ---------- linha da Silver ----------

QUANDO = datetime(2026, 12, 20, 15, 0)


def test_limpar_hackathon_presencial_sem_url():
    item = {"slug": "hackathon-sao-paulo-zevmo300", "pagina_origem": "hackathons",
            "ics": montar_ics("20261216", "20261219", "Sao Paulo\\, Brazil", url=None)}
    linha = limpar(item, QUANDO)
    assert linha["tipo"] == "hackathon"
    assert linha["cidade"] == "Sao Paulo"
    assert linha["modalidade"] == "presencial"
    assert linha["prazo_inscricao"] is None
    assert linha["uf"] is None
    assert linha["url_original"] == "https://dev.events/conferences/hackathon-sao-paulo-zevmo300"


def test_limpar_meetup_vira_evento():
    item = {"slug": "a", "pagina_origem": "meetups", "ics": montar_ics("20270421", "20270423", "Campinas\\, Brazil")}
    assert limpar(item, QUANDO)["tipo"] == "evento"


def test_limpar_online_devolve_none():
    item = {"slug": "b", "pagina_origem": "hackathons", "ics": montar_ics("20261201", "20261229", "Online")}
    assert limpar(item, QUANDO) is None


def test_limpar_chave_pelo_slug():
    ics = montar_ics("20270421", "20270423", "Campinas\\, Brazil")
    a = limpar({"slug": "phpsp-1", "pagina_origem": "meetups", "ics": ics}, QUANDO)
    b = limpar({"slug": "phpsp-2", "pagina_origem": "meetups", "ics": ics}, QUANDO)
    assert a["id_evento"] != b["id_evento"]  # mesmo nome, cidade e data, slugs diferentes
