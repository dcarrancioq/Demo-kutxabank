# Findings AS-IS — Demo-kutxabank

Assessment basado en evidencias del repositorio https://github.com/dcarrancioq/Demo-kutxabank (commit `043a6487905c39eeaedd5131999a723f409b34e1`). Quality gate: **PASS_WITH_DOCUMENTED_LIMITATIONS**.

## Cifras
- Aplicaciones: 46 accesibles (24 analizadas completas, 22 parciales por upstream) + 5 referencias no accesibles.
- Requisitos atómicos: 1294 (FR 539, SEC 37, CFG 201, BR 219, INT 216, UI 35, FLD 13, DATA 11, BAT 8, NFR 15).
- Findings: 132 (MEDIUM 65, HIGH 21, LOW 15, INFO 23, CRITICAL 8).
- Integraciones: 704 · dependencias: 234.
- Checklist Anexo A: 15686 evaluaciones (CONFIRMED 2150, UNKNOWN 13296, INFERRED 240).

## Navegación
- `as-is-landscape.html`: landscape interactivo · `discovery-progress.html`: dashboard · `assessment-completeness.md`: quality gate
- Registros: `source-inventory.json`, `application-inventory.csv`, `dependency-inventory.csv`, `integration-inventory.json`, `evidence-registry.json`, `requirements-master.jsonl`, `findings-master.csv`, `technology-checklist-master.csv`, `data-entities.csv`, `batch-jobs.csv`, `screens.csv`, `banking-capability-coverage.csv`, `unresolved-references.csv`, `discovery-coverage.json`, `discovery-state.json`
- Por aplicación (`APP-xxx-*`): `SDD-AS-IS-APP-xxx.docx`, `tech-security-report.html`, `requirements.jsonl/csv`, `evidence.json`, `findings.csv`, `technology-checklist.csv`, `components.csv`, `screens.csv`, `business-rules.csv`, `integrations.csv`, `data-model.csv`, `batch-jobs.csv`, `traceability.csv`, `gaps.md`, `context-diagram.mmd`
- `_generator/`: scripts reproducibles que generan todos los artefactos a partir del repositorio (no modifican código fuente).

## Estados de evidencia
`CONFIRMED`, `CONFIRMED_DISABLED`, `INFERRED`, `CONFLICTING`, `UNKNOWN`, `NOT_ACCESSIBLE`, `NOT_ASSESSED`, `PARTIALLY_ANALYZED`. La ausencia de evidencia no se presenta como evidencia de ausencia.

## Aplicaciones
| ID | Aplicación | Capa | Tecnología | Estado | Req. | Findings |
|---|---|---|---|---|---|---|
| APP-001 | [api-gateway-config](APP-001-api-gateway-config/tech-security-report.html) | middleware | Kong Declarative YAML | ANALYZED | 17 | 6 |
| APP-002 | [esb-orquestacion-soa](APP-002-esb-orquestacion-soa/tech-security-report.html) | middleware | XML/WSDL/IBM MQ | PARTIALLY_ANALYZED | 41 | 4 |
| APP-003 | [infra-observabilidad-iac](APP-003-infra-observabilidad-iac/tech-security-report.html) | transversal-infra | Terraform/CMDB/Host+Cloud | ANALYZED | 177 | 4 |
| APP-004 | [antifraude-aml-engine](APP-004-antifraude-aml-engine/tech-security-report.html) | control-backoffice | Python/Kafka Streaming | PARTIALLY_ANALYZED | 22 | 4 |
| APP-005 | [banca-empresas-instituciones](APP-005-banca-empresas-instituciones/tech-security-report.html) | backend-productos | Java Spring Boot | ANALYZED | 16 | 2 |
| APP-006 | [banca-movil-app](APP-006-banca-movil-app/tech-security-report.html) | canales | React Native/TypeScript | PARTIALLY_ANALYZED | 30 | 3 |
| APP-007 | [banca-online-web](APP-007-banca-online-web/tech-security-report.html) | canales | React 18/TypeScript | PARTIALLY_ANALYZED | 79 | 7 |
| APP-008 | [banca-privada-patrimonios](APP-008-banca-privada-patrimonios/tech-security-report.html) | pagos-mercados | React/TS + Java | PARTIALLY_ANALYZED | 24 | 3 |
| APP-009 | [bancaseguros-vida-novida](APP-009-bancaseguros-vida-novida/tech-security-report.html) | backend-productos | Java REST/SOAP | ANALYZED | 14 | 2 |
| APP-010 | [bff-canales-digitales](APP-010-bff-canales-digitales/tech-security-report.html) | middleware | Java 17/Spring Boot | PARTIALLY_ANALYZED | 42 | 7 |
| APP-011 | [bi-cuadros-mando-analitica](APP-011-bi-cuadros-mando-analitica/tech-security-report.html) | datos-inteligencia | Semantic YAML/SQL BI | ANALYZED | 17 | 1 |
| APP-012 | [ciberseguridad-siem-soc](APP-012-ciberseguridad-siem-soc/tech-security-report.html) | transversal-seguridad | SIEM/WAF/SOC YAML | ANALYZED | 14 | 1 |
| APP-013 | [comercio-exterior-avales](APP-013-comercio-exterior-avales/tech-security-report.html) | pagos-mercados | Java/SWIFT MT700 | ANALYZED | 14 | 2 |
| APP-014 | [contabilidad-erp-connector](APP-014-contabilidad-erp-connector/tech-security-report.html) | control-backoffice | Java/SQL Batch | PARTIALLY_ANALYZED | 17 | 2 |
| APP-015 | [contact-center-ivr-bots](APP-015-contact-center-ivr-bots/tech-security-report.html) | canales | Python/SIP/CTI/GenAI | ANALYZED | 18 | 4 |
| APP-016 | [core-bancario-cobol](APP-016-core-bancario-cobol/tech-security-report.html) | backend-productos | COBOL/CICS/DB2/JCL | PARTIALLY_ANALYZED | 36 | 4 |
| APP-017 | [corporativo-rrhh-compras-legal](APP-017-corporativo-rrhh-compras-legal/tech-security-report.html) | control-backoffice | Python/ERP Bridge | ANALYZED | 14 | 1 |
| APP-018 | [criptografia-hsm-claves](APP-018-criptografia-hsm-claves/tech-security-report.html) | transversal-seguridad | Java/PKCS11/HSM | ANALYZED | 12 | 1 |
| APP-019 | [crm-comercial-360](APP-019-crm-comercial-360/tech-security-report.html) | comercial-procesos | Java Spring Boot | PARTIALLY_ANALYZED | 19 | 4 |
| APP-020 | [custodia-valores-broker](APP-020-custodia-valores-broker/tech-security-report.html) | pagos-mercados | Java/SWIFT MT-MX | ANALYZED | 14 | 2 |
| APP-021 | [data-warehouse-corporativo](APP-021-data-warehouse-corporativo/tech-security-report.html) | datos-inteligencia | SQL/dbt DWH | ANALYZED | 13 | 1 |
| APP-022 | [devsecops-entrega-continua](APP-022-devsecops-entrega-continua/tech-security-report.html) | transversal-infra | CI/CD/SAST/DAST YAML | ANALYZED | 12 | 2 |
| APP-023 | [event-streaming-platform](APP-023-event-streaming-platform/tech-security-report.html) | middleware | Kafka/Debezium CDC | PARTIALLY_ANALYZED | 26 | 3 |
| APP-024 | [financiacion-consumo-pos](APP-024-financiacion-consumo-pos/tech-security-report.html) | backend-productos | Java Spring Boot | ANALYZED | 14 | 2 |
| APP-025 | [gestion-activos-pensiones-seguros](APP-025-gestion-activos-pensiones-seguros/tech-security-report.html) | backend-productos | Java + Python (Fondos) | ANALYZED | 14 | 2 |
| APP-026 | [gestion-documental-ecm](APP-026-gestion-documental-ecm/tech-security-report.html) | comercial-procesos | Java/CMIS/ECM | PARTIALLY_ANALYZED | 17 | 3 |
| APP-027 | [gestion-hipotecaria-core](APP-027-gestion-hipotecaria-core/tech-security-report.html) | backend-productos | COBOL + Java | PARTIALLY_ANALYZED | 24 | 3 |
| APP-028 | [gobierno-seguridad-resiliencia](APP-028-gobierno-seguridad-resiliencia/tech-security-report.html) | transversal-seguridad | DORA/PCI-DSS Controls | ANALYZED | 14 | 1 |
| APP-029 | [hub-pagos-iso20022](APP-029-hub-pagos-iso20022/tech-security-report.html) | pagos-mercados | Java Spring Boot/XML | PARTIALLY_ANALYZED | 30 | 4 |
| APP-030 | [iam-autenticacion-sca](APP-030-iam-autenticacion-sca/tech-security-report.html) | transversal-seguridad | Node.js/OIDC/SAML/SCA | PARTIALLY_ANALYZED | 26 | 7 |
| APP-031 | [mdm-dato-maestro-cliente](APP-031-mdm-dato-maestro-cliente/tech-security-report.html) | datos-inteligencia | Python/SQL MDM | PARTIALLY_ANALYZED | 174 | 2 |
| APP-032 | [motor-riesgos-scoring](APP-032-motor-riesgos-scoring/tech-security-report.html) | control-backoffice | Python/SQL | PARTIALLY_ANALYZED | 21 | 3 |
| APP-033 | [oficinas-terminal-financiero](APP-033-oficinas-terminal-financiero/tech-security-report.html) | canales | Java Swing/JSP Legacy | ANALYZED | 23 | 4 |
| APP-034 | [onboarding-digital-kyc](APP-034-onboarding-digital-kyc/tech-security-report.html) | comercial-procesos | Node.js/TypeScript | PARTIALLY_ANALYZED | 23 | 4 |
| APP-035 | [originacion-hipotecas-bpm](APP-035-originacion-hipotecas-bpm/tech-security-report.html) | comercial-procesos | Java/BPMN 2.0 | ANALYZED | 16 | 2 |
| APP-036 | [orquestacion-bpm-reglas](APP-036-orquestacion-bpm-reglas/tech-security-report.html) | comercial-procesos | Java/Drools/DMN | PARTIALLY_ANALYZED | 20 | 4 |
| APP-037 | [planes-pensiones-prevision](APP-037-planes-pensiones-prevision/tech-security-report.html) | backend-productos | Python/SQL | ANALYZED | 14 | 1 |
| APP-038 | [plataforma-datos-lakehouse](APP-038-plataforma-datos-lakehouse/tech-security-report.html) | datos-inteligencia | PySpark/Airflow (Ingesta + Lakehouse) | ANALYZED | 19 | 1 |
| APP-039 | [plataforma-ml-genai-gobierno](APP-039-plataforma-ml-genai-gobierno/tech-security-report.html) | datos-inteligencia | Python/ML/RAG/Catálogo | ANALYZED | 13 | 1 |
| APP-040 | [portal-open-banking-psd2](APP-040-portal-open-banking-psd2/tech-security-report.html) | canales | Node.js/Express/mTLS | PARTIALLY_ANALYZED | 25 | 4 |
| APP-041 | [recobros-morosidad-adjudicados](APP-041-recobros-morosidad-adjudicados/tech-security-report.html) | control-backoffice | Python/SQL | ANALYZED | 15 | 1 |
| APP-042 | [red-cajeros-atm-tpv](APP-042-red-cajeros-atm-tpv/tech-security-report.html) | canales | C (NDC/DDC/ISO 8583) | PARTIALLY_ANALYZED | 20 | 3 |
| APP-043 | [reporting-regulatorio-batch](APP-043-reporting-regulatorio-batch/tech-security-report.html) | control-backoffice | Python/SQL/XML | ANALYZED | 13 | 1 |
| APP-044 | [tarjetas-medios-pago](APP-044-tarjetas-medios-pago/tech-security-report.html) | backend-productos | C (ISO 8583) + Java | PARTIALLY_ANALYZED | 25 | 5 |
| APP-045 | [tesoreria-mercados-adapter](APP-045-tesoreria-mercados-adapter/tech-security-report.html) | pagos-mercados | Python/FIX + Java | PARTIALLY_ANALYZED | 22 | 2 |
| APP-046 | [transferencia-ficheros-mft](APP-046-transferencia-ficheros-mft/tech-security-report.html) | middleware | MFT/SFTP/AS2 YAML | ANALYZED | 24 | 2 |
