# core-bancario-cobol
Core Bancario transaccional en COBOL / CICS / DB2 sobre Mainframe z/OS (Tier 0).
Gestiona cuentas, depósitos, saldos contables y cierre diario batch (EOD).
Recibe invocaciones desde `esb-orquestacion-soa` (CICS/MQ), `hub-pagos-iso20022` y `tarjetas-medios-pago`; replica cambios vía CDC a `event-streaming-platform` y genera ficheros batch EOD para `contabilidad-erp-connector` y `plataforma-datos-lakehouse`.
