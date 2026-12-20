"""Silver da Agenda Tech Brasil: lê o JSON cru da Bronze e devolve eventos limpos.

Etapas (uma função para cada):
1. arquivo_mais_recente: acha o último JSON salvo na Bronze.
2. achatar:              desfaz os três níveis (ano -> mês -> eventos) em uma lista simples.
3. limpar:               converte datas, troca texto vazio por None e monta a chave.
4. remover_duplicados:   mantém um registro por chave.

Regras no .claude/CLAUDE.md, seção "Regras da Silver".
"""

import hashlib
import json
import logging
import unicodedata
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

FONTE = "agenda_tech_brasil"
PASTA_BRONZE = Path("data/bronze") / FONTE
FUSO = ZoneInfo("America/Sao_Paulo")

# A API manda o mês por extenso, em português.
MESES = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4,
    "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
    "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
}

log = logging.getLogger(__name__)


def arquivo_mais_recente(pasta: Path = PASTA_BRONZE) -> Path:
    """Devolve o JSON mais recente da Bronze.

    Os caminhos são <data>/eventos_<HHMMSS>.json, então a ordem alfabética
    já é a ordem cronológica. A API devolve o histórico inteiro a cada coleta,
    por isso basta o último arquivo.
    """
    arquivos = sorted(pasta.glob("*/eventos_*.json"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo da Bronze em {pasta}. Rode a ingestão antes.")
    return arquivos[-1]


def achatar(caminho: Path) -> list[dict]:
    """Lê o JSON da Bronze e devolve um dicionário por evento.

    No JSON, o ano e o mês ficam nos níveis de cima; aqui eles são copiados
    para dentro de cada evento, para que cada item da lista seja completo sozinho.
    """
    with open(caminho, encoding="utf-8") as f:
        bruto = json.load(f)

    eventos = []
    for bloco_ano in bruto["data"]:
        for bloco_mes in bloco_ano["meses"]:
            for evento in bloco_mes["eventos"]:
                eventos.append({
                    **evento,  # nome, data, url, cidade, uf, tipo (e às vezes imagem)
                    "ano": bloco_ano["ano"],
                    "mes": bloco_mes["mes"],
                })
    return eventos


def montar_datas(evento: dict) -> tuple[date | None, date | None]:
    """Devolve (data_inicio, data_fim) como date, sem hora.

    Dia impossível (ex.: 31 de novembro) é descartado com aviso: nunca inventamos data.
    Se não sobrar nenhum dia válido, as duas datas ficam None.
    """
    numero_mes = MESES[evento["mes"].lower()]
    dias = []
    for dia in evento["data"]:
        try:
            dias.append(date(evento["ano"], numero_mes, int(dia)))
        except ValueError:
            log.warning("Data impossível descartada: %s/%s/%s em %r",
                        dia, evento["mes"], evento["ano"], evento["nome"])

    if not dias:
        return None, None
    return min(dias), max(dias)


def vazio_para_none(texto: str | None) -> str | None:
    """Texto vazio ou só com espaços vira None ("sem valor" é diferente de "")."""
    if texto is None:
        return None
    texto = texto.strip()
    return texto or None


def normalizar_para_chave(texto: str | None) -> str:
    """Versão do texto usada SÓ na chave: minúsculas, sem acento, espaços únicos.

    Assim "DEVPIRA Festival" e "DEVPIRA FESTIVAL" geram a mesma chave.
    O valor gravado na Silver continua com acento e maiúsculas.
    None ou texto vazio vira "".
    """
    if not texto:
        return ""
    # NFKD separa a letra do acento ("ã" -> "a" + "~"); depois descartamos o acento.
    decomposto = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    return " ".join(sem_acento.lower().split())


def montar_chave(nome: str, cidade: str | None, data_inicio: date | None) -> str:
    """Chave determinística do evento: fonte + nome + cidade + data_inicio.

    A fonte não tem id próprio, então a chave sai dos campos do evento.
    A url não entra: a fonte às vezes cadastra o mesmo evento com dois links.
    Nome e cidade passam por normalizar_para_chave, para que diferenças de
    maiúsculas, acentos ou espaços não criem chaves diferentes.
    Os mesmos campos sempre geram a mesma chave, em qualquer coleta.
    O hash só encurta o texto, não muda a lógica.
    """
    partes = [
        FONTE,
        normalizar_para_chave(nome),
        normalizar_para_chave(cidade),
        data_inicio.isoformat() if data_inicio else "",
    ]
    texto = "|".join(partes)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def coletado_em(caminho: Path) -> datetime:
    """Hora da coleta, lida do caminho do arquivo: <AAAA-MM-DD>/eventos_<HHMMSS>.json."""
    texto = f"{caminho.parent.name} {caminho.stem.removeprefix('eventos_')}"
    return datetime.strptime(texto, "%Y-%m-%d %H%M%S").replace(tzinfo=FUSO)


def limpar(evento: dict, quando: datetime) -> dict:
    """Transforma um evento achatado em uma linha da Silver."""
    data_inicio, data_fim = montar_datas(evento)
    nome = evento["nome"].strip()
    url = vazio_para_none(evento.get("url"))
    # Às vezes a cidade vem com o local junto: "São Paulo · Frei Caneca".
    # Ficamos só com a parte antes do " · ". A cidade pode não existir (None).
    cidade = evento.get("cidade")
    if cidade is not None:
        cidade = cidade.split(" · ")[0]
    cidade = vazio_para_none(cidade)

    return {
        "id_evento": montar_chave(nome, cidade, data_inicio),
        "fonte": FONTE,
        "nome": nome,
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "prazo_inscricao": None,  # a fonte não informa; nunca preencher com outra data
        "cidade": cidade,
        "uf": vazio_para_none(evento.get("uf")),
        "modalidade": vazio_para_none(evento.get("tipo")),
        "url_original": url,
        "coletado_em": quando,
        "tipo": "evento",  # a Agenda Tech Brasil só publica eventos
    }


def remover_duplicados(linhas: list[dict]) -> list[dict]:
    """Mantém a primeira linha de cada id_evento."""
    vistos = {}
    for linha in linhas:
        vistos.setdefault(linha["id_evento"], linha)
    return list(vistos.values())


def gerar_silver(caminho: Path | None = None) -> list[dict]:
    """Executa as etapas em ordem e devolve as linhas da Silver."""
    caminho = caminho or arquivo_mais_recente()
    quando = coletado_em(caminho)

    eventos = achatar(caminho)
    linhas = [limpar(evento, quando) for evento in eventos]
    unicas = remover_duplicados(linhas)

    log.info("%s: %d eventos na Bronze, %d após remover duplicados",
             caminho, len(eventos), len(unicas))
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
