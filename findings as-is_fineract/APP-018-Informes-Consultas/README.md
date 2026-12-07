# APP-018 — Informes, consultas ad-hoc y tablas de datos

Informes stretchy/Pentaho, consultas ad-hoc, datatables extensibles, entity-datatable checks y envío programado de informes.

- Capa bancaria: Información y reporting · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider, fineract-report
- Límite de aplicación: Reglas de agrupación: package:infrastructure/dataqueries, package:infrastructure/reportmailingjob, package:infrastructure/dataqueries (test); 187 ficheros (161 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 187 (161) |
| Líneas de producción | 15872 |
| Endpoints REST | 25 |
| Entidades / tablas | 9 / 10 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 507 (FR 112, AUTH 99, ERR 93, VAL 80, FLD 38, INT 29, TRX 26, BR 15, DATA 10, CFG 2, NFR 1, SEC 1, UI 1) |
| Findings | 3 (MEDIUM 2, INFORMATIONAL 1) |
| Checklist 341 puntos | INVENTORIED 197, NOT_ACCESSIBLE 72, UNKNOWN 27, CONTROL_EXISTING 16, NOT_APPLICABLE 16, FINDING_CONFIRMED 9, POTENTIAL_RISK 4 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-018.docx)
- [Informe interactivo de findings (HTML)](findings-APP-018.html)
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
| APP-018-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-018-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (6 FKs) |
| APP-018-FND-SEC-001 | INFORMATIONAL | Construcción de SQL por concatenación de cadenas (21 ocurrencias) |

[Volver al índice AS-IS](../README.md)
