# Discovery log

Repositorio https://github.com/dcarrancioq/Demo-kutxabank · commit `043a6487905c39eeaedd5131999a723f409b34e1` · generado 2026-12-07

## Iteración 1 — Descubrimiento inicial desde semillas, documentación y dependencias directas
- Nuevas aplicaciones: **43** (antifraude-aml-engine, banca-empresas-instituciones, banca-movil-app, banca-online-web, banca-privada-patrimonios, bancaseguros-vida-novida, bff-canales-digitales, bi-cuadros-mando-analitica, ciberseguridad-siem-soc, comercio-exterior-avales, contabilidad-erp-connector, contact-center-ivr-bots, core-bancario-cobol, corporativo-rrhh-compras-legal, criptografia-hsm-claves, crm-comercial-360, custodia-valores-broker, data-warehouse-corporativo, devsecops-entrega-continua, event-streaming-platform, financiacion-consumo-pos, gestion-activos-pensiones-seguros, gestion-documental-ecm, gestion-hipotecaria-core, gobierno-seguridad-resiliencia, hub-pagos-iso20022, iam-autenticacion-sca, mdm-dato-maestro-cliente, motor-riesgos-scoring, oficinas-terminal-financiero, onboarding-digital-kyc, originacion-hipotecas-bpm, orquestacion-bpm-reglas, planes-pensiones-prevision, plataforma-datos-lakehouse, plataforma-ml-genai-gobierno, portal-open-banking-psd2, recobros-morosidad-adjudicados, red-cajeros-atm-tpv, reporting-regulatorio-batch, tarjetas-medios-pago, tesoreria-mercados-adapter, transferencia-ficheros-mft)
- Procesadas como punto de partida: api-gateway-config, esb-orquestacion-soa, infra-observabilidad-iac, docs-arquitectura-funcional

## Iteración 2 — Expansión transitiva, referencias inversas e integraciones
- Nuevas aplicaciones: **0**
- Rondas de expansión transitiva: 1

## Iteración 3 — Análisis de huecos frente a estructura del repositorio, CMDB y arquitectura de referencia
- Nuevas aplicaciones: **0**
- Servicios CMDB sin carpeta: ninguno · carpetas sin entrada CMDB: ninguna

## Iteración 4 — Verificación de convergencia (re-ejecución completa de búsquedas)
- Nuevas aplicaciones: **0**

## Iteración 5 — Verificación de convergencia (re-ejecución completa de búsquedas)
- Nuevas aplicaciones: **0**

## Referencias no resueltas
- `banco-tradicional.local` — api-gateway-config/openapi/gateway-catalog.yaml:7 → NOT_ACCESSIBLE
- `external-supervisor-sftp` — transferencia-ficheros-mft/jobs/mft-routes.yaml:17 → NOT_ACCESSIBLE
- `kafka-broker-01.internal` — bff-canales-digitales/src/main/resources/application.yml:15 → NOT_ACCESSIBLE
- `legacy-libretas-decommissioned` — esb-orquestacion-soa/routes/esb-routing-table.xml:92 → NOT_ACCESSIBLE
- `mainframe-db2.internal` — event-streaming-platform/connectors/debezium-core-db2.json:5 → NOT_ACCESSIBLE

## Decisión de convergencia
Las iteraciones 4 y 5 re-ejecutaron todas las búsquedas (referencias directas, inversas, hostnames, colas, tópicos, rutas de ficheros) sin nuevas aplicaciones: convergencia alcanzada para el código propio. El análisis funcional de los componentes upstream queda como lote pendiente (no bloquea la convergencia del grafo de aplicaciones porque sus referencias bancarias están en el código propio).
