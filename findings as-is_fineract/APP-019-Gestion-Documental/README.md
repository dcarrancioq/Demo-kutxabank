# APP-019 — Gestión documental e imágenes

Documentos e imágenes de entidades con almacenamiento en fichero o Amazon S3.

- Capa bancaria: Información y reporting · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-document, fineract-provider
- Límite de aplicación: Reglas de agrupación: package:infrastructure/documentmanagement, package:infrastructure/contentstore, dir:fineract-document; 100 ficheros (82 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 100 (82) |
| Líneas de producción | 4941 |
| Endpoints REST | 6 |
| Entidades / tablas | 0 / 2 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 92 (ERR 44, CFG 13, INT 10, TRX 7, FR 6, VAL 4, BR 3, DATA 2, FLD 1, NFR 1, UI 1) |
| Findings | 1 (MEDIUM 1) |
| Checklist 341 puntos | INVENTORIED 200, NOT_ACCESSIBLE 72, UNKNOWN 35, NOT_APPLICABLE 16, CONTROL_EXISTING 14, FINDING_CONFIRMED 4 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-019.docx)
- [Informe interactivo de findings (HTML)](findings-APP-019.html)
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
| APP-019-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |

[Volver al índice AS-IS](../README.md)
