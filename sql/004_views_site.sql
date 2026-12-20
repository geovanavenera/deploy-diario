-- 004_views_site.sql
-- Views que o site lê. Só leitura: nenhuma tabela é criada, alterada ou apagada.
-- Pode rodar sempre: CREATE OR REPLACE VIEW substitui a versão anterior.
-- "Hoje" é sempre o dia em São Paulo, não em UTC.

-- ---------------------------------------------------------------------
-- 1) Lista de cards da página inicial: oportunidades que ainda não aconteceram.
--    ja_aconteceu é NULL quando o evento não tem data; IS NOT TRUE mantém
--    esses (false OU NULL) e o NULLS LAST joga eles para o fim da lista.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.vw_proximas_oportunidades AS
SELECT
    o.id,
    o.title,
    o.opportunity_type,
    o.start_date,
    o.end_date,
    o.registration_deadline,           -- NULL quando a fonte não informa: nunca inventar
    o.days_to_deadline,
    o.modality,
    o.city,
    o.state,
    -- 'online' ou 'Cidade/UF'; concat_ws pula partes NULL (só cidade -> 'Cidade')
    CASE
        WHEN o.modality = 'online' THEN 'online'
        ELSE NULLIF(concat_ws('/', o.city, o.state), '')
    END AS local_exibicao,
    o.source_url,
    s.name AS source_name,
    o.start_date - (now() AT TIME ZONE 'America/Sao_Paulo')::date AS dias_para_comecar,
    -- created_at só é preenchido no INSERT; a carga (003) nunca o altera.
    -- collected_at muda quando o evento é editado na fonte, por isso não serve aqui.
    o.created_at >= now() - interval '3 days' AS is_new
FROM gold.opportunities_with_status AS o
JOIN gold.sources AS s ON s.id = o.source_id
WHERE o.ja_aconteceu IS NOT TRUE
ORDER BY o.start_date NULLS LAST, o.title;

-- ---------------------------------------------------------------------
-- 2) Barra lateral: quantas oportunidades futuras existem de cada tipo.
--    Reaproveita a view 1, então a regra de "futura" mora num lugar só.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.vw_contagem_por_tipo AS
SELECT opportunity_type, count(*) AS total
FROM gold.vw_proximas_oportunidades
GROUP BY opportunity_type
ORDER BY total DESC, opportunity_type;

-- ---------------------------------------------------------------------
-- 3) Bloco "prazos acabando": inscrição aberta (prazo hoje ou depois),
--    do prazo mais próximo para o mais distante. Prazo NULL não entra:
--    "não sabemos o prazo" é diferente de "inscrição aberta".
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.vw_prazos_acabando AS
SELECT
    o.id,
    o.title,
    o.opportunity_type,
    o.registration_deadline,
    o.days_to_deadline,
    o.start_date,
    o.source_url
FROM gold.opportunities_with_status AS o
WHERE o.registration_deadline >= (now() AT TIME ZONE 'America/Sao_Paulo')::date
ORDER BY o.registration_deadline, o.title;

-- ---------------------------------------------------------------------
-- 4) Números do topo da home: uma linha só.
--    novas_desde_ontem conta tudo o que entrou na Gold desde o início de
--    ontem (horário de São Paulo), pelo created_at.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.vw_resumo_home AS
SELECT
    (SELECT count(*) FROM gold.vw_proximas_oportunidades) AS total_futuras,
    (SELECT count(*)
       FROM gold.opportunities
      WHERE (created_at AT TIME ZONE 'America/Sao_Paulo')::date
            >= (now() AT TIME ZONE 'America/Sao_Paulo')::date - 1) AS novas_desde_ontem,
    (SELECT count(*) FROM gold.vw_prazos_acabando) AS inscricoes_abertas;
