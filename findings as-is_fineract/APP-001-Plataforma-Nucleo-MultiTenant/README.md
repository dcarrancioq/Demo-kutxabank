# APP-001 — Plataforma núcleo, configuración y multi-tenancy

Arranque Spring Boot, infraestructura común, multi-tenancy, fecha de negocio, configuración global, códigos, formatos de número de cuenta, plantillas, caché y empaquetado JAR/WAR/Docker/Kubernetes.

- Capa bancaria: Plataforma tecnológica · Tipo: PLATFORM_RUNTIME · Tecnología principal: Java 25 / Spring Boot · XML, Java
- Repositorio lógico: `apache/fineract` (commit `0c1124ac75b8`); módulos: docker, fineract-cob, fineract-core, fineract-db, fineract-document, fineract-loan, fineract-provider, fineract-querydsl, fineract-querydsl-gradle-plugin, fineract-validation, fineract-war, kubernetes
- Límite de aplicación: Reglas de agrupación: dir:fineract-provider, package:infrastructure/core, package:infrastructure/core (test); 1135 ficheros (561 de producción)

## Resumen

| Métrica | Valor |
|---|---|
| Ficheros (producción) | 1135 (561) |
| Líneas de producción | 44168 |
| Endpoints REST | 48 |
| Entidades / tablas | 16 / 30 |
| Jobs / pasos COB | 0 / 0 |
| Eventos de negocio | 0 |
| Requisitos | 1270 (CFG 525, ERR 200, NFR 196, AUTH 61, INT 58, VAL 54, FR 42, DATA 35, FLD 31, TRX 29, BR 28, OPS 6, SEC 4, UI 1) |
| Findings | 10 (MEDIUM 5, LOW 3, INFORMATIONAL 2) |
| Checklist 341 puntos | INVENTORIED 182, NOT_ACCESSIBLE 72, FINDING_CONFIRMED 24, CONTROL_EXISTING 23, UNKNOWN 20, NOT_APPLICABLE 16, POTENTIAL_RISK 4 |

## Artefactos

- [SDD AS-IS (DOCX)](SDD-AS-IS-APP-001.docx)
- [Informe interactivo de findings (HTML)](findings-APP-001.html)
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
| APP-001-FND-SEC-002 | MEDIUM | Dependencia con avisos de vulnerabilidad publicados: io.netty:netty-codec-compression:4.1.138.Final |
| APP-001-FND-ARQ-001 | MEDIUM | Unidad de despliegue única para 24 aplicaciones lógicas (monolito modular) |
| APP-001-FND-ARQ-002 | MEDIUM | Dependencia circular de código entre aplicaciones lógicas (22 aplicaciones en el ciclo) |
| APP-001-FND-DAT-001 | MEDIUM | Integridad referencial entre tablas de distintas aplicaciones (6 FKs) |
| APP-001-FND-SEC-004 | MEDIUM | Credenciales con valor por defecto en application.properties (8 propiedades) |
| APP-001-FND-SEC-001 | LOW | Dependencia con avisos de vulnerabilidad publicados: org.mariadb.jdbc:mariadb-java-client:3.5.10 |
| APP-001-FND-COD-001 | LOW | Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5) |
| APP-001-FND-SEC-003 | LOW | Construcción de SQL por concatenación de cadenas (7 ocurrencias) |
| APP-001-FND-DAT-002 | INFORMATIONAL | SQL y DDL específicos de motor (PostgreSQL / MariaDB / MySQL) |
| APP-001-FND-DAT-003 | INFORMATIONAL | Procedimiento almacenado en migración Liquibase |

[Volver al índice AS-IS](../README.md)
