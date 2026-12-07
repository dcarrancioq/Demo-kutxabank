# APP-002 — Seguridad, usuarios y control de acceso

Autenticación (Basic, OAuth2, 2FA), usuarios, roles, permisos, política de contraseñas y control de acceso a datos por oficina.

- Capa bancaria: Seguridad e identidad · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider, fineract-security
- Límite de aplicación: Reglas de agrupación: package:infrastructure/security, package:useradministration, package:infrastructure/security (test); 220 ficheros (181 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 220 (181) |
| Líneas de producción | 14756 |
| Endpoints REST | 35 |
| Entidades / tablas | 7 / 12 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 433 (ERR 118, AUTH 109, INT 37, VAL 31, CFG 28, FR 28, BR 21, TRX 21, FLD 17, DATA 12, SEC 10, UI 1) |
| Findings | 7 (MEDIUM 2, LOW 2, INFORMATIONAL 3) |
| Checklist 341 puntos | INVENTORIED 192, NOT_ACCESSIBLE 72, UNKNOWN 30, CONTROL_EXISTING 18, NOT_APPLICABLE 16, FINDING_CONFIRMED 10, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-002.docx)
- [Informe interactivo de findings (HTML)](findings-APP-002.html)
- [requirements.jsonl](requirements.jsonl) · [requirements.csv](requirements.csv)
- [findings.csv](findings.csv) · [assessment-checklist.csv](assessment-checklist.csv)
- [evidence.json](evidence.json) · [source-coverage.json](source-coverage.json) · [component-inventory.json](component-inventory.json)
- [screen-catalogue.json](screen-catalogue.json) · [business-rules.json](business-rules.json) · [integration-catalogue.json](integration-catalogue.json)
- [data-dictionary.json](data-dictionary.json) · [data-lineage.json](data-lineage.json) · [batch-catalogue.json](batch-catalogue.json)
- [traceability-matrix.csv](traceability-matrix.csv) · [knowledge-gaps.md](knowledge-gaps.md) · [functional-requirements.json](functional-requirements.json)
- Diagramas: [context.mmd](diagrams/context.mmd) · [context.png](diagrams/context.png) · [data-model.mmd](diagrams/data-model.mmd)

## Findings

| ID | Severidad | Título |
|---|---|---|
| APP-002-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-002-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (2 FKs) |
| APP-002-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (10 ocurrencias) |
| APP-002-FND-SEC-004 | LOW | Registro de dirección de email en logs de depuración del flujo de recuperación de contraseña |
| APP-002-FND-SEC-002 | INFORMATIONAL | Keystore SSL autofirmado embebido en el JAR (uso indebido conocido) |
| APP-002-FND-SEC-003 | INFORMATIONAL | Controles no proporcionados por la aplicación: rate limiting, cifrado en reposo e inmutabilidad de auditoría |
| APP-002-FND-SEC-005 | INFORMATIONAL | Autenticación Basic habilitada por defecto; OAuth2 y 2FA requieren configuración del operador |

[Volver al índice AS-IS](../README.md)
