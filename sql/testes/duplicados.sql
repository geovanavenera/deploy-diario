-- Falha se o mesmo evento (mesmo título, data e cidade) aparece com ids diferentes.
-- lower() ignora a diferença entre maiúsculas e minúsculas: "TDC" = "tdc".
SELECT lower(title) AS titulo, start_date, city,
       count(*)      AS qtd,
       array_agg(id) AS ids   -- junta os ids repetidos numa lista, para achar as linhas
FROM gold.opportunities
GROUP BY lower(title), start_date, city
HAVING count(*) > 1;
