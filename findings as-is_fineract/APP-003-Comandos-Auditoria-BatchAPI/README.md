# APP-003 — Procesamiento de comandos, maker-checker, auditoría y Batch API

Pipeline de comandos legacy (CommandWrapper/@CommandType) y tipado (CommandDispatcher), maker-checker, auditoría de comandos, idempotencia y API Batch transaccional.

- Capa bancaria: Plataforma tecnológica · Tipo: PLATFORM_SERVICE · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-command, fineract-command-async, fineract-command-audit, fineract-command-disruptor, fineract-command-idempotency, fineract-command-jdbc, fineract-command-test, fineract-core, fineract-provider, fineract-working-capital-loan
- Límite de aplicación: Reglas de agrupación: package:batch, package:command, package:batch (test); 395 ficheros (223 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 395 (223) |
| Líneas de producción | 21880 |
| Endpoints REST | 8 |
| Entidades / tablas | 1 / 2 |
| Jobs / pasos COB | 1 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 110 (ERR 62, CFG 18, INT 8, BR 7, FR 6, DATA 2, SEC 2, TRX 2, BAT 1, NFR 1, UI 1) |
| Findings | 4 (MEDIUM 2, LOW 2) |
| Checklist 341 puntos | INVENTORIED 205, NOT_ACCESSIBLE 73, UNKNOWN 28, CONTROL_EXISTING 21, FINDING_CONFIRMED 12, POTENTIAL_RISK 2 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-003.docx)
- [Informe interactivo de findings (HTML)](findings-APP-003.html)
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
| APP-003-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-003-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (2 FKs) |
| APP-003-FND-COD-001 | LOW | Clases de gran tamaño (≥1.500 líneas): 1 |
| APP-003-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (3 ocurrencias) |

[Volver al índice AS-IS](../README.md)
