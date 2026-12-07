# DOM-T02 — Integración y Eventos

Tipo: CROSS_CUTTING · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-015 Eventos de negocio internos y externos, APP-016 Webhooks (hooks), APP-020 Carga masiva (bulk import), APP-025 SDK cliente Fineract (Retrofit/Feign)

Eventos de negocio y externos (outbox Avro → Kafka/JMS), webhooks, Batch API, carga masiva y SDK cliente.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Operational Gateway | IT Management | Business Support | PARTIAL | Pasarela técnica de integración |
| Servicing Event History | Cross Channel | Sales and Service | PARTIAL | Histórico de eventos publicados |

## Requisitos

- Heredados como propietario: 308 · orquestador 0 · participante 223 · consumidor 0
- Tipos de mapping (propietario): CONSOLIDATED 269, CROSS_CUTTING 33, RELOCATED 6
- Requisitos funcionales consolidados: 9 · técnicos: 10
- APIs heredadas: 13 · eventos: 5 · tablas propias: 8

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-T02.docx) · [SDD técnico](SDD-TECNICO-DOM-T02.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-T02.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
