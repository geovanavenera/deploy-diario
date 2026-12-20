-- 007_ref_cidades.sql
-- Tabela de referência: nome da cidade como chega (normalizado) -> nome com acento + UF.
-- Usada na carga da Gold (003). A Silver não muda: ela guarda o que a fonte mandou.
-- Rodar uma vez no banco, depois do 006 (usa gold.normalizar).
-- Para acrescentar uma cidade: nova linha no INSERT abaixo e rodar o arquivo de novo.
-- ON CONFLICT DO NOTHING: linha que já existe não é alterada (corrigir = UPDATE à mão).

CREATE TABLE IF NOT EXISTS gold.ref_cidades (
    -- chave fora do padrão (ex.: com acento) nunca bateria com nada: o CHECK impede
    cidade_chave text PRIMARY KEY CHECK (cidade_chave = gold.normalizar(cidade_chave)),
    cidade       text NOT NULL,                        -- nome para exibir, com acento
    uf           char(2) NOT NULL CHECK (uf ~ '^[A-Z]{2}$'),
    observacao   text                                  -- por que o mapeamento existe, quando não é óbvio
);

INSERT INTO gold.ref_cidades (cidade_chave, cidade, uf, observacao) VALUES
    ('belo horizonte',            'Belo Horizonte',   'MG', NULL),
    ('brasilia',                  'Brasília',         'DF', NULL),
    ('campinas',                  'Campinas',         'SP', NULL),
    ('curitiba',                  'Curitiba',         'PR', NULL),
    ('feira de santana',          'Feira de Santana', 'BA', NULL),
    ('rio de janeiro',            'Rio de Janeiro',   'RJ', NULL),
    ('sao paulo',                 'São Paulo',        'SP', NULL),
    ('setor leste universitario', 'Goiânia',          'GO', 'bairro de Goiânia: o dev.events manda o bairro no lugar da cidade')
ON CONFLICT (cidade_chave) DO NOTHING;
