# DOM-F07 — Contabilidad Financiera

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-011 Contabilidad general, cierres y provisiones

Plan de cuentas, asientos, reglas, mapeos producto-cuenta, cierres, provisiones, devengos y resultados retenidos.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Financial Accounting | Regulations and Compliance | Risk and Compliance | FULL | Contabilidad general y asientos |
| Business Unit Accounting | Business Command and Control | Business Support | PARTIAL | Contabilidad por oficina |
| Financial Statements | Finance | Business Support | PARTIAL | Balance de comprobación |

## Requisitos

- Heredados como propietario: 517 · orquestador 0 · participante 0 · consumidor 151
- Tipos de mapping (propietario): PRESERVED 478, CROSS_CUTTING 39
- Requisitos funcionales consolidados: 15 · técnicos: 11
- APIs heredadas: 19 · eventos: 1 · tablas propias: 15

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F07.docx) · [SDD técnico](SDD-TECNICO-DOM-F07.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F07.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
