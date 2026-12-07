# DOM-F02 — Originación y Evaluación de Crédito

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-007 Originación de préstamos, APP-022 Integración con buró de crédito

Solicitudes y originadores de préstamo, consulta y registro de buró de crédito.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Customer Offer | Sales | Sales and Service | PARTIAL | Originación de préstamos/originadores |
| Underwriting | Sales | Sales and Service | PARTIAL | Sin motor de scoring observado; aprobación manual |
| Customer Credit Rating | Customer Management | Sales and Service | PARTIAL | Informes de buró integrados (ThitsaWorks) |
| Information Provider Operation | Market Data | Reference Data | PARTIAL | Conectores a burós externos |

## Requisitos

- Heredados como propietario: 271 · orquestador 0 · participante 0 · consumidor 0
- Tipos de mapping (propietario): CONSOLIDATED 253, CROSS_CUTTING 18
- Requisitos funcionales consolidados: 5 · técnicos: 8
- APIs heredadas: 46 · eventos: 0 · tablas propias: 9

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F02.docx) · [SDD técnico](SDD-TECNICO-DOM-F02.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F02.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
