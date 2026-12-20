-- Falha se a MESMA fonte tem o mesmo evento (nome, data e cidade normalizados) com ids diferentes.
-- gold.normalizar (sql/006) ignora maiúsculas, acentos e espaços: "São Paulo" = "sao paulo".
-- Repetidos ENTRE fontes são esperados na tabela; quem os esconde do site é a view.
SELECT source_id,
       gold.normalizar(title) AS titulo, start_date, gold.normalizar(city) AS cidade,
       count(*)      AS qtd,
       array_agg(id) AS ids   -- junta os ids repetidos numa lista, para achar as linhas
FROM gold.opportunities
GROUP BY source_id, gold.normalizar(title), start_date, gold.normalizar(city)
HAVING count(*) > 1;
