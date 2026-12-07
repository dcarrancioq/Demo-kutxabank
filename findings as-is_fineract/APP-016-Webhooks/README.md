# APP-016 — Webhooks (hooks)

Registro de hooks y entrega HTTP (Web, SMS bridge, Twilio) tras comandos.

- Capa bancaria: Integración · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider
- Límite de aplicación: Reglas de agrupación: package:infrastructure/hooks, package:infrastructure/hooks (test); 62 ficheros (56 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 62 (56) |
| Líneas de producción | 3729 |
| Endpoints REST | 6 |
| Entidades / tablas | 5 / 5 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 50 (ERR 16, INT 9, FR 6, VAL 6, DATA 5, TRX 4, BR 3, UI 1) |
| Findings | 3 (MEDIUM 2, LOW 1) |
| Checklist 341 puntos | INVENTORIED 190, NOT_ACCESSIBLE 72, UNKNOWN 34, CONTROL_EXISTING 17, NOT_APPLICABLE 16, FINDING_CONFIRMED 9, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-016.docx)
- [Informe interactivo de findings (HTML)](findings-APP-016.html)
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
| APP-016-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-016-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (1 FKs) |
| APP-016-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (7 ocurrencias) |

[Volver al índice AS-IS](../README.md)
