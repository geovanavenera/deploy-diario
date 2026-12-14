-- 001_schema_silver.sql
-- Cria o schema "silver" e a tabela silver.eventos, se ainda não existirem.
-- Executado por criar_tabela() em pipeline/silver/salvar.py a cada rodada do pipeline.
-- Pode rodar mais de uma vez: o IF NOT EXISTS não mexe no que já existe.

-- Schema funciona como uma "pasta" dentro do banco: separa as tabelas da Silver das da Gold.
CREATE SCHEMA IF NOT EXISTS silver;

-- Uma linha por evento, de todas as fontes juntas.
CREATE TABLE IF NOT EXISTS silver.eventos (
    -- Chave do evento: hash de fonte + nome + url + cidade + data_inicio.
    -- PRIMARY KEY = não pode repetir nem ficar vazia (já inclui NOT NULL).
    id_evento       text PRIMARY KEY,

    -- De onde veio o evento (ex.: 'agenda_tech_brasil'). Obrigatório.
    fonte           text NOT NULL,

    -- Nome do evento, como a fonte informa. Obrigatório.
    nome            text NOT NULL,

    -- Primeiro dia do evento. Só data, sem hora.
    -- Fica nulo se a fonte não tiver nenhum dia válido.
    data_inicio     date,

    -- Último dia do evento. Igual a data_inicio quando dura um dia só.
    data_fim        date,

    -- Último dia para se inscrever. Nulo quando a fonte não informa: nunca inventar.
    prazo_inscricao date,

    -- Cidade do evento. Nulo em eventos online.
    cidade          text,

    -- Sigla do estado (ex.: 'SP').
    uf              text,

    -- Formato: 'presencial', 'online' ou 'híbrido'.
    modalidade      text,

    -- Link original do evento na fonte (toda oportunidade guarda o link).
    url_original    text,

    -- Momento da coleta na Bronze. timestamptz = data e hora com fuso.
    -- Obrigatório.
    coletado_em     timestamptz NOT NULL
);
