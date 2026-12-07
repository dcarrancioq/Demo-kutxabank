# DOM-T03 — Orquestación de Operaciones y COB

Tipo: CROSS_CUTTING · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-014 Close-of-Business (COB) y planificación de jobs

Close-of-Business, planificador de jobs, particionado Spring Batch y fecha de negocio.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Systems Operations | IT Management | Business Support | PARTIAL | Operación batch y planificación |

## Requisitos

- Heredados como propietario: 243 · orquestador 71 · participante 0 · consumidor 12
- Tipos de mapping (propietario): PRESERVED 180, CROSS_CUTTING 63
- Requisitos funcionales consolidados: 8 · técnicos: 11
- APIs heredadas: 30 · eventos: 0 · tablas propias: 13

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-T03.docx) · [SDD técnico](SDD-TECNICO-DOM-T03.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-T03.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
