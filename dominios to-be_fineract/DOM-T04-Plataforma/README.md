# DOM-T04 — Plataforma Núcleo e Ingeniería

Tipo: CROSS_CUTTING · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-001 Plataforma núcleo, configuración y multi-tenancy, APP-003 Procesamiento de comandos, maker-checker, auditoría y Batch API, APP-026 Extensiones personalizadas de ejemplo (custom/acme), APP-027 Cadena de construcción, pruebas y entrega

Multi-tenancy, configuración, códigos, comandos/maker-checker/auditoría, extensiones, build, pruebas y entrega.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Systems Administration | IT Management | Business Support | PARTIAL | Configuración y tenants |
| System Development | IT Management | Business Support | PARTIAL | Build y pruebas |
| System Deployment | IT Management | Business Support | PARTIAL | Imágenes y despliegue |
| Production Release | IT Management | Business Support | PARTIAL | Release y CI |

## Requisitos

- Heredados como propietario: 1280 · orquestador 0 · participante 0 · consumidor 425
- Tipos de mapping (propietario): CONSOLIDATED 1211, TECHNICAL_REPLACEMENT_PROPOSED 51, CROSS_CUTTING 13, RETIREMENT_CANDIDATE 5
- Requisitos funcionales consolidados: 17 · técnicos: 11
- APIs heredadas: 36 · eventos: 1 · tablas propias: 28

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-T04.docx) · [SDD técnico](SDD-TECNICO-DOM-T04.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-T04.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
