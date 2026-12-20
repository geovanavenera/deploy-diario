-- 006_normalizar.sql
-- Liga a extensão unaccent e cria gold.normalizar(text).
-- Rodar uma vez no banco (pode rodar de novo: IF NOT EXISTS / CREATE OR REPLACE).
--
-- Extensão = um "pacote" opcional que vem com o PostgreSQL e precisa ser ligado
-- uma vez por banco. A unaccent traz a função unaccent('São') -> 'Sao'.
CREATE EXTENSION IF NOT EXISTS unaccent;

-- Mesma normalização do Python (normalizar_para_chave): minúsculas, sem acento,
-- espaços repetidos viram um só, sem espaço nas pontas. NULL continua NULL.
-- Usada na carga (mapa de cidades), nos testes e nos avisos: a regra mora só aqui.
-- IMMUTABLE = mesma entrada, mesma saída; por isso o dicionário vai explícito.
CREATE OR REPLACE FUNCTION gold.normalizar(texto text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT btrim(regexp_replace(lower(public.unaccent('public.unaccent', texto)), '\s+', ' ', 'g'))
$$;
