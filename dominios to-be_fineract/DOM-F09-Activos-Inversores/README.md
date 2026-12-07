# DOM-F09 — Transferencia de Activos a Inversores

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-021 Propietarios externos de activos (inversores)

Venta/recompra de préstamos a propietarios externos (external asset owners).

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Asset Securitization | Bank Portfolio and Treasury | Risk and Compliance | PARTIAL | Transferencia de propiedad de préstamos |

## Requisitos

- Heredados como propietario: 240 · orquestador 0 · participante 0 · consumidor 0
- Tipos de mapping (propietario): PRESERVED 142, CROSS_CUTTING 98
- Requisitos funcionales consolidados: 6 · técnicos: 11
- APIs heredadas: 19 · eventos: 1 · tablas propias: 9

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F09.docx) · [SDD técnico](SDD-TECNICO-DOM-F09.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F09.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
