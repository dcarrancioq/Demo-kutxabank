# DOM-F05 — Capital Social de Socios

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-010 Capital social (acciones)

Productos y cuentas de acciones (share accounts) de cooperativas.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Investment Account | Investment Management | Operations and Execution | NO_DIRECT_EQUIVALENT | Candidato más próximo; BIAN no define un Service Domain de capital social cooperativo |

## Requisitos

- Heredados como propietario: 166 · orquestador 0 · participante 0 · consumidor 144
- Tipos de mapping (propietario): PRESERVED 140, CROSS_CUTTING 26
- Requisitos funcionales consolidados: 5 · técnicos: 10
- APIs heredadas: 8 · eventos: 3 · tablas propias: 6

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F05.docx) · [SDD técnico](SDD-TECNICO-DOM-F05.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F05.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
