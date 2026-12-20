-- Aviso (não derruba a carga): cidades sem UF na Gold.
-- Para resolver, acrescente a cidade em sql/007_ref_cidades.sql e rode o arquivo no banco.
SELECT city, count(*) AS eventos
FROM gold.opportunities
WHERE city IS NOT NULL AND state IS NULL
GROUP BY city
ORDER BY city;
