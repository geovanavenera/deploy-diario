-- Falha se algum evento termina antes de começar.
SELECT id, title, start_date, end_date
FROM gold.opportunities
WHERE end_date < start_date;
