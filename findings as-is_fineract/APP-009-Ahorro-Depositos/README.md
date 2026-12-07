# APP-009 — Ahorro y depósitos

Cuentas de ahorro, depósitos a plazo fijo y recurrentes, tablas de tipos de interés, retenciones, bloqueos, inactividad y COB de ahorro.

- Capa bancaria: Cuentas y depósitos · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, XML
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider, fineract-savings
- Límite de aplicación: Reglas de agrupación: package:portfolio/savings, package:portfolio/interestratechart, package:portfolio/savings (test); 584 ficheros (496 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 584 (496) |
| Líneas de producción | 74622 |
| Endpoints REST | 103 |
| Entidades / tablas | 34 / 23 |
| Jobs / pasos COB | 10 / 6 |
| Eventos de negocio | 1 |
| Requisitos | 1965 (VAL 693, FLD 282, BR 206, ERR 199, AUTH 168, FR 143, INT 115, TRX 102, DATA 36, BAT 16, CFG 4, UI 1) |
| Findings | 5 (MEDIUM 2, LOW 3) |
| Checklist 341 puntos | INVENTORIED 203, NOT_ACCESSIBLE 73, UNKNOWN 29, CONTROL_EXISTING 19, FINDING_CONFIRMED 15, POTENTIAL_RISK 2 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-009.docx)
- [Informe interactivo de findings (HTML)](findings-APP-009.html)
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
| APP-009-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-009-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (23 FKs) |
| APP-009-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-009-FND-COD-002 | LOW | Clases de gran tamaño (≥1.500 líneas): 2 |
| APP-009-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (41 ocurrencias) |

[Volver al índice AS-IS](../README.md)
