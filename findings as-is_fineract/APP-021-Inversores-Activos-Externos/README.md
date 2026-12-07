# APP-021 — Propietarios externos de activos (inversores)

Venta/recompra de préstamos a propietarios externos, transferencias de activos y contabilidad asociada.

- Capa bancaria: Préstamos y riesgo · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, XML
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-investor, fineract-provider
- Límite de aplicación: Reglas de agrupación: package:investor, liquibase-module:investor, package:investor (test); 169 ficheros (118 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 169 (118) |
| Líneas de producción | 7599 |
| Endpoints REST | 19 |
| Entidades / tablas | 9 / 9 |
| Jobs / pasos COB | 0 / 1 |
| Eventos de negocio | 1 |
| Requisitos | 240 (AUTH 95, ERR 56, INT 20, FR 19, VAL 15, BR 10, DATA 9, FLD 8, TRX 5, BAT 1, CFG 1, UI 1) |
| Findings | 2 (MEDIUM 2) |
| Checklist 341 puntos | INVENTORIED 209, NOT_ACCESSIBLE 73, UNKNOWN 32, CONTROL_EXISTING 18, FINDING_CONFIRMED 9 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-021.docx)
- [Informe interactivo de findings (HTML)](findings-APP-021.html)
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
| APP-021-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-021-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (25 FKs) |

[Volver al índice AS-IS](../README.md)
