-- =============================================================================
-- Data Warehouse do projeto: ENEM × Infraestrutura Escolar × PIB Municipal
-- Banco: DuckDB (arquivo dw/bi_enem.duckdb, gerado por etl/run_etl.py)
-- O run_etl.py apaga o arquivo e recria o banco do zero a cada execução (carga total).
--
-- Modelo estrela com 3 fatos que compartilham as dimensões Tempo, Localidade e
-- Rede (dimensões conformadas). Executado do zero a cada rodada do ETL.
--
-- Convenção: a chave substituta -1 representa "Não informado" em todas as dimensões.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Dimensões
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE dim_tempo (
    sk_tempo        INTEGER PRIMARY KEY,   -- = ano (chave inteligente, estável)
    ano             INTEGER NOT NULL UNIQUE,
    periodo         VARCHAR NOT NULL       -- pré-pandemia (2014-2019) | pandemia (2020-2021) | pós-pandemia (2022+)
);

CREATE OR REPLACE TABLE dim_localidade (
    sk_localidade     INTEGER PRIMARY KEY,
    co_municipio_ibge INTEGER NOT NULL UNIQUE,  -- código IBGE de 7 dígitos
    no_municipio      VARCHAR NOT NULL,
    co_uf             INTEGER,
    sg_uf             VARCHAR,
    no_uf             VARCHAR,
    no_regiao         VARCHAR
);

CREATE OR REPLACE TABLE dim_rede (
    sk_rede          INTEGER PRIMARY KEY,
    tp_dependencia   INTEGER,                -- código INEP: 1 Federal, 2 Estadual, 3 Municipal, 4 Privada
    dependencia_adm  VARCHAR NOT NULL,
    tipo_rede        VARCHAR NOT NULL,       -- Pública | Privada
    tp_localizacao   INTEGER,                -- código INEP: 1 Urbana, 2 Rural
    localizacao      VARCHAR NOT NULL,
    UNIQUE (tp_dependencia, tp_localizacao)
);

-- Dimensão "junk": cada linha é uma combinação de atributos socioeconômicos
-- que de fato ocorre nos dados (evita uma dimensão por atributo).
CREATE OR REPLACE TABLE dim_perfil (
    sk_perfil          INTEGER PRIMARY KEY,
    cd_sexo            VARCHAR NOT NULL,
    sexo               VARCHAR NOT NULL,
    cd_cor_raca        VARCHAR NOT NULL,
    cor_raca           VARCHAR NOT NULL,
    cd_faixa_etaria    VARCHAR NOT NULL,
    faixa_etaria       VARCHAR NOT NULL,
    cd_faixa_renda     VARCHAR NOT NULL,
    faixa_renda        VARCHAR NOT NULL,
    cd_escolaridade_pai VARCHAR NOT NULL,
    escolaridade_pai   VARCHAR NOT NULL,
    cd_escolaridade_mae VARCHAR NOT NULL,
    escolaridade_mae   VARCHAR NOT NULL,
    UNIQUE (cd_sexo, cd_cor_raca, cd_faixa_etaria, cd_faixa_renda,
            cd_escolaridade_pai, cd_escolaridade_mae)
);

-- -----------------------------------------------------------------------------
-- Fatos
-- -----------------------------------------------------------------------------

-- Grão: 1 inscrito concluinte do ensino médio (TP_ST_CONCLUSAO = 2) com o
-- município da escola informado, por ano. Inclui quem faltou: as notas ficam
-- nulas e os indicadores de presença permitem calcular a taxa de presença.
CREATE OR REPLACE TABLE fato_desempenho_enem (
    sk_tempo            INTEGER NOT NULL REFERENCES dim_tempo (sk_tempo),
    sk_localidade       INTEGER NOT NULL REFERENCES dim_localidade (sk_localidade),
    sk_rede             INTEGER NOT NULL REFERENCES dim_rede (sk_rede),
    sk_perfil           INTEGER NOT NULL REFERENCES dim_perfil (sk_perfil),
    nu_inscricao        VARCHAR NOT NULL,      -- dimensão degenerada
    in_presente_cn      SMALLINT NOT NULL,     -- 1 = presente na prova, 0 = ausente/eliminado
    in_presente_ch      SMALLINT NOT NULL,
    in_presente_lc      SMALLINT NOT NULL,
    in_presente_mt      SMALLINT NOT NULL,
    in_presente_4_provas SMALLINT NOT NULL,    -- 1 = presente nas 4 provas objetivas (base do desempenho)
    nota_cn             DOUBLE,
    nota_ch             DOUBLE,
    nota_lc             DOUBLE,
    nota_mt             DOUBLE,
    nota_redacao        DOUBLE,
    nota_media          DOUBLE                 -- média das 5 notas; só para presentes nas 4 provas
    -- Chave natural: (sk_tempo, nu_inscricao). Não é declarada como PRIMARY KEY
    -- para não criar um índice de ~10 mi linhas; a unicidade é conferida em
    -- etl/validar_dw.py a cada execução.
);

-- Grão: 1 escola em atividade com ensino médio, por ano.
CREATE OR REPLACE TABLE fato_infraestrutura (
    sk_tempo            INTEGER NOT NULL REFERENCES dim_tempo (sk_tempo),
    sk_localidade       INTEGER NOT NULL REFERENCES dim_localidade (sk_localidade),
    sk_rede             INTEGER NOT NULL REFERENCES dim_rede (sk_rede),
    co_entidade         BIGINT  NOT NULL,      -- dimensão degenerada (código INEP da escola)
    in_biblioteca       SMALLINT,
    in_lab_informatica  SMALLINT,
    in_lab_ciencias     SMALLINT,
    in_quadra           SMALLINT,
    in_internet         SMALLINT,
    iie                 DOUBLE,                -- índice de infraestrutura escolar: média dos 5 itens (0 a 1)
    qt_mat_med          INTEGER,
    qt_doc_med          INTEGER,
    PRIMARY KEY (sk_tempo, co_entidade)
);

-- Grão: 1 município por ano.
CREATE OR REPLACE TABLE fato_municipio (
    sk_tempo            INTEGER NOT NULL REFERENCES dim_tempo (sk_tempo),
    sk_localidade       INTEGER NOT NULL REFERENCES dim_localidade (sk_localidade),
    pib_mil_reais       DOUBLE,                -- R$ mil, preços correntes
    pib_real            DOUBLE,                -- R$ mil, preços constantes do ano-base (IPCA)
    populacao           BIGINT,
    pib_per_capita_real DOUBLE,                -- R$, preços constantes do ano-base
    fonte_populacao     VARCHAR,               -- estimativa | censo_2022 | interpolada | repetida_ano_vizinho
    PRIMARY KEY (sk_tempo, sk_localidade)
);

-- -----------------------------------------------------------------------------
-- Metadados do ETL (log de transformações e resultado das validações)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE TABLE meta_log_etl (
    id_execucao     VARCHAR NOT NULL,
    ordem           INTEGER NOT NULL,
    etapa           VARCHAR NOT NULL,
    ano             INTEGER,
    linhas_entrada  BIGINT,
    linhas_saida    BIGINT,
    descricao       VARCHAR,
    registrado_em   TIMESTAMP NOT NULL
);

CREATE OR REPLACE TABLE meta_validacoes (
    id_execucao     VARCHAR NOT NULL,
    validacao       VARCHAR NOT NULL,
    resultado       VARCHAR NOT NULL,      -- OK | AVISO | ERRO
    detalhe         VARCHAR
);
