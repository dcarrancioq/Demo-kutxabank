# APP-012 — Transferencias entre cuentas e instrucciones permanentes

Transferencias internas entre cuentas, instrucciones permanentes, transferencias de clientes entre oficinas y asociaciones de cuentas.

- Capa bancaria: Pagos y transferencias · Tipo: BUSINESS_APPLICATION · Tecnología principal: Java 25 / Spring Boot · Java, Gradle (Groovy DSL)
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: fineract-account-transfer, fineract-core, fineract-loan, fineract-provider
- Límite de aplicación: Reglas de agrupación: package:portfolio/account, package:portfolio/account (test), package:portfolio/transfer; 137 ficheros (114 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 137 (114) |
| Líneas de producción | 13133 |
| Endpoints REST | 8 |
| Entidades / tablas | 5 / 5 |
| Jobs / pasos COB | 1 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 167 (ERR 34, VAL 33, FLD 26, BR 20, TRX 17, FR 16, INT 8, AUTH 6, DATA 5, BAT 1, UI 1) |
| Findings | 4 (MEDIUM 2, LOW 2) |
| Checklist 341 puntos | INVENTORIED 203, NOT_ACCESSIBLE 73, UNKNOWN 32, CONTROL_EXISTING 18, FINDING_CONFIRMED 12, POTENTIAL_RISK 3 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-012.docx)
- [Informe interactivo de findings (HTML)](findings-APP-012.html)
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
| APP-012-FND-ARQ-001 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-012-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (17 FKs) |
| APP-012-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-012-FND-SEC-001 | LOW | Construcción de SQL por concatenación de cadenas (15 ocurrencias) |

[Volver al índice AS-IS](../README.md)
