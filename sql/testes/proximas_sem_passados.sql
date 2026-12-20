-- Falha se a lista de próximas oportunidades mostra evento que já terminou.
-- Mesma regra de ja_aconteceu: vale a data de fim; sem fim, a de início.
-- Evento em andamento (começou ontem, termina amanhã) é permitido.
SELECT id, title, start_date, end_date
FROM gold.vw_proximas_oportunidades
WHERE COALESCE(end_date, start_date) < (now() AT TIME ZONE 'America/Sao_Paulo')::date;
