-- Falha se algum evento da Silver não chegou na Gold (a carga perdeu dados).
-- LEFT JOIN mantém todos os eventos da Silver; sem par na Gold, o o.id fica NULL.
SELECT e.id_evento, e.nome
FROM silver.eventos e
LEFT JOIN gold.opportunities o ON o.source_item_id = e.id_evento
WHERE o.id IS NULL;
