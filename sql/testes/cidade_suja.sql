-- Falha se a cidade veio junto com o local: "São Paulo · Frei Caneca".
SELECT id, title, city
FROM gold.opportunities
WHERE city LIKE '%·%';
