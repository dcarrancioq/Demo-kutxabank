# APP-008 — Préstamos de capital circulante (Working Capital Loan)

Productos y cuentas Working Capital Loan, incumplimientos (breach/near-breach), calendario y COB específico.

- Capa bancaria: Préstamos y riesgo · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, XML
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-working-capital-loan
- Límite de aplicación: Reglas de agrupación: package:portfolio/workingcapitalloan, liquibase-module:workingcapitalloan, package:portfolio/workingcapitalloan (test); 563 ficheros (379 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 563 (379) |
| Líneas de producción | 43381 |
| Endpoints REST | 88 |
| Entidades / tablas | 26 / 23 |
| Jobs / pasos COB | 0 / 8 |
| Eventos de negocio | 1 |
| Requisitos | 1204 (VAL 423, ERR 205, INT 143, FLD 132, BR 90, FR 82, TRX 53, AUTH 41, DATA 26, BAT 8, UI 1) |
| Findings | 3 (MEDIUM 2, LOW 1) |
| Checklist 341 puntos | INVENTORIED 206, NOT_ACCESSIBLE 73, UNKNOWN 30, CONTROL_EXISTING 20, FINDING_CONFIRMED 12 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-008.docx)
- [Informe interactivo de findings (HTML)](findings-APP-008.html)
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
| APP-008-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-008-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (40 FKs) |
| APP-008-FND-COD-001 | LOW | Clases de gran tamaño (≥1.500 líneas): 2 |

[Volver al índice AS-IS](../README.md)
