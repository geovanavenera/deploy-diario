-- Falha se a lista de próximas oportunidades mostra evento que já começou.
-- Atenção: um evento de vários dias em andamento (começou ontem, termina amanhã)
-- aparece na view, porque ainda não acabou, e faz este teste falhar.
SELECT id, title, start_date, end_date
FROM gold.vw_proximas_oportunidades
WHERE start_date < (now() AT TIME ZONE 'America/Sao_Paulo')::date;
