# APP-017 — Comunicaciones: campañas SMS/email, notificaciones y push

Campañas SMS/email, envío a SMS gateway, notificaciones internas y push (GCM/FCM).

- Capa bancaria: Canales y red comercial · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider
- Límite de aplicación: Reglas de agrupación: package:infrastructure/campaigns, package:notification, package:infrastructure/sms; 211 ficheros (190 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 211 (190) |
| Líneas de producción | 17071 |
| Endpoints REST | 36 |
| Entidades / tablas | 7 / 10 |
| Jobs / pasos COB | 6 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 387 (ERR 93, VAL 75, INT 41, FLD 37, FR 37, AUTH 36, BR 28, TRX 22, DATA 10, BAT 6, CFG 1, UI 1) |
| Findings | 3 (MEDIUM 2, LOW 1) |
| Checklist 341 puntos | INVENTORIED 205, NOT_ACCESSIBLE 73, UNKNOWN 34, CONTROL_EXISTING 17, FINDING_CONFIRMED 9, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-017.docx)
- [Informe interactivo de findings (HTML)](findings-APP-017.html)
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
| APP-017-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-017-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (11 FKs) |
| APP-017-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (13 ocurrencias) |

[Volver al índice AS-IS](../README.md)
