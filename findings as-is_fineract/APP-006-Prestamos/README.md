# APP-006 — Préstamos (cartera crediticia)

Productos y cuentas de préstamo, calendario de amortización (acumulativo y progresivo), desembolsos, reembolsos, cargos, reestructuraciones, morosidad, garantías y avalistas, COB de préstamos.

- Capa bancaria: Préstamos y riesgo · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, XML
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-loan, fineract-progressive-loan, fineract-progressive-loan-embeddable-schedule-generator, fineract-provider, fineract-working-capital-loan
- Límite de aplicación: Reglas de agrupación: package:portfolio/loanaccount, package:portfolio/loanproduct, package:portfolio/loanaccount (test); 1212 ficheros (1020 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 1212 (1020) |
| Líneas de producción | 141287 |
| Endpoints REST | 146 |
| Entidades / tablas | 62 / 63 |
| Jobs / pasos COB | 11 / 11 |
| Eventos de negocio | 1 |
| Requisitos | 2737 (VAL 842, BR 447, FLD 354, ERR 347, INT 252, FR 179, TRX 132, DATA 67, AUTH 65, CFG 29, BAT 22, UI 1) |
| Findings | 6 (MEDIUM 2, LOW 4) |
| Checklist 341 puntos | INVENTORIED 202, NOT_ACCESSIBLE 73, UNKNOWN 27, CONTROL_EXISTING 20, FINDING_CONFIRMED 17, POTENTIAL_RISK 2 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-006.docx)
- [Informe interactivo de findings (HTML)](findings-APP-006.html)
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
| APP-006-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-006-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (71 FKs) |
| APP-006-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-006-FND-COD-002 | LOW | Clases de gran tamaño (≥1.500 líneas): 171 |
| APP-006-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (39 ocurrencias) |
| APP-006-FND-COD-003 | LOW | Operaciones no implementadas (UnsupportedOperationException «not implemented»): 6 |

[Volver al índice AS-IS](../README.md)
