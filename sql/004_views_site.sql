-- 004_views_site.sql
-- Views que o site lê. Só leitura: nenhuma tabela é criada, alterada ou apagada.
-- Pode rodar sempre: CREATE OR REPLACE VIEW substitui a versão anterior.
-- "Hoje" é sempre o dia em São Paulo, não em UTC.
-- Depende do 006 (gold.normalizar) e do 008 (gold.sources.priority).

-- ---------------------------------------------------------------------
-- 0) Uma linha por evento, mesmo que ele venha de várias fontes. As linhas continuam
--    todas em gold.opportunities; aqui só escolhemos qual o site mostra.
--    Mesmo evento = nome + data de início + cidade, normalizados (a cidade já passou
--    pelo mapa gold.ref_cidades na carga). Vence a fonte com menor priority.
--    Calculado na consulta, como o status: se o evento sumir de uma fonte, a outra
--    aparece sozinha. As views do site leem daqui, nunca direto da tabela.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.vw_oportunidades_unicas AS
SELECT *
FROM (
    SELECT o.*,
           s.name AS source_name,
           -- numera as linhas de cada evento: 1 = a da fonte de maior prioridade
           ROW_NUMBER() OVER (
               PARTITION BY gold.normalizar(o.title), o.start_date, gold.normalizar(o.city)
               ORDER BY s.priority, o.id          -- o.id desempata
           ) AS ordem_na_chave,
           -- em quantas fontes o evento apareceu (2 = estava nas duas)
           count(*) OVER (
               PARTITION BY gold.normalizar(o.title), o.start_date, gold.normalizar(o.city)
           ) AS qtd_fontes
    FROM gold.opportunities_with_status AS o
    JOIN gold.sources AS s ON s.id = o.source_id
) AS x
WHERE ordem_na_chave = 1;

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
    o.source_name,
    o.start_date - (now() AT TIME ZONE 'America/Sao_Paulo')::date AS dias_para_comecar,
    -- created_at só é preenchido no INSERT; a carga (003) nunca o altera.
    -- collected_at muda quando o evento é editado na fonte, por isso não serve aqui.
    o.created_at >= now() - interval '3 days' AS is_new,
    -- true quando o evento já começou e ainda não terminou: o card mostra "acontecendo agora".
    -- Fica no fim porque CREATE OR REPLACE VIEW só aceita colunas novas depois das antigas.
    -- dias_para_comecar fica negativo nesses eventos (ex.: -1 no segundo dia), o que é verdade.
    o.start_date <= (now() AT TIME ZONE 'America/Sao_Paulo')::date
        AND o.ja_aconteceu IS NOT TRUE AS em_andamento
FROM gold.vw_oportunidades_unicas AS o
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
FROM gold.vw_oportunidades_unicas AS o
WHERE o.registration_deadline >= (now() AT TIME ZONE 'America/Sao_Paulo')::date
ORDER BY o.registration_deadline, o.title;

-- ---------------------------------------------------------------------
-- 4) Números do topo da home: uma linha só.
--    novas_desde_ontem conta os eventos (sem repetir entre fontes) que entraram
--    na Gold desde o início de ontem (horário de São Paulo), pelo created_at.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW gold.vw_resumo_home AS
SELECT
    (SELECT count(*) FROM gold.vw_proximas_oportunidades) AS total_futuras,
    (SELECT count(*)
       FROM gold.vw_oportunidades_unicas
      WHERE (created_at AT TIME ZONE 'America/Sao_Paulo')::date
            >= (now() AT TIME ZONE 'America/Sao_Paulo')::date - 1) AS novas_desde_ontem,
    (SELECT count(*) FROM gold.vw_prazos_acabando) AS inscricoes_abertas;
