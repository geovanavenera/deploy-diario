-- 003_carga_gold.sql
-- Carga Silver -> Gold: lê silver.eventos e grava em gold.opportunities.
-- Pode rodar todo dia: linha nova é inserida, linha existente só é
-- atualizada se algum campo mudou (upsert). Nada é apagado.

INSERT INTO gold.opportunities (
    source_id, source_item_id, source_url,
    title, opportunity_type,
    start_date, end_date, registration_deadline,
    modality, city, state,
    collected_at
)
SELECT
    s.id,                   -- traduz 'agenda_tech_brasil' -> id da fonte na Gold
    e.id_evento,            -- a chave da Silver vira a chave da origem
    e.url_original,
    e.nome,
    e.tipo,                 -- evento, hackathon... definido na Silver de cada fonte
    e.data_inicio,
    e.data_fim,
    e.prazo_inscricao,      -- nulo quando a fonte não informa: nunca inventar
    e.modalidade,
    COALESCE(ref.cidade, e.cidade),   -- nome com acento do mapa; fora do mapa, como veio
    COALESCE(e.uf, ref.uf),           -- a UF da fonte nunca é trocada; sem UF, a do mapa
    e.coletado_em
FROM silver.eventos AS e
JOIN gold.sources   AS s ON s.code = e.fonte
-- Mapa de cidades (sql/007). LEFT JOIN: cidade fora do mapa não some, fica como veio.
-- A condição de UF evita trocar uma cidade homônima de outro estado.
LEFT JOIN gold.ref_cidades AS ref
       ON ref.cidade_chave = gold.normalizar(e.cidade)
      AND (e.uf IS NULL OR e.uf = ref.uf)

-- Já existe (mesma fonte + mesmo id da origem)? Atualiza em vez de duplicar.
-- EXCLUDED = a linha que tentamos inserir agora.
ON CONFLICT (source_id, source_item_id) DO UPDATE SET
    source_url            = EXCLUDED.source_url,
    title                 = EXCLUDED.title,
    opportunity_type      = EXCLUDED.opportunity_type,
    start_date            = EXCLUDED.start_date,
    end_date              = EXCLUDED.end_date,
    registration_deadline = EXCLUDED.registration_deadline,
    modality              = EXCLUDED.modality,
    city                  = EXCLUDED.city,
    state                 = EXCLUDED.state,
    collected_at          = EXCLUDED.collected_at,
    updated_at            = now()
-- Só reescreve se algum dado do evento mudou; assim updated_at diz quando
-- o evento mudou de verdade. IS DISTINCT FROM trata NULL = NULL como igual.
WHERE (gold.opportunities.source_url, gold.opportunities.title,
       gold.opportunities.opportunity_type,
       gold.opportunities.start_date, gold.opportunities.end_date,
       gold.opportunities.registration_deadline, gold.opportunities.modality,
       gold.opportunities.city, gold.opportunities.state)
      IS DISTINCT FROM
      (EXCLUDED.source_url, EXCLUDED.title,
       EXCLUDED.opportunity_type,
       EXCLUDED.start_date, EXCLUDED.end_date,
       EXCLUDED.registration_deadline, EXCLUDED.modality,
       EXCLUDED.city, EXCLUDED.state);
