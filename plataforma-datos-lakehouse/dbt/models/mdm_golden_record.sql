-- Modelo MDM / Golden Record de Cliente (consumido por crm-comercial-360 y motor-riesgos-scoring)
SELECT
    c.cod_cliente,
    c.nombre_normalizado,
    c.segmento_comercial,
    COALESCE(h.saldo_hipotecario, 0) AS exposicion_hipotecaria,
    COALESCE(w.patrimonio_fondos_pensiones, 0) AS patrimonio_gestionado
FROM silver_core_clientes c
LEFT JOIN silver_hipotecas_resumen h ON c.cod_cliente = h.cod_cliente
LEFT JOIN silver_wealth_posiciones w ON c.cod_cliente = w.cod_cliente;
