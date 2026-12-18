-- Modelo dimensional (Star Schema) para auditoria de fretes

CREATE TABLE IF NOT EXISTS dim_calendario (
    data_id         TEXT PRIMARY KEY,
    ano             INTEGER NOT NULL,
    mes             INTEGER NOT NULL,
    nome_mes        TEXT NOT NULL,
    trimestre       INTEGER NOT NULL,
    dia_semana      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_transportadoras (
    transportadora_id   INTEGER PRIMARY KEY,
    nome_transportadora TEXT NOT NULL,
    modalidade          TEXT NOT NULL,
    uf_matriz           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_clientes (
    cliente_id        INTEGER PRIMARY KEY,
    nome_cliente      TEXT NOT NULL,
    segmento          TEXT NOT NULL,
    tipo_frete_padrao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_rotas (
    rota_id         INTEGER PRIMARY KEY,
    origem_cidade   TEXT NOT NULL,
    origem_uf       TEXT NOT NULL,
    destino_cidade  TEXT NOT NULL,
    destino_uf      TEXT NOT NULL,
    distancia_km    REAL NOT NULL,
    regiao_destino  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fato_fretes (
    cte_numero          TEXT PRIMARY KEY,
    nf_numero           TEXT NOT NULL,
    data_emissao        TEXT NOT NULL,
    data_previsao       TEXT NOT NULL,
    data_entrega        TEXT NOT NULL,
    transportadora_id   INTEGER NOT NULL,
    cliente_id          INTEGER NOT NULL,
    rota_id             INTEGER NOT NULL,
    tipo_frete          TEXT NOT NULL,
    veiculo_tipo        TEXT NOT NULL,
    peso_nf_kg          REAL NOT NULL,
    peso_cte_kg         REAL NOT NULL,
    valor_nf            REAL NOT NULL,
    frete_contratado    REAL NOT NULL,
    frete_cobrado_cte   REAL NOT NULL,
    divergencia_valor   REAL NOT NULL,
    status_auditoria    TEXT NOT NULL,
    dias_atraso         INTEGER NOT NULL,
    entregue_no_prazo   INTEGER NOT NULL,
    entrega_sem_avaria  INTEGER NOT NULL,
    otif                INTEGER NOT NULL,
    custo_por_km        REAL NOT NULL,
    custo_por_ton       REAL NOT NULL,
    FOREIGN KEY (data_emissao) REFERENCES dim_calendario(data_id),
    FOREIGN KEY (transportadora_id) REFERENCES dim_transportadoras(transportadora_id),
    FOREIGN KEY (cliente_id) REFERENCES dim_clientes(cliente_id),
    FOREIGN KEY (rota_id) REFERENCES dim_rotas(rota_id)
);
