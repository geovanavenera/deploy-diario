-- 008_fontes_prioridade.sql
-- Prioridade da fonte quando o mesmo evento aparece em mais de uma: menor número vence.
-- Usada pela view gold.vw_oportunidades_unicas (sql/004). Rodar antes do 004.
-- Pode rodar de novo: ADD COLUMN IF NOT EXISTS e UPDATE só onde ainda está no padrão.

-- Fonte nova entra com 100 (por último) até alguém decidir outra coisa.
ALTER TABLE gold.sources ADD COLUMN IF NOT EXISTS priority smallint NOT NULL DEFAULT 100;

-- dev.events vence: traz a data de fim real. Só preenche se ainda estiver no padrão (100),
-- para não desfazer um ajuste feito à mão depois.
UPDATE gold.sources SET priority = 1 WHERE code = 'dev_events'         AND priority = 100;
UPDATE gold.sources SET priority = 2 WHERE code = 'agenda_tech_brasil' AND priority = 100;
