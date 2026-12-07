# Dominios TO-BE (PROPOSED) — Demo-kutxabank

Propuesta de arquitectura orientada a dominios inspirada en BIAN, derivada requisito a requisito del AS-IS (`../findings as-is`). Quality gate: **PASS_WITH_DOCUMENTED_LIMITATIONS**.

- Dominios: 14 · requisitos TO-BE: 2242 · integraciones TO-BE: 89
- Disposiciones de los 1294 requisitos AS-IS: CONTEXT 46, TRANSFORM 37, PLATFORM_CAPABILITY 208, PRESERVE_PENDING_VALIDATION 615, PRESERVE 374, RETIRE_CANDIDATE 14
- `to-be-landscape.html` (interactivo con Sankey), `modernization-progress.html`, `domain-inventory.csv`, `domain-mapping.csv`, `as-is-to-to-be-traceability.csv`, `requirements-master.jsonl`, `domain-dependencies.json`, `integration-master.json`, `data-ownership-matrix.csv`, `architecture-decisions.md`, `bian-reference.md`, `unassigned-requirements.csv`, `modernization-coverage.json`, `to-be-quality-gate.md`

| Dominio | Tipo | Aplicaciones AS-IS |
|---|---|---|
| [DOM-001 Canales y experiencia de cliente](DOM-001-Canales-y-Experiencia-Cliente/README.md) | BUSINESS | banca-movil-app, banca-online-web, bff-canales-digitales, contact-center-ivr-bots, oficinas-terminal-financiero, portal-open-banking-psd2 |
| [DOM-002 Cliente, onboarding y relación comercial](DOM-002-Cliente-Onboarding-CRM/README.md) | BUSINESS | crm-comercial-360, mdm-dato-maestro-cliente, onboarding-digital-kyc |
| [DOM-003 Cuentas, depósitos y posición](DOM-003-Cuentas-y-Depositos/README.md) | BUSINESS | core-bancario-cobol |
| [DOM-004 Préstamos, hipotecas y financiación](DOM-004-Prestamos-y-Financiacion/README.md) | BUSINESS | banca-empresas-instituciones, financiacion-consumo-pos, gestion-hipotecaria-core, originacion-hipotecas-bpm, orquestacion-bpm-reglas |
| [DOM-005 Pagos](DOM-005-Pagos/README.md) | BUSINESS | hub-pagos-iso20022 |
| [DOM-006 Tarjetas, cajeros y TPV](DOM-006-Tarjetas-ATM-TPV/README.md) | BUSINESS | red-cajeros-atm-tpv, tarjetas-medios-pago |
| [DOM-007 Inversión, pensiones y seguros](DOM-007-Inversion-Pensiones-Seguros/README.md) | BUSINESS | banca-privada-patrimonios, bancaseguros-vida-novida, custodia-valores-broker, gestion-activos-pensiones-seguros, planes-pensiones-prevision, tesoreria-mercados-adapter |
| [DOM-008 Comercio exterior y avales](DOM-008-Comercio-Exterior-Avales/README.md) | BUSINESS | comercio-exterior-avales |
| [DOM-009 Riesgo, fraude, AML y recobro](DOM-009-Riesgo-Fraude-Recobro/README.md) | BUSINESS | antifraude-aml-engine, motor-riesgos-scoring, recobros-morosidad-adjudicados |
| [DOM-010 Finanzas, contabilidad y reporting regulatorio](DOM-010-Finanzas-Contabilidad-Reporting/README.md) | BUSINESS | contabilidad-erp-connector, reporting-regulatorio-batch |
| [DOM-011 Datos, analítica e IA](DOM-011-Datos-Analitica-IA/README.md) | ENABLING | bi-cuadros-mando-analitica, data-warehouse-corporativo, plataforma-datos-lakehouse, plataforma-ml-genai-gobierno |
| [DOM-012 Seguridad, identidad y cumplimiento TI](DOM-012-Seguridad-Identidad-Cumplimiento/README.md) | ENABLING | ciberseguridad-siem-soc, criptografia-hsm-claves, gobierno-seguridad-resiliencia, iam-autenticacion-sca |
| [DOM-013 Integración y plataforma tecnológica](DOM-013-Integracion-y-Plataforma/README.md) | ENABLING | api-gateway-config, devsecops-entrega-continua, esb-orquestacion-soa, event-streaming-platform, infra-observabilidad-iac, transferencia-ficheros-mft |
| [DOM-014 Servicios corporativos y documental](DOM-014-Servicios-Corporativos-Documental/README.md) | SUPPORT | corporativo-rrhh-compras-legal, gestion-documental-ecm |
