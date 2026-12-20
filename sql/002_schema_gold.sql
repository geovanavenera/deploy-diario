-- =====================================================================
-- Deploy Diário — camada Gold (PostgreSQL / Neon)
-- Versão 2 (07/12/2026): ajustada às colunas reais de silver.eventos.
--
-- Cria o schema gold com:
--   gold.sources, gold.categories, gold.opportunities,
--   gold.opportunity_categories e a view gold.opportunities_with_status
--
-- Notícias (articles) ficam para depois, quando houver uma fonte de notícias.
-- Ordem importa: quem é referenciado (sources, categories) vem antes.
-- =====================================================================
 
CREATE SCHEMA IF NOT EXISTS gold;
 
-- ---------------------------------------------------------------------
-- 1) sources: de onde veio cada dado
--    code = o mesmo valor da coluna "fonte" da Silver ('agenda_tech_brasil')
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS gold.sources (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code              text        NOT NULL UNIQUE,        -- 'agenda_tech_brasil'
    name              text        NOT NULL,               -- 'Agenda Tech Brasil' (exibido no site)
    source_type       text        NOT NULL
                      CHECK (source_type IN ('eventos', 'bootcamps', 'noticias', 'estagio_trainee')),
    collection_method text        NOT NULL
                      CHECK (collection_method IN ('api', 'rss', 'ical', 'manual')),
    url               text        NOT NULL,
    is_active         boolean     NOT NULL DEFAULT true,
    created_at        timestamptz NOT NULL DEFAULT now()
);
 
-- ---------------------------------------------------------------------
-- 2) categories: temas (IA, Dados, Cloud, Web, Segurança)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS gold.categories (
    id          smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slug        text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9-]+$'),
    name        text NOT NULL UNIQUE,
    color_hex   text CHECK (color_hex ~ '^#[0-9A-Fa-f]{6}$')
);
 
-- ---------------------------------------------------------------------
-- 3) opportunities: eventos, hackathons, bootcamps etc.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS gold.opportunities (
    id                     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 
    -- origem
    source_id              bigint      NOT NULL REFERENCES gold.sources (id),
    source_item_id         text        NOT NULL,          -- = silver.eventos.id_evento (hash)
    source_url             text        NOT NULL,          -- = url_original
 
    -- o que é
    title                  text        NOT NULL CHECK (btrim(title) <> ''),
    opportunity_type       text        NOT NULL
                           CHECK (opportunity_type IN ('evento', 'hackathon', 'bootcamp', 'imersao',
                                                       'estagio', 'trainee', 'banco_de_talentos')),
    organizer              text,
 
    -- datas: só o dia (a Silver não tem horário). Sem informação = NULL.
    start_date             date,
    end_date               date,
    registration_deadline  date,
 
    -- onde
    modality               text CHECK (modality IN ('online', 'presencial', 'híbrido')),
    city                   text,
    state                  char(2),
 
    -- filtros futuros do site (NULL = a fonte não disse)
    is_free                boolean,
    level                  text CHECK (level IN ('iniciante', 'intermediario', 'avancado', 'todos')),
 
    -- controle do pipeline
    collected_at           timestamptz NOT NULL,          -- = coletado_em
    created_at             timestamptz NOT NULL DEFAULT now(),
    updated_at             timestamptz NOT NULL DEFAULT now(),
 
    -- reprocessar sem duplicar
    CONSTRAINT uq_opportunity_source_item UNIQUE (source_id, source_item_id),
    CONSTRAINT ck_opportunity_dates CHECK (end_date IS NULL OR start_date IS NULL OR end_date >= start_date)
);
 
CREATE INDEX IF NOT EXISTS ix_opportunities_start_date ON gold.opportunities (start_date);
CREATE INDEX IF NOT EXISTS ix_opportunities_deadline   ON gold.opportunities (registration_deadline);
 
-- ---------------------------------------------------------------------
-- 4) associação N:N oportunidade x categoria
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS gold.opportunity_categories (
    opportunity_id  bigint   NOT NULL REFERENCES gold.opportunities (id) ON DELETE CASCADE,
    category_id     smallint NOT NULL REFERENCES gold.categories (id),
    PRIMARY KEY (opportunity_id, category_id)
);
 
-- ---------------------------------------------------------------------
-- 5) status calculado na hora da consulta (nunca fica velho no banco)
--    "hoje" é o dia em São Paulo, não em UTC.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.opportunities_with_status AS
SELECT
    o.*,
    CASE
        WHEN o.registration_deadline IS NOT NULL
             AND o.registration_deadline < (now() AT TIME ZONE 'America/Sao_Paulo')::date
            THEN 'encerrada'
        WHEN o.registration_deadline IS NOT NULL
            THEN 'aberta'
        WHEN COALESCE(o.end_date, o.start_date) < (now() AT TIME ZONE 'America/Sao_Paulo')::date
            THEN 'encerrada'
        ELSE 'prazo_nao_informado'
    END AS status,
    COALESCE(o.end_date, o.start_date) < (now() AT TIME ZONE 'America/Sao_Paulo')::date AS ja_aconteceu,
    o.registration_deadline
        - (now() AT TIME ZONE 'America/Sao_Paulo')::date AS days_to_deadline
FROM gold.opportunities o;
 
-- ---------------------------------------------------------------------
-- 6) dados iniciais
-- ---------------------------------------------------------------------
INSERT INTO gold.sources (code, name, source_type, collection_method, url) VALUES
    ('agenda_tech_brasil', 'Agenda Tech Brasil', 'eventos', 'api',
     'https://agenda-tech-brasil-site.vercel.app/api/events'),
    -- code = o valor da coluna fonte na Silver; a carga (003) liga as duas por ele
    ('dev_events', 'dev.events', 'eventos', 'ical', 'https://dev.events')
ON CONFLICT (code) DO NOTHING;
 
INSERT INTO gold.categories (slug, name, color_hex) VALUES
    ('ia',        'IA',        '#C084FC'),
    ('dados',     'Dados',     '#38BDF8'),
    ('cloud',     'Cloud',     '#60A5FA'),
    ('web',       'Web',       '#4ADE80'),
    ('seguranca', 'Segurança', '#F87171')
ON CONFLICT (slug) DO NOTHING;
 