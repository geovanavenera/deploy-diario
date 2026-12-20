-- 005_silver_tipo.sql
-- Acrescenta a coluna tipo em silver.eventos (evento, hackathon...).
-- Executado por criar_tabela() em pipeline/silver/salvar.py, logo depois do 001.
-- Pode rodar mais de uma vez: o IF NOT EXISTS pula se a coluna já existe.
-- Linhas antigas ficam com NULL até a próxima gravação da fonte.

ALTER TABLE silver.eventos ADD COLUMN IF NOT EXISTS tipo text;
