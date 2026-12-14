-- Falha se a Gold tem evento que não existe mais na Silver (linha "órfã").
-- Acontece, por exemplo, quando a chave da Silver muda e a Gold não é limpa.
SELECT o.id, o.title, o.source_item_id
FROM gold.opportunities o
LEFT JOIN silver.eventos e ON e.id_evento = o.source_item_id
WHERE e.id_evento IS NULL;
