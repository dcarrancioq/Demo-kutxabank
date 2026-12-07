# DOM-T01 — Identidad y Control de Acceso

Tipo: CROSS_CUTTING · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-002 Seguridad, usuarios y control de acceso

Usuarios, roles, permisos, autenticación básica/OAuth2/2FA, alcance por oficina y políticas de contraseña.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Party Authentication | Cross Channel | Sales and Service | PARTIAL | Autenticación de usuarios internos |
| Employee Access | Human Resource Management | Business Support | FULL | Usuarios, roles y permisos |
| Security Assurance | Non-IT and Non-HR Enterprise Services | Business Support | PARTIAL | Políticas de contraseña y 2FA |

## Requisitos

- Heredados como propietario: 540 · orquestador 0 · participante 855 · consumidor 0
- Tipos de mapping (propietario): PRESERVED 403, RELOCATED 107, CROSS_CUTTING 30
- Requisitos funcionales consolidados: 8 · técnicos: 9
- APIs heredadas: 41 · eventos: 0 · tablas propias: 14

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-T01.docx) · [SDD técnico](SDD-TECNICO-DOM-T01.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-T01.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
