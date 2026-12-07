# DOM-F10 — Estructura Organizativa y Oficinas

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-004 Organización: oficinas, personal, cajas, festivos y divisas

Oficinas, personal, cajas/tellers y cajeros, festivos, días laborables y monedas de la organización.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Business Unit Management | Business Command and Control | Business Support | PARTIAL | Jerarquía de oficinas |
| Branch Location Management | Channel Specific | Sales and Service | PARTIAL | Oficinas |
| Branch Currency Management | Channel Specific | Sales and Service | PARTIAL | Cajas y movimientos de efectivo |
| Employee Assignment | Human Resource Management | Business Support | PARTIAL | Personal y asignaciones |

## Requisitos

- Heredados como propietario: 377 · orquestador 0 · participante 0 · consumidor 133
- Tipos de mapping (propietario): PRESERVED 315, CROSS_CUTTING 62
- Requisitos funcionales consolidados: 9 · técnicos: 8
- APIs heredadas: 47 · eventos: 0 · tablas propias: 11

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F10.docx) · [SDD técnico](SDD-TECNICO-DOM-F10.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F10.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
