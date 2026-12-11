-- Fast Traveller - estrutura do banco de dados
-- SGBD: PostgreSQL
-- Corresponde ao modelo descrito em modelo_de_dados.md e ao DER do projeto.

CREATE TABLE usuarios (
    id              BIGSERIAL PRIMARY KEY,
    password        VARCHAR(128) NOT NULL,
    last_login      TIMESTAMPTZ NULL,
    is_superuser    BOOLEAN NOT NULL DEFAULT FALSE,
    username        VARCHAR(150) NOT NULL UNIQUE,
    first_name      VARCHAR(150) NOT NULL DEFAULT '',
    last_name       VARCHAR(150) NOT NULL DEFAULT '',
    email           VARCHAR(254) NOT NULL UNIQUE,
    is_staff        BOOLEAN NOT NULL DEFAULT FALSE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    date_joined     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE categorias (
    id                   BIGSERIAL PRIMARY KEY,
    nome                 VARCHAR(100) NOT NULL UNIQUE,
    slug                 VARCHAR(100) NOT NULL UNIQUE,
    geoapify_categories  VARCHAR(255) NOT NULL DEFAULT '',
    custo_medio          NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    tempo_medio_horas    NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    CONSTRAINT ck_categoria_custo_medio CHECK (custo_medio >= 0),
    CONSTRAINT ck_categoria_tempo_medio CHECK (tempo_medio_horas >= 0)
);

CREATE TABLE viagens (
    id               BIGSERIAL PRIMARY KEY,
    usuario_id       BIGINT NOT NULL,
    destino          VARCHAR(200) NOT NULL,
    duracao_dias     INTEGER NOT NULL,
    orcamento_total  NUMERIC(10, 2) NOT NULL,
    data_inicio      DATE NOT NULL,
    data_criacao     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    destino_lat      DOUBLE PRECISION NULL,
    destino_lon      DOUBLE PRECISION NULL,
    CONSTRAINT fk_viagem_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id) ON DELETE CASCADE,
    CONSTRAINT ck_viagem_duracao CHECK (duracao_dias BETWEEN 1 AND 60),
    CONSTRAINT ck_viagem_orcamento CHECK (orcamento_total > 0)
);

CREATE INDEX idx_viagem_usuario_data ON viagens (usuario_id, data_criacao DESC);

CREATE TABLE atracao_viagem (
    id                    BIGSERIAL PRIMARY KEY,
    viagem_id             BIGINT NOT NULL,
    categoria_id          BIGINT NOT NULL,
    nome                  VARCHAR(255) NOT NULL,
    custo_estimado        NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    tempo_estimado_horas  NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    endereco              VARCHAR(255) NOT NULL DEFAULT '',
    api_external_id       VARCHAR(255) NOT NULL DEFAULT '',
    dia                   SMALLINT NULL,
    CONSTRAINT fk_atracao_viagem FOREIGN KEY (viagem_id)
        REFERENCES viagens (id) ON DELETE CASCADE,
    CONSTRAINT fk_atracao_categoria FOREIGN KEY (categoria_id)
        REFERENCES categorias (id) ON DELETE RESTRICT,
    CONSTRAINT ck_atracao_custo CHECK (custo_estimado >= 0),
    CONSTRAINT ck_atracao_tempo CHECK (tempo_estimado_horas >= 0)
);

CREATE INDEX idx_atracao_api_external_id ON atracao_viagem (api_external_id);

-- Impede que a mesma atracao vinda da API externa entre duas vezes na mesma viagem.
-- Atracoes cadastradas manualmente tem api_external_id vazio e ficam fora da regra.
CREATE UNIQUE INDEX uniq_atracao_externa_por_viagem
    ON atracao_viagem (viagem_id, api_external_id)
    WHERE api_external_id <> '';

-- Categorias iniciais com as estimativas de custo e tempo usadas pelo sistema.
INSERT INTO categorias (nome, slug, geoapify_categories, custo_medio, tempo_medio_horas) VALUES
    ('Museu',        'museu',        'entertainment.museum',                        30.00, 2.50),
    ('Cinema',       'cinema',       'entertainment.cinema',                        35.00, 2.50),
    ('Gastronomia',  'gastronomia',  'catering.restaurant',                         80.00, 1.50),
    ('Shopping',     'shopping',     'commercial.shopping_mall',                   150.00, 3.00),
    ('Parque',       'parque',       'leisure.park',                                 0.00, 2.00),
    ('Ponto turístico', 'turismo',  'tourism.attraction,tourism.sights',           20.00, 1.50),
    ('Teatro',       'teatro',       'entertainment.culture.theatre,entertainment.culture.arts_centre', 90.00, 2.50),
    ('Zoológico e aquário', 'zoologico', 'entertainment.zoo,entertainment.aquarium', 60.00, 3.00);
