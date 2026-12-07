# APP-014 — Close-of-Business (COB) y planificación de jobs

Framework COB con Spring Batch (particionado local/remoto), pasos de negocio configurables, bloqueo de cuentas y planificador de jobs Quartz/Spring.

- Capa bancaria: Operaciones batch · Tipo: PLATFORM_SERVICE · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-cob, fineract-core, fineract-loan, fineract-progressive-loan, fineract-provider, fineract-savings, fineract-working-capital-loan
- Límite de aplicación: Reglas de agrupación: package:cob, package:infrastructure/jobs, package:infrastructure/jobs (test); 347 ficheros (280 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 347 (280) |
| Líneas de producción | 17869 |
| Endpoints REST | 30 |
| Entidades / tablas | 11 / 13 |
| Jobs / pasos COB | 8 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 243 (ERR 90, INT 34, CFG 28, NFR 22, FR 20, DATA 14, AUTH 9, TRX 9, BAT 8, FLD 3, VAL 3, BR 2, UI 1) |
| Findings | 4 (MEDIUM 2, LOW 2) |
| Checklist 341 puntos | INVENTORIED 205, NOT_ACCESSIBLE 73, UNKNOWN 29, CONTROL_EXISTING 19, FINDING_CONFIRMED 12, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-014.docx)
- [Informe interactivo de findings (HTML)](findings-APP-014.html)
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
| APP-014-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-014-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (14 FKs) |
| APP-014-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-014-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (2 ocurrencias) |

[Volver al índice AS-IS](../README.md)
