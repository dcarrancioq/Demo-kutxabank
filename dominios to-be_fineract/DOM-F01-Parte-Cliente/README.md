# DOM-F01 — Gestión de Parte y Cliente

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-005 Clientes, grupos, centros y reuniones

Ciclo de vida de clientes, grupos y centros, direcciones, notas, identificadores, reuniones/asistencia y relaciones de familia.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Party Lifecycle Management | Sales | Sales and Service | FULL | Alta, activación, cierre, rechazo, retirada y transferencia de clientes |
| Customer Relationship Management | Customer Management | Sales and Service | PARTIAL | Grupos, centros, staff asignado y notas; sin CRM comercial |
| Party Reference Data Directory | Customer Management | Sales and Service | PARTIAL | Datos de referencia de parte (direcciones, identificadores, familia) |

## Requisitos

- Heredados como propietario: 1027 · orquestador 0 · participante 0 · consumidor 100
- Tipos de mapping (propietario): PRESERVED 792, CROSS_CUTTING 191, RELOCATED 44
- Requisitos funcionales consolidados: 12 · técnicos: 9
- APIs heredadas: 101 · eventos: 10 · tablas propias: 22

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F01.docx) · [SDD técnico](SDD-TECNICO-DOM-F01.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F01.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
