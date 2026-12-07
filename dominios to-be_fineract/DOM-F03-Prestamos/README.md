# DOM-F03 — Cumplimiento de Préstamos

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-006 Préstamos (cartera crediticia), APP-008 Préstamos de capital circulante (Working Capital Loan)

Cuentas de préstamo y working capital: desembolso, amortización, reembolsos, reestructuración, garantías, morosidad, cobro y cierre.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Loan | Loans and Deposits | Operations and Execution | FULL | Ciclo de vida completo de la cuenta de préstamo |
| Consumer Loan | Loans and Deposits | Operations and Execution | PARTIAL | Préstamos individuales/JLG |
| Corporate Loan | Loans and Deposits | Operations and Execution | PARTIAL | Working Capital Loan |
| Collateral Allocation Management | Collateral Administration | Operations and Execution | PARTIAL | Garantías de préstamo |
| Delinquent Account Handling | Operational Services | Operations and Execution | FULL | Buckets, rangos y acciones de morosidad |
| Collections | Collateral Administration | Operations and Execution | PARTIAL | Hojas de cobro y cobros |

## Requisitos

- Heredados como propietario: 3185 · orquestador 0 · participante 0 · consumidor 1031
- Tipos de mapping (propietario): CONSOLIDATED 2802, CROSS_CUTTING 333, RELOCATED 50
- Requisitos funcionales consolidados: 17 · técnicos: 11
- APIs heredadas: 214 · eventos: 161 · tablas propias: 73

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F03.docx) · [SDD técnico](SDD-TECNICO-DOM-F03.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F03.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
