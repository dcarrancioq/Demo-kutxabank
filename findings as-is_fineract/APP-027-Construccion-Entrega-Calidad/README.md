# APP-027 — Cadena de construcción, pruebas y entrega

Gradle/buildSrc, pipelines GitHub Actions, pruebas de integración/E2E/Cucumber, documentación Asciidoc y publicación Docker.

- Capa bancaria: DevSecOps · Tipo: BUILD_TOOLING · Tecnología principal: Gradle/Groovy, GitHub Actions, Docker · Java, Gherkin
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: (root), .agents, .claude, .github, .theia, buildSrc, config, fineract-doc, fineract-e2e-tests-core, fineract-e2e-tests-runner, fineract-querydsl, fineract-querydsl-gradle-plugin, fineract-testcontainers-support, gradle, integration-tests, oauth2-tests, oauth2-twofactor-tests, scripts, tools, twofactor-tests
- Límite de aplicación: Reglas de agrupación: dir:integration-tests, dir:fineract-e2e-tests-core, dir:fineract-doc; 1704 ficheros (0 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 1704 (0) |
| Líneas de producción | 0 |
| Endpoints REST | 0 |
| Entidades / tablas | 0 / 0 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 72 (OPS 68, INT 3, UI 1) |
| Findings | 3 (LOW 2, INFORMATIONAL 1) |
| Checklist 341 puntos | INVENTORIED 186, NOT_ACCESSIBLE 71, NOT_APPLICABLE 35, UNKNOWN 30, CONTROL_EXISTING 11, FINDING_CONFIRMED 6, POTENTIAL_RISK 2 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-027.docx)
- [Informe interactivo de findings (HTML)](findings-APP-027.html)
- [requirements.jsonl](requirements.jsonl) · [requirements.csv](requirements.csv)
- [findings.csv](findings.csv) · [assessment-checklist.csv](assessment-checklist.csv)
- [evidence.json](evidence.json) · [source-coverage.json](source-coverage.json) · [component-inventory.json](component-inventory.json)
- [screen-catalogue.json](screen-catalogue.json) · [business-rules.json](business-rules.json) · [integration-catalogue.json](integration-catalogue.json)
- [data-dictionary.json](data-dictionary.json) · [data-lineage.json](data-lineage.json) · [batch-catalogue.json](batch-catalogue.json)
- [traceability-matrix.csv](traceability-matrix.csv) · [knowledge-gaps.md](knowledge-gaps.md) · [functional-requirements.json](functional-requirements.json)
- Diagramas: [context.mmd](diagrams/context.mmd) · [context.png](diagrams/context.png)

## Findings

| ID | Severidad | Título |
|---|---|---|
| APP-027-FND-TEC-001 | LOW | Imagen de contenedor en versión preliminar (release candidate) en ficheros de despliegue |
| APP-027-FND-TEC-002 | LOW | Imágenes de contenedor sin versión fijada (latest/master) |
| APP-027-FND-TEC-003 | INFORMATIONAL | Versión de broker ActiveMQ en compose distinta de la librería cliente gestionada |

[Volver al índice AS-IS](../README.md)
