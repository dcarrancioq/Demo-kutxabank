# gestion-hipotecaria-core
Motor de gestión hipotecaria (COBOL legacy + fachada Java Spring Boot).
Calcula cuadros de amortización, revisiones de tipo (Euríbor), novaciones y garantías.
Recibe altas desde `originacion-hipotecas-bpm`, consultas desde `bff-canales-digitales` / `esb-orquestacion-soa`, y contabiliza cuotas en `core-bancario-cobol` y `contabilidad-erp-connector`.
