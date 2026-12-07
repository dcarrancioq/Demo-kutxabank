# APP-024 — Encuestas y medición de desempeño social (SPM)

Encuestas SPM, escalas de puntuación y encuestas basadas en datatables.

- Capa bancaria: Clientes · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-provider
- Límite de aplicación: Reglas de agrupación: package:spm, package:infrastructure/survey, package:infrastructure/survey (test); 68 ficheros (65 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 68 (65) |
| Líneas de producción | 4710 |
| Endpoints REST | 24 |
| Entidades / tablas | 7 / 9 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 97 (INT 24, FR 16, VAL 14, FLD 13, ERR 12, DATA 9, TRX 7, BR 1, UI 1) |
| Findings | 2 (MEDIUM 1, LOW 1) |
| Checklist 341 puntos | INVENTORIED 194, NOT_ACCESSIBLE 72, UNKNOWN 40, NOT_APPLICABLE 16, CONTROL_EXISTING 11, FINDING_CONFIRMED 5, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-024.docx)
- [Informe interactivo de findings (HTML)](findings-APP-024.html)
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
| APP-024-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (2 FKs) |
| APP-024-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (11 ocurrencias) |

[Volver al índice AS-IS](../README.md)
