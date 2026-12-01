-- Conciliación diaria Subledger Bancario -> Libro Mayor ERP
-- Fuentes: core-bancario-cobol (EODCIER03), hub-pagos-iso20022, tesoreria-mercados-adapter
INSERT INTO ERP_GL_ASIENTOS_DIARIOS (fecha_contable, cuenta_pgc, importe_debe, importe_haber, origen_sistema)
SELECT fecha, cuenta_contable, debe, haber, sistema_origen
FROM STG_MFT_EOD_MOVIMIENTOS
WHERE estado_validacion = 'OK';

-- CODIGO MUERTO: vista de conciliación de cartera antigua sin uso desde 2020
-- CREATE VIEW VW_LEGACY_GL_CAJA_2018 AS SELECT * FROM STG_MFT_EOD_MOVIMIENTOS;
