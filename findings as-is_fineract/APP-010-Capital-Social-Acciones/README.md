# APP-010 — Capital social (acciones)

Productos y cuentas de acciones, compras/redenciones y dividendos.

- Capa bancaria: Cuentas y depósitos · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-core, fineract-provider, fineract-shares
- Límite de aplicación: Reglas de agrupación: package:portfolio/shareaccounts, package:portfolio/shareproducts, package:portfolio/accounts; 97 ficheros (91 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 97 (91) |
| Líneas de producción | 10844 |
| Endpoints REST | 13 |
| Entidades / tablas | 8 / 9 |
| Jobs / pasos COB | 1 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 260 (VAL 89, FLD 32, ERR 28, BR 23, AUTH 22, FR 22, TRX 17, INT 16, DATA 9, BAT 1, UI 1) |
| Findings | 3 (MEDIUM 2, LOW 1) |
| Checklist 341 puntos | INVENTORIED 203, NOT_ACCESSIBLE 73, UNKNOWN 37, CONTROL_EXISTING 16, FINDING_CONFIRMED 9, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-010.docx)
- [Informe interactivo de findings (HTML)](findings-APP-010.html)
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
| APP-010-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-010-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (15 FKs) |
| APP-010-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (10 ocurrencias) |

[Volver al índice AS-IS](../README.md)
