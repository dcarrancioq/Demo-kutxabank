# APP-015 — Eventos de negocio internos y externos

Publicación de eventos de negocio (Avro) vía Kafka/JMS, outbox de eventos externos y configuración de eventos.

- Capa bancaria: Integración · Tipo: PLATFORM_SERVICE · Tecnología principal: Java 25 / Spring Boot · Java, Avro schema
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-accounting, fineract-avro-schemas, fineract-core, fineract-document, fineract-loan, fineract-provider, fineract-shares, fineract-working-capital-loan
- Límite de aplicación: Reglas de agrupación: package:infrastructure/event, dir:fineract-avro-schemas, package:infrastructure/event (test); 491 ficheros (348 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 491 (348) |
| Líneas de producción | 14880 |
| Endpoints REST | 4 |
| Entidades / tablas | 2 / 2 |
| Jobs / pasos COB | 2 / 0 |
| Eventos de negocio | 191 |
| Requisitos | 173 (INT 112, CFG 21, ERR 19, NFR 10, FR 3, TRX 3, BAT 2, DATA 2, UI 1) |
| Findings | 2 (MEDIUM 1, LOW 1) |
| Checklist 341 puntos | INVENTORIED 211, NOT_ACCESSIBLE 73, UNKNOWN 31, CONTROL_EXISTING 19, FINDING_CONFIRMED 7 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-015.docx)
- [Informe interactivo de findings (HTML)](findings-APP-015.html)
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
| APP-015-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-015-FND-INT-001 | LOW | Eventos externos con esquemas Avro pero sin especificación AsyncAPI |

[Volver al índice AS-IS](../README.md)
