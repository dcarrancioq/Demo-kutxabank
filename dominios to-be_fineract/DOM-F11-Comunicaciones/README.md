# DOM-F11 — Comunicaciones y Compromiso de Cliente

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-017 Comunicaciones: campañas SMS/email, notificaciones y push, APP-024 Encuestas y medición de desempeño social (SPM)

Campañas SMS/email, notificaciones, push y encuestas/SPM.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Correspondence | Document Management and Archive | Business Support | PARTIAL | SMS/email/push |
| Customer Campaign Management | Marketing | Sales and Service | PARTIAL | Campañas |
| Customer Campaign Execution | Sales | Sales and Service | PARTIAL | Envío programado |
| Customer Surveys | Marketing | Sales and Service | FULL | Encuestas y SPM |

## Requisitos

- Heredados como propietario: 484 · orquestador 0 · participante 0 · consumidor 34
- Tipos de mapping (propietario): CONSOLIDATED 436, CROSS_CUTTING 48
- Requisitos funcionales consolidados: 12 · técnicos: 10
- APIs heredadas: 60 · eventos: 0 · tablas propias: 19

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F11.docx) · [SDD técnico](SDD-TECNICO-DOM-F11.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F11.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
