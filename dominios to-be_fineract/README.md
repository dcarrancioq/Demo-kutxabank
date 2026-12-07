# Dominios TO-BE — Apache Fineract (inspirado en BIAN)

Propuesta de dominios TO-BE construida a partir de los 12718 requisitos AS-IS de [../findings as-is_fineract](../findings%20as-is_fineract/README.md) (apache/fineract@`0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca`), con referencia BIAN Service Landscape 12.0.0. Todo está en estado **PROPOSED**; nada se ha implementado.

| Indicador | Valor |
|---|---|
| Dominios | 17 |
| Requisitos AS-IS mapeados | 12718/12718 |
| Requisitos sin asignar | 0 |
| Filas de mapping (muchos-a-muchos) | 16295 |
| Pendientes de aprobación | 1138 |
| Candidatos a retirada | 5 |
| Requisitos TO-BE funcionales / técnicos | 167 / 166 |

## Navegación

- [Landscape TO-BE interactivo](to-be-landscape.html) · [Progreso](modernization-progress.html) · [Quality gate](quality-gate.md)
- [Referencia BIAN](bian-reference.md) · [Decisiones](architecture-decisions.md)
- Registros: [dominios](domain-inventory.csv) · [mapping BIAN](domain-mapping.csv) · [trazabilidad AS-IS→TO-BE](as-is-to-to-be-traceability.csv) · [requisitos](requirements-master.jsonl) · [dependencias](domain-dependencies.json) · [integraciones](integration-master.json) · [ownership de datos](data-ownership-matrix.csv) · [sin asignar](unassigned-requirements.csv) · [cobertura](modernization-coverage.json)

## Dominios

| ID | Dominio | Tipo | Aplicaciones AS-IS | Service Domains BIAN |
|---|---|---|---|---|
| [DOM-F01](DOM-F01-Parte-Cliente/README.md) | Gestión de Parte y Cliente | BUSINESS | APP-005 | Party Lifecycle Management (FULL), Customer Relationship Management (PARTIAL), Party Reference Data Directory (PARTIAL) |
| [DOM-F02](DOM-F02-Originacion-Riesgo-Credito/README.md) | Originación y Evaluación de Crédito | BUSINESS | APP-007, APP-022 | Customer Offer (PARTIAL), Underwriting (PARTIAL), Customer Credit Rating (PARTIAL), Information Provider Operation (PARTIAL) |
| [DOM-F03](DOM-F03-Prestamos/README.md) | Cumplimiento de Préstamos | BUSINESS | APP-006, APP-008 | Loan (FULL), Consumer Loan (PARTIAL), Corporate Loan (PARTIAL), Collateral Allocation Management (PARTIAL), Delinquent Account Handling (FULL), Collections (PARTIAL) |
| [DOM-F04](DOM-F04-Depositos-Ahorro/README.md) | Depósitos y Ahorro | BUSINESS | APP-009 | Savings Account (FULL), Current Account (PARTIAL), Term Deposit (FULL), Position Keeping (PARTIAL) |
| [DOM-F05](DOM-F05-Capital-Social/README.md) | Capital Social de Socios | BUSINESS | APP-010 | Investment Account (NO_DIRECT_EQUIVALENT) |
| [DOM-F06](DOM-F06-Pagos-Transferencias/README.md) | Pagos y Transferencias | BUSINESS | APP-012, APP-023 | Payment Order (PARTIAL), Payment Execution (PARTIAL), Standing Order (FULL), Payment Initiation (PARTIAL), Financial Gateway (PARTIAL) |
| [DOM-F07](DOM-F07-Contabilidad/README.md) | Contabilidad Financiera | BUSINESS | APP-011 | Financial Accounting (FULL), Business Unit Accounting (PARTIAL), Financial Statements (PARTIAL) |
| [DOM-F08](DOM-F08-Producto-Precios/README.md) | Catálogo de Productos y Precios | BUSINESS | APP-013 | Product Design (PARTIAL), Product Directory (PARTIAL), Product Deployment (PARTIAL) |
| [DOM-F09](DOM-F09-Activos-Inversores/README.md) | Transferencia de Activos a Inversores | BUSINESS | APP-021 | Asset Securitization (PARTIAL) |
| [DOM-F10](DOM-F10-Organizacion-Oficinas/README.md) | Estructura Organizativa y Oficinas | BUSINESS | APP-004 | Business Unit Management (PARTIAL), Branch Location Management (PARTIAL), Branch Currency Management (PARTIAL), Employee Assignment (PARTIAL) |
| [DOM-F11](DOM-F11-Comunicaciones/README.md) | Comunicaciones y Compromiso de Cliente | BUSINESS | APP-017, APP-024 | Correspondence (PARTIAL), Customer Campaign Management (PARTIAL), Customer Campaign Execution (PARTIAL), Customer Surveys (FULL) |
| [DOM-F12](DOM-F12-Documental/README.md) | Gestión Documental | BUSINESS | APP-019 | Document Services (FULL), Document Directory (PARTIAL), Archive Services (PARTIAL) |
| [DOM-F13](DOM-F13-Informes-Analitica/README.md) | Informes y Analítica | BUSINESS | APP-018 | Regulatory Reporting (PARTIAL), Product Portfolio (PARTIAL), Branch Portfolio (PARTIAL) |
| [DOM-T01](DOM-T01-Identidad-Acceso/README.md) | Identidad y Control de Acceso | CROSS_CUTTING | APP-002 | Party Authentication (PARTIAL), Employee Access (FULL), Security Assurance (PARTIAL) |
| [DOM-T02](DOM-T02-Integracion-Eventos/README.md) | Integración y Eventos | CROSS_CUTTING | APP-015, APP-016, APP-020, APP-025 | Operational Gateway (PARTIAL), Servicing Event History (PARTIAL) |
| [DOM-T03](DOM-T03-Operaciones-COB/README.md) | Orquestación de Operaciones y COB | CROSS_CUTTING | APP-014 | Systems Operations (PARTIAL) |
| [DOM-T04](DOM-T04-Plataforma/README.md) | Plataforma Núcleo e Ingeniería | CROSS_CUTTING | APP-001, APP-003, APP-026, APP-027 | Systems Administration (PARTIAL), System Development (PARTIAL), System Deployment (PARTIAL), Production Release (PARTIAL) |

## Tipos de mapping

| Tipo | Requisitos (rol propietario) |
|---|---|
| CONSOLIDATED | 5204 |
| PRESERVED | 4766 |
| CROSS_CUTTING | 1313 |
| SPLIT | 1082 |
| RELOCATED | 297 |
| TECHNICAL_REPLACEMENT_PROPOSED | 51 |
| RETIREMENT_CANDIDATE | 5 |

Roles: OWNER (propietario), ORCHESTRATOR, PARTICIPANT y CONSUMER. Un requisito tiene exactamente un propietario y cero o más roles de soporte.
PENDING_MAPPING: 0 requisitos. Las retiradas, divisiones y sustituciones técnicas tienen `approval_status = PENDING_APPROVAL`.
