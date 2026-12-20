-- Falha se a lista que o site mostra tem o mesmo evento (nome, data e cidade normalizados)
-- duas vezes, somando todas as fontes.
-- Hoje passa por construção (vw_oportunidades_unicas agrupa pela mesma chave): ele protege
-- contra uma mudança futura, como a vw_proximas voltar a ler direto da tabela.
SELECT gold.normalizar(title) AS titulo, start_date, gold.normalizar(city) AS cidade,
       count(*)      AS qtd,
       array_agg(id) AS ids
FROM gold.vw_proximas_oportunidades
GROUP BY 1, 2, 3
HAVING count(*) > 1;
