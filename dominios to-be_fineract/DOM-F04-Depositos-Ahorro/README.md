# DOM-F04 — Depósitos y Ahorro

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-009 Ahorro y depósitos

Cuentas de ahorro, depósitos a plazo fijo y recurrentes, intereses, retenciones, bloqueos, sobregiros.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Savings Account | Loans and Deposits | Operations and Execution | FULL | Cuentas de ahorro |
| Current Account | Loans and Deposits | Operations and Execution | PARTIAL | Sobregiro sobre ahorro |
| Term Deposit | Loans and Deposits | Operations and Execution | FULL | Depósitos fijos y recurrentes |
| Position Keeping | Account Management | Operations and Execution | PARTIAL | Saldos y movimientos por cuenta |

## Requisitos

- Heredados como propietario: 1783 · orquestador 0 · participante 0 · consumidor 338
- Tipos de mapping (propietario): PRESERVED 1579, CROSS_CUTTING 204
- Requisitos funcionales consolidados: 7 · técnicos: 11
- APIs heredadas: 91 · eventos: 12 · tablas propias: 20

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F04.docx) · [SDD técnico](SDD-TECNICO-DOM-F04.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F04.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
