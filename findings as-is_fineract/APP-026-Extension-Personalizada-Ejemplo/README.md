# APP-026 — Extensiones personalizadas de ejemplo (custom/acme)

Módulos de ejemplo que demuestran la sustitución de servicios y pasos COB mediante Spring.

- Capa bancaria: Plataforma tecnológica · Tipo: SAMPLE_EXTENSION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: custom
- Límite de aplicación: Reglas de agrupación: dir:custom; 53 ficheros (13 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 53 (13) |
| Líneas de producción | 537 |
| Endpoints REST | 0 |
| Entidades / tablas | 0 / 0 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 1 |
| Requisitos | 5 (ERR 3, INT 1, UI 1) |
| Findings | 2 (LOW 2) |
| Checklist 341 puntos | INVENTORIED 183, NOT_ACCESSIBLE 72, UNKNOWN 36, NOT_APPLICABLE 35, CONTROL_EXISTING 9, FINDING_CONFIRMED 6 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-026.docx)
- [Informe interactivo de findings (HTML)](findings-APP-026.html)
- [requirements.jsonl](requirements.jsonl) · [requirements.csv](requirements.csv)
- [findings.csv](findings.csv) · [assessment-checklist.csv](assessment-checklist.csv)
- [evidence.json](evidence.json) · [source-coverage.json](source-coverage.json) · [component-inventory.json](component-inventory.json)
- [screen-catalogue.json](screen-catalogue.json) · [business-rules.json](business-rules.json) · [integration-catalogue.json](integration-catalogue.json)
- [data-dictionary.json](data-dictionary.json) · [data-lineage.json](data-lineage.json) · [batch-catalogue.json](batch-catalogue.json)
- [traceability-matrix.csv](traceability-matrix.csv) · [knowledge-gaps.md](knowledge-gaps.md) · [functional-requirements.json](functional-requirements.json)
- Diagramas: [context.mmd](diagrams/context.mmd) · [context.png](diagrams/context.png)

## Findings

| ID | Severidad | Título |
|---|---|---|
| APP-026-FND-COD-001 | LOW | Operaciones no implementadas (UnsupportedOperationException «not implemented»): 3 |
| APP-026-FND-DEP-001 | LOW | Extensiones custom acopladas a paquetes internos del core |

[Volver al índice AS-IS](../README.md)
