-- Resumo de auditoria: cobrado vs contratado e saldo de divergência
SELECT
    status_auditoria,
    COUNT(*) AS qtd_ctes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_volume,
    ROUND(SUM(frete_contratado), 2) AS total_contratado,
    ROUND(SUM(frete_cobrado_cte), 2) AS total_cobrado,
    ROUND(SUM(divergencia_valor), 2) AS saldo_divergencia
FROM fato_fretes
GROUP BY status_auditoria
ORDER BY saldo_divergencia DESC;

-- Ranking de transportadoras por cobrança a maior e OTIF
SELECT
    t.nome_transportadora,
    COUNT(*) AS total_entregas,
    ROUND(100.0 * AVG(f.otif), 2) AS otif_pct,
    ROUND(100.0 * AVG(f.entregue_no_prazo), 2) AS no_prazo_pct,
    ROUND(AVG(CASE WHEN f.dias_atraso > 0 THEN f.dias_atraso END), 2) AS atraso_medio_dias,
    ROUND(SUM(CASE WHEN f.divergencia_valor > 0 THEN f.divergencia_valor ELSE 0 END), 2) AS valor_cobrado_a_maior,
    ROUND(AVG(f.custo_por_km), 2) AS custo_medio_km
FROM fato_fretes f
JOIN dim_transportadoras t ON f.transportadora_id = t.transportadora_id
GROUP BY t.nome_transportadora
ORDER BY valor_cobrado_a_maior DESC;

-- Top 10 rotas por gasto total de frete
SELECT
    r.origem_cidade || '/' || r.origem_uf || ' -> ' || r.destino_cidade || '/' || r.destino_uf AS rota,
    r.distancia_km,
    COUNT(*) AS viagens,
    ROUND(SUM(f.frete_cobrado_cte), 2) AS gasto_total_frete,
    ROUND(AVG(f.custo_por_km), 2) AS custo_medio_km,
    ROUND(100.0 * AVG(f.otif), 2) AS otif_pct
FROM fato_fretes f
JOIN dim_rotas r ON f.rota_id = r.rota_id
GROUP BY rota, r.distancia_km
ORDER BY gasto_total_frete DESC
LIMIT 10;

-- Evolução mensal de frete sobre faturamento
SELECT
    c.ano,
    c.mes,
    c.nome_mes,
    COUNT(*) AS embarques,
    ROUND(SUM(f.valor_nf), 2) AS faturamento_transportado,
    ROUND(SUM(f.frete_cobrado_cte), 2) AS frete_total,
    ROUND(100.0 * SUM(f.frete_cobrado_cte) / SUM(f.valor_nf), 2) AS pct_frete_sobre_nf,
    ROUND(SUM(CASE WHEN f.divergencia_valor > 0 THEN f.divergencia_valor ELSE 0 END), 2) AS recuperavel_mes
FROM fato_fretes f
JOIN dim_calendario c ON f.data_emissao = c.data_id
GROUP BY c.ano, c.mes, c.nome_mes
ORDER BY c.ano, c.mes;
