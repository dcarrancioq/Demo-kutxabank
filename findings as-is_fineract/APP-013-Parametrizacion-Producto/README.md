# APP-013 — Parametrización financiera: cargos, impuestos, tipos, fondos y medios de pago

Definición de cargos/comisiones, impuestos, tipos (rates), tipos flotantes, fondos, tipos y detalles de pago.

- Capa bancaria: Productos · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-charge, fineract-core, fineract-fund, fineract-provider, fineract-rates, fineract-savings, fineract-tax
- Límite de aplicación: Reglas de agrupación: package:portfolio/charge, package:portfolio/tax, package:portfolio/floatingrates; 234 ficheros (212 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 234 (212) |
| Líneas de producción | 16261 |
| Endpoints REST | 33 |
| Entidades / tablas | 11 / 11 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 311 (ERR 84, VAL 68, FR 33, INT 33, FLD 28, AUTH 23, TRX 16, BR 14, DATA 11, UI 1) |
| Findings | 4 (MEDIUM 2, LOW 2) |
| Checklist 341 puntos | INVENTORIED 193, NOT_ACCESSIBLE 72, UNKNOWN 31, NOT_APPLICABLE 16, CONTROL_EXISTING 14, FINDING_CONFIRMED 12, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-013.docx)
- [Informe interactivo de findings (HTML)](findings-APP-013.html)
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
| APP-013-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-013-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (17 FKs) |
| APP-013-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-013-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (32 ocurrencias) |

[Volver al índice AS-IS](../README.md)
