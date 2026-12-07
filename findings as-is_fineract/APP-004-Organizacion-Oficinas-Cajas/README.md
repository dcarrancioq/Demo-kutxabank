# APP-004 — Organización: oficinas, personal, cajas, festivos y divisas

Jerarquía de oficinas, personal, cajeros/tellers, festivos, días laborables y monedas.

- Capa bancaria: Canales y red comercial · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-branch, fineract-core, fineract-provider
- Límite de aplicación: Reglas de agrupación: package:organisation, package:organisation (test), dir:fineract-branch; 204 ficheros (185 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 204 (185) |
| Líneas de producción | 15169 |
| Endpoints REST | 47 |
| Entidades / tablas | 11 / 11 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 377 (ERR 82, AUTH 62, VAL 58, INT 47, FR 45, FLD 38, TRX 20, BR 12, DATA 12, UI 1) |
| Findings | 4 (MEDIUM 2, LOW 2) |
| Checklist 341 puntos | INVENTORIED 192, NOT_ACCESSIBLE 72, UNKNOWN 31, NOT_APPLICABLE 16, CONTROL_EXISTING 15, FINDING_CONFIRMED 12, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-004.docx)
- [Informe interactivo de findings (HTML)](findings-APP-004.html)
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
| APP-004-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-004-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (3 FKs) |
| APP-004-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-004-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (18 ocurrencias) |

[Volver al índice AS-IS](../README.md)
