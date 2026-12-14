-- Falha se faltar algum campo que o site precisa para mostrar o card.
-- btrim(title) = '' pega título só com espaços.
SELECT id, title, source_url, start_date
FROM gold.opportunities
WHERE title IS NULL
   OR btrim(title) = ''
   OR source_url IS NULL
   OR start_date IS NULL;
