# APP-022 — Integración con buró de crédito

Configuración de burós de crédito y obtención/almacenamiento de informes de crédito.

- Capa bancaria: Préstamos y riesgo · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-provider
- Límite de aplicación: Reglas de agrupación: package:infrastructure/creditbureau, package:infrastructure/creditbureau (test); 67 ficheros (62 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 67 (62) |
| Líneas de producción | 4468 |
| Endpoints REST | 17 |
| Entidades / tablas | 6 / 6 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 135 (VAL 31, FLD 21, ERR 19, INT 18, FR 16, TRX 10, AUTH 9, DATA 6, BR 4, UI 1) |
| Findings | 2 (MEDIUM 1, LOW 1) |
| Checklist 341 puntos | INVENTORIED 196, NOT_ACCESSIBLE 72, UNKNOWN 39, NOT_APPLICABLE 16, CONTROL_EXISTING 10, FINDING_CONFIRMED 5, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-022.docx)
- [Informe interactivo de findings (HTML)](findings-APP-022.html)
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
| APP-022-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (1 FKs) |
| APP-022-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (9 ocurrencias) |

[Volver al índice AS-IS](../README.md)
