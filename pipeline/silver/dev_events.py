"""Silver do dev.events: lê os JSON da Bronze (com o ICS cru de cada evento) e devolve eventos limpos.

Etapas (uma função para cada):
1. arquivos_bronze:     lista TODOS os JSON da Bronze (as páginas só mostram eventos futuros,
                        então o histórico só existe juntando as coletas).
2. ler_ics:             tira nome, datas, local e link do texto ICS.
3. interpretar_local:   decide se é no Brasil, a cidade e a modalidade.
4. limpar:              monta a linha da Silver (ou None se o evento fica de fora).
5. remover_duplicados:  um registro por chave; vale o da coleta mais recente.

Regras no .claude/CLAUDE.md, seção "dev.events".
"""

import hashlib
import json
import logging
from datetime import date, datetime, timedelta
from pathlib import Path

from icalendar import Calendar

from pipeline.silver.agenda_tech_brasil import coletado_em, vazio_para_none

FONTE = "dev_events"
PASTA_BRONZE = Path("data/bronze") / FONTE
URL_EVENTO = "https://dev.events/conferences/{slug}"

# página em que o evento apareceu -> tipo na Silver (o ICS não traz categoria)
TIPOS = {"conferencias": "evento", "meetups": "evento", "hackathons": "hackathon"}

log = logging.getLogger(__name__)


def arquivos_bronze(pasta: Path = PASTA_BRONZE) -> list[Path]:
    """Todos os JSON da Bronze, do mais antigo para o mais novo.

    Os .xml antigos (da época do RSS) ficam de fora pelo padrão *.json.
    """
    return sorted(pasta.glob("*/eventos_*.json"))


def _para_date(valor) -> date:
    """O ICS pode trazer só a data (dia inteiro) ou data e hora; aqui fica só o dia."""
    return valor.date() if isinstance(valor, datetime) else valor


def ler_ics(texto: str) -> dict:
    """Lê o primeiro VEVENT do ICS e devolve os campos crus que interessam.

    DTEND em evento de dia inteiro é exclusivo (o dia seguinte ao último):
    - DTEND depois de DTSTART -> data_fim = DTEND - 1 dia;
    - DTEND igual a DTSTART (o dev.events às vezes manda assim) -> data_fim = DTSTART,
      senão o fim cairia antes do início;
    - com hora (não é dia inteiro) -> data_fim = dia do DTEND;
    - sem DTEND -> None (nunca inventar).
    """
    evento = Calendar.from_ical(texto).walk("VEVENT")[0]

    inicio_cru = evento.decoded("DTSTART") if evento.get("DTSTART") else None
    fim_cru = evento.decoded("DTEND") if evento.get("DTEND") else None
    data_inicio = _para_date(inicio_cru) if inicio_cru else None

    data_fim = None
    if fim_cru is not None:
        if isinstance(fim_cru, datetime):
            data_fim = fim_cru.date()
        elif data_inicio and fim_cru > data_inicio:
            data_fim = fim_cru - timedelta(days=1)
        else:
            data_fim = fim_cru

    return {
        "nome": vazio_para_none(str(evento.get("SUMMARY", ""))),
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "local": vazio_para_none(str(evento.get("LOCATION", ""))),
        "url": vazio_para_none(str(evento.get("URL", ""))),
    }


def interpretar_local(local: str | None) -> tuple[bool, str | None, str | None]:
    """Devolve (no_brasil, cidade, modalidade) a partir do LOCATION.

    "Campinas, Brazil"            -> (True,  "Campinas", "presencial")
    "Curitiba, Brazil and Online" -> (True,  "Curitiba", "híbrido")
    "Online"                      -> (False, None, None)   fica de fora
    A cidade é o primeiro pedaço antes da vírgula, do jeito que a fonte escreve.
    """
    if not local or "Brazil" not in local:
        return False, None, None

    modalidade = "híbrido" if "Online" in local else "presencial"
    primeiro = local.split(",")[0].strip()
    cidade = None if primeiro.startswith("Brazil") else vazio_para_none(primeiro)
    return True, cidade, modalidade


def montar_chave(slug: str) -> str:
    """Chave determinística: fonte + slug.

    O slug é o id original do dev.events (regra: com id original, usar fonte + id).
    Assim o mesmo evento tem a mesma chave mesmo se o nome for corrigido na fonte.
    """
    texto = f"{FONTE}|{slug}"
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def limpar(item: dict, quando: datetime) -> dict | None:
    """Transforma um item da Bronze em uma linha da Silver, ou None se fica de fora."""
    slug = item["slug"]
    try:
        ics = ler_ics(item["ics"])
    except Exception as erro:  # ICS malformado: registra e segue, sem chutar
        log.warning("ICS ilegível (%s): %s", slug, erro)
        return None

    no_brasil, cidade, modalidade = interpretar_local(ics["local"])
    if not no_brasil:
        return None
    if not ics["nome"]:
        log.warning("Evento sem nome descartado: %s", slug)
        return None

    tipo = TIPOS.get(item["pagina_origem"])
    if tipo is None:
        log.warning("Página de origem desconhecida %r em %s: tipo = evento",
                    item["pagina_origem"], slug)
        tipo = "evento"

    return {
        "id_evento": montar_chave(slug),
        "fonte": FONTE,
        "nome": ics["nome"],
        "data_inicio": ics["data_inicio"],
        "data_fim": ics["data_fim"],
        "prazo_inscricao": None,  # a fonte não informa; nunca preencher com outra data
        "cidade": cidade,
        "uf": None,               # o ICS não traz o estado
        "modalidade": modalidade,
        "url_original": ics["url"] or URL_EVENTO.format(slug=slug),
        "coletado_em": quando,
        "tipo": tipo,
    }


def remover_duplicados(linhas: list[dict]) -> list[dict]:
    """Um registro por id_evento; como as linhas vêm da coleta mais antiga para a
    mais nova, a última sobrescreve as anteriores e fica a versão mais recente."""
    vistos = {}
    for linha in linhas:
        vistos[linha["id_evento"]] = linha
    return list(vistos.values())


def gerar_silver(pasta: Path = PASTA_BRONZE) -> list[dict]:
    """Executa as etapas em ordem e devolve as linhas da Silver."""
    arquivos = arquivos_bronze(pasta)
    if not arquivos:
        raise FileNotFoundError(f"Nenhum JSON da Bronze em {pasta}. Rode a ingestão antes.")

    linhas, total_itens = [], 0
    for caminho in arquivos:
        quando = coletado_em(caminho)
        with open(caminho, encoding="utf-8") as f:
            itens = json.load(f)
        total_itens += len(itens)
        for item in itens:
            linha = limpar(item, quando)
            if linha:
                linhas.append(linha)

    unicas = remover_duplicados(linhas)
    log.info("dev.events: %d arquivos, %d itens, %d no Brasil, %d após remover duplicados",
             len(arquivos), total_itens, len(linhas), len(unicas))
    return unicas


if __name__ == "__main__":
    from pipeline.db import conectar
    from pipeline.silver.salvar import criar_tabela, gravar_fonte

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    silver = gerar_silver()

    with conectar() as conn:
        criar_tabela(conn)
        total = gravar_fonte(conn, silver)
    print(f"✓ {total} eventos gravados em silver.eventos")
