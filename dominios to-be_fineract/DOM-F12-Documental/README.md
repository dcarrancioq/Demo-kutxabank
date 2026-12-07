# DOM-F12 — Gestión Documental

Tipo: BUSINESS · Estado: PROPOSED · Aplicaciones AS-IS principales: APP-019 Gestión documental e imágenes

Documentos e imágenes de entidades, almacenamiento (fichero/S3) y plantillas.

## Alineamiento BIAN (12.0.0)

| Service Domain | Business Domain | Business Area | Alineamiento | Nota |
|---|---|---|---|---|
| Document Services | Document Management and Archive | Business Support | FULL | Alta/consulta/borrado de documentos |
| Document Directory | Document Management and Archive | Business Support | PARTIAL | Catálogo por entidad |
| Archive Services | Document Management and Archive | Business Support | PARTIAL | Repositorio de contenido |

## Requisitos

- Heredados como propietario: 126 · orquestador 0 · participante 0 · consumidor 0
- Tipos de mapping (propietario): PRESERVED 74, RELOCATED 34, CROSS_CUTTING 18
- Requisitos funcionales consolidados: 8 · técnicos: 9
- APIs heredadas: 14 · eventos: 2 · tablas propias: 4

## Artefactos

- [SDD funcional](SDD-FUNCIONAL-DOM-F12.docx) · [SDD técnico](SDD-TECNICO-DOM-F12.docx) · [Especificación de integración](ESPEC-INTEGRACION-DOM-F12.docx)
- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)
- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)
- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png) · [modelo de datos](diagrams/data-model.mmd)

Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).
