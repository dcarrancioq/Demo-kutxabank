# APP-007 — Originación de préstamos

Módulo fineract-loan-origination: originadores y su vinculación con préstamos.

- Capa bancaria: Préstamos y riesgo · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, XML
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-loan-origination
- Límite de aplicación: Reglas de agrupación: package:portfolio/loanorigination, package:portfolio/loanorigination (test), liquibase-module:loanorigination; 77 ficheros (59 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 77 (59) |
| Líneas de producción | 4009 |
| Endpoints REST | 29 |
| Entidades / tablas | 3 / 3 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 136 (ERR 43, INT 29, BR 15, FR 15, VAL 10, AUTH 8, FLD 6, TRX 6, DATA 3, UI 1) |
| Findings | 2 (MEDIUM 2) |
| Checklist 341 puntos | INVENTORIED 195, NOT_ACCESSIBLE 72, UNKNOWN 35, NOT_APPLICABLE 16, CONTROL_EXISTING 14, FINDING_CONFIRMED 9 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-007.docx)
- [Informe interactivo de findings (HTML)](findings-APP-007.html)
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
| APP-007-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-007-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (10 FKs) |

[Volver al índice AS-IS](../README.md)
