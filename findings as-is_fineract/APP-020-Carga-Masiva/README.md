# APP-020 — Carga masiva (bulk import)

Plantillas y procesamiento de importación masiva de entidades mediante hojas Excel.

- Capa bancaria: Operaciones batch · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider, fineract-shares
- Límite de aplicación: Reglas de agrupación: package:infrastructure/bulkimport, package:infrastructure/bulkimport (test); 158 ficheros (106 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 158 (106) |
| Líneas de producción | 17918 |
| Endpoints REST | 3 |
| Entidades / tablas | 1 / 1 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 51 (ERR 34, BR 9, FR 3, INT 3, DATA 1, UI 1) |
| Findings | 2 (MEDIUM 2) |
| Checklist 341 puntos | INVENTORIED 198, NOT_ACCESSIBLE 72, UNKNOWN 35, NOT_APPLICABLE 16, CONTROL_EXISTING 11, FINDING_CONFIRMED 9 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-020.docx)
- [Informe interactivo de findings (HTML)](findings-APP-020.html)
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
| APP-020-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-020-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (2 FKs) |

[Volver al índice AS-IS](../README.md)
