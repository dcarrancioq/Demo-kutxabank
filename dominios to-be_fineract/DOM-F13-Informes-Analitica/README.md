# DOM-F13 — Informes y Analítica

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-018 Informes, consultas ad-hoc y tablas de datos

Informes SQL/Pentaho, datatables, consultas ad-hoc, envío programado de informes.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Regulatory Reporting | Regulations and Compliance | Risk and Compliance | PARTIAL | Informes configurables (sin reporting regulatorio específico) |
| Product Portfolio | Business Analysis | Risk and Compliance | PARTIAL | Informes de cartera |
| Branch Portfolio | Business Analysis | Risk and Compliance | PARTIAL | Informes por oficina |

## Requisitos

- Heredados como propietario: 506 · orquestador 0 · participante 0 · consumidor 15
- Tipos de mapping (propietario): PRESERVED 400, CROSS_CUTTING 106
- Requisitos funcionales consolidados: 9 · técnicos: 10
- APIs heredadas: 25 · eventos: 0 · tablas propias: 10

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F13.docx) · [SDD técnico](SDD-TECNICO-DOM-F13.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F13.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
