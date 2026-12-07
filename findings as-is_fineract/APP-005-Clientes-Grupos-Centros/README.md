# APP-005 — Clientes, grupos, centros y reuniones

Alta y ciclo de vida de clientes, grupos y centros, direcciones, identificadores, notas, calendarios/reuniones, hojas de cobro y búsqueda.

- Capa bancaria: Clientes · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-loan, fineract-progressive-loan, fineract-provider, fineract-savings, fineract-shares
- Límite de aplicación: Reglas de agrupación: package:portfolio/client, package:portfolio/group, package:portfolio/calendar; 567 ficheros (521 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 567 (521) |
| Líneas de producción | 49440 |
| Endpoints REST | 102 |
| Entidades / tablas | 21 / 22 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 1033 (ERR 182, AUTH 181, VAL 151, BR 121, INT 112, FR 111, FLD 85, TRX 67, DATA 22, UI 1) |
| Findings | 4 (MEDIUM 2, LOW 2) |
| Checklist 341 puntos | INVENTORIED 192, NOT_ACCESSIBLE 72, UNKNOWN 29, CONTROL_EXISTING 17, NOT_APPLICABLE 16, FINDING_CONFIRMED 12, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-005.docx)
- [Informe interactivo de findings (HTML)](findings-APP-005.html)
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
| APP-005-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-005-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (47 FKs) |
| APP-005-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-005-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (37 ocurrencias) |

[Volver al índice AS-IS](../README.md)
