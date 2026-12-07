# APP-011 — Contabilidad general, cierres y provisiones

Plan de cuentas, asientos, reglas contables, mapeo producto-cuenta, cierres, devengos, balance de comprobación, resultados retenidos y provisiones por pérdidas.

- Capa bancaria: Finanzas y contabilidad · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-accounting, fineract-core, fineract-loan, fineract-provider
- Límite de aplicación: Reglas de agrupación: package:accounting, package:accounting (test), package:organisation/provisioning; 329 ficheros (285 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 329 (285) |
| Líneas de producción | 30380 |
| Endpoints REST | 19 |
| Entidades / tablas | 15 / 15 |
| Jobs / pasos COB | 2 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 517 (ERR 119, VAL 116, FLD 78, BR 67, FR 34, AUTH 31, TRX 29, INT 20, DATA 15, CFG 5, BAT 2, UI 1) |
| Findings | 5 (MEDIUM 2, LOW 3) |
| Checklist 341 puntos | INVENTORIED 200, NOT_ACCESSIBLE 73, UNKNOWN 34, CONTROL_EXISTING 17, FINDING_CONFIRMED 15, POTENTIAL_RISK 2 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-011.docx)
- [Informe interactivo de findings (HTML)](findings-APP-011.html)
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
| APP-011-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-011-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (30 FKs) |
| APP-011-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-011-FND-COD-002 | LOW | Clases de gran tamaño (≥1.500 líneas): 2 |
| APP-011-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (10 ocurrencias) |

[Volver al índice AS-IS](../README.md)
