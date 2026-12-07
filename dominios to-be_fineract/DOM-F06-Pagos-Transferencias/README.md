# DOM-F06 — Pagos y Transferencias

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-012 Transferencias entre cuentas e instrucciones permanentes, APP-023 Interoperabilidad de pagos

Transferencias entre cuentas, instrucciones permanentes, tipos y detalles de pago e interoperabilidad con switch de pagos.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Payment Order | Payments | Operations and Execution | PARTIAL | Transferencias internas |
| Payment Execution | Payments | Operations and Execution | PARTIAL | Ejecución contable interna, sin rails SEPA/SWIFT |
| Standing Order | Loans and Deposits | Operations and Execution | FULL | Instrucciones permanentes |
| Payment Initiation | Servicing | Sales and Service | PARTIAL | Interoperabilidad (Mojaloop-like) |
| Financial Gateway | Payments | Operations and Execution | PARTIAL | Switch de interoperabilidad externo |

## Requisitos

- Heredados como propietario: 266 · orquestador 0 · participante 0 · consumidor 45
- Tipos de mapping (propietario): CONSOLIDATED 233, RELOCATED 25, CROSS_CUTTING 8
- Requisitos funcionales consolidados: 7 · técnicos: 9
- APIs heredadas: 32 · eventos: 0 · tablas propias: 8

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F06.docx) · [SDD técnico](SDD-TECNICO-DOM-F06.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F06.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
