# Referencia BIAN — propuesta TO-BE Fineract

- Versión: **BIAN Service Landscape 12.0.0**
- Portal: https://bian.org/servicelandscape-12-0-0/
- Fecha de consulta: 2026-12-07
- Ficheros del portal leídos: `models_data.js`, `all_objects_data_mapping.js`, `all_objects_on_views.js`, `view_51891_data.js`, `views/view_51891.html`, `js/object.js`, `js/insite.js`
- Vista matriz extraída: 5 Business Areas, 39 Business Domains, 324 Service Domains.

## Reglas aplicadas

- Business Area, Business Domain y Service Domain se tratan como niveles distintos.
- Sólo se usan nombres de Service Domain presentes en la exportación oficial; cada uso se verifica por script (tobe_model.py).
- Los nombres de los dominios TO-BE (DOM-Fxx/DOM-Txx) son **agrupaciones propias**, no nombres BIAN.
- No se crea un dominio por Service Domain ni se crean funciones sin evidencia AS-IS (ADR-010).
- Un dominio no equivale a microservicio, repositorio o despliegue (ADR-001).
- Service Operations: no se asignan operaciones oficiales BIAN; las operaciones se derivan de las APIs heredadas.
- `Party Reference Data Directory` aparece en la exportación de modelos pero sin estereotipo en la vista matriz; se usa con alineamiento PARTIAL y esta salvedad.

## Service Domains utilizados

| Service Domain | Business Domain | Business Area | Dominios TO-BE |
|---|---|---|---|
| Archive Services | Document Management and Archive | Business Support | DOM-F12 |
| Asset Securitization | Bank Portfolio and Treasury | Risk and Compliance | DOM-F09 |
| Branch Currency Management | Channel Specific | Sales and Service | DOM-F10 |
| Branch Location Management | Channel Specific | Sales and Service | DOM-F10 |
| Branch Portfolio | Business Analysis | Risk and Compliance | DOM-F13 |
| Business Unit Accounting | Business Command and Control | Business Support | DOM-F07 |
| Business Unit Management | Business Command and Control | Business Support | DOM-F10 |
| Collateral Allocation Management | Collateral Administration | Operations and Execution | DOM-F03 |
| Collections | Collateral Administration | Operations and Execution | DOM-F03 |
| Consumer Loan | Loans and Deposits | Operations and Execution | DOM-F03 |
| Corporate Loan | Loans and Deposits | Operations and Execution | DOM-F03 |
| Correspondence | Document Management and Archive | Business Support | DOM-F11 |
| Current Account | Loans and Deposits | Operations and Execution | DOM-F04 |
| Customer Campaign Execution | Sales | Sales and Service | DOM-F11 |
| Customer Campaign Management | Marketing | Sales and Service | DOM-F11 |
| Customer Credit Rating | Customer Management | Sales and Service | DOM-F02 |
| Customer Offer | Sales | Sales and Service | DOM-F02 |
| Customer Relationship Management | Customer Management | Sales and Service | DOM-F01 |
| Customer Surveys | Marketing | Sales and Service | DOM-F11 |
| Delinquent Account Handling | Operational Services | Operations and Execution | DOM-F03 |
| Document Directory | Document Management and Archive | Business Support | DOM-F12 |
| Document Services | Document Management and Archive | Business Support | DOM-F12 |
| Employee Access | Human Resource Management | Business Support | DOM-T01 |
| Employee Assignment | Human Resource Management | Business Support | DOM-F10 |
| Financial Accounting | Regulations and Compliance | Risk and Compliance | DOM-F07 |
| Financial Gateway | Payments | Operations and Execution | DOM-F06 |
| Financial Statements | Finance | Business Support | DOM-F07 |
| Information Provider Operation | Market Data | Reference Data | DOM-F02 |
| Investment Account | Investment Management | Operations and Execution | DOM-F05 |
| Loan | Loans and Deposits | Operations and Execution | DOM-F03 |
| Operational Gateway | IT Management | Business Support | DOM-T02 |
| Party Authentication | Cross Channel | Sales and Service | DOM-T01 |
| Party Lifecycle Management | Sales | Sales and Service | DOM-F01 |
| Party Reference Data Directory | Customer Management | Sales and Service | DOM-F01 |
| Payment Execution | Payments | Operations and Execution | DOM-F06 |
| Payment Initiation | Servicing | Sales and Service | DOM-F06 |
| Payment Order | Payments | Operations and Execution | DOM-F06 |
| Position Keeping | Account Management | Operations and Execution | DOM-F04 |
| Product Deployment | Product Management | Reference Data | DOM-F08 |
| Product Design | Product Management | Reference Data | DOM-F08 |
| Product Directory | Product Management | Reference Data | DOM-F08 |
| Product Portfolio | Business Analysis | Risk and Compliance | DOM-F13 |
| Production Release | IT Management | Business Support | DOM-T04 |
| Regulatory Reporting | Regulations and Compliance | Risk and Compliance | DOM-F13 |
| Savings Account | Loans and Deposits | Operations and Execution | DOM-F04 |
| Security Assurance | Non-IT and Non-HR Enterprise Services | Business Support | DOM-T01 |
| Servicing Event History | Cross Channel | Sales and Service | DOM-T02 |
| Standing Order | Loans and Deposits | Operations and Execution | DOM-F06 |
| System Deployment | IT Management | Business Support | DOM-T04 |
| System Development | IT Management | Business Support | DOM-T04 |
| Systems Administration | IT Management | Business Support | DOM-T04 |
| Systems Operations | IT Management | Business Support | DOM-T03 |
| Term Deposit | Loans and Deposits | Operations and Execution | DOM-F04 |
| Underwriting | Sales | Sales and Service | DOM-F02 |

## Áreas BIAN sin dominio TO-BE (sin evidencia AS-IS)

- Tarjetas (Cards), Trade Banking/comercio exterior, Wholesale Trading, Market Operations, rails de pago SEPA/SWIFT/RTGS.
- Motivo: la iteración 3 del descubrimiento no encontró evidencia en Fineract (ver ../findings as-is_fineract/banking-capability-coverage.csv).
