-- Tabla de hechos diaria de saldos y márgenes (fuente: plataforma-datos-lakehouse)
CREATE TABLE IF NOT EXISTS DWH.FACT_BALANCES_DAILY AS
SELECT fecha_dato, cod_cliente, cod_producto, saldo_medio_eur, margen_financiero_eur
FROM LAKEHOUSE.GOLD_POSICIONES_CONSOLIDADAS;
