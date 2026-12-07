# DOM-F08 — Catálogo de Productos y Precios

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-013 Parametrización financiera: cargos, impuestos, tipos, fondos y medios de pago

Definición de productos (préstamo, ahorro, acciones, working capital), cargos, impuestos, tipos, tipos flotantes, fondos y formatos de cuenta.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Product Design | Product Management | Reference Data | PARTIAL | Parámetros de producto |
| Product Directory | Product Management | Reference Data | PARTIAL | Catálogo consultable |
| Product Deployment | Product Management | Reference Data | PARTIAL | Activación de productos por fecha |

## Requisitos

- Heredados como propietario: 1399 · orquestador 0 · participante 0 · consumidor 0
- Tipos de mapping (propietario): SPLIT 1082, PRESERVED 263, RELOCATED 31, CROSS_CUTTING 23
- Requisitos funcionales consolidados: 13 · técnicos: 8
- APIs heredadas: 72 · eventos: 0 · tablas propias: 28

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F08.docx) · [SDD técnico](SDD-TECNICO-DOM-F08.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F08.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
