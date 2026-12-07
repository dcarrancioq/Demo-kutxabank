# APP-023 — Interoperabilidad de pagos

API de interoperabilidad (cuentas, cuotas, transferencias, identificadores) para switches de pago externos.

- Capa bancaria: Pagos y transferencias · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider, fineract-savings
- Límite de aplicación: Reglas de agrupación: package:interoperation, package:interoperation (test); 55 ficheros (54 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 55 (54) |
| Líneas de producción | 4700 |
| Endpoints REST | 19 |
| Entidades / tablas | 1 / 1 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 118 (VAL 22, FLD 21, INT 20, ERR 18, FR 17, BR 10, TRX 8, DATA 1, UI 1) |
| Findings | 3 (MEDIUM 2, LOW 1) |
| Checklist 341 puntos | INVENTORIED 193, NOT_ACCESSIBLE 72, UNKNOWN 37, NOT_APPLICABLE 16, CONTROL_EXISTING 11, FINDING_CONFIRMED 9, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-023.docx)
- [Informe interactivo de findings (HTML)](findings-APP-023.html)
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
| APP-023-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-023-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (1 FKs) |
| APP-023-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (1 ocurrencias) |

[Volver al índice AS-IS](../README.md)
