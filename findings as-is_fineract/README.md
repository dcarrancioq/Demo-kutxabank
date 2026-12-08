# Findings AS-IS — Apache Fineract

Descubrimiento de aplicaciones lógicas, requisitos, evidencias y assessment tecnológico de [https://github.com/apache/fineract](https://github.com/apache/fineract) en el commit `0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca` (rama `develop`, 2026-12-07T11:01:22Z). Generado el 2026-12-07 mediante análisis estático determinista, sin compilar, ejecutar ni desplegar Fineract.

## Resultado

| Indicador | Valor |
|---|---|
| Aplicaciones lógicas | 27 |
| Ficheros analizados | 9485 |
| Dependencias (materiales / total) | 398 / 429 |
| Sistemas externos y de plataforma | 22 |
| Requisitos AS-IS | 12718 |
| Evidencias | 18125 |
| Findings | 93 (MEDIUM 47, LOW 39, INFORMATIONAL 7) |
| Checklist (27 × 341) | 9207 |
| Iteraciones / convergencia | 6 / sí |

## Navegación

- [Landscape AS-IS interactivo](as-is-landscape.html)
- [Progreso del descubrimiento](discovery-progress.html)
- [Plan](discovery-plan.md) · [Registro de iteraciones](discovery-log.md) · [Estado](discovery-state.json)
- [Quality gate AS-IS](assessment-completeness.md)
- Registros: [aplicaciones](application-inventory.csv) · [dependencias](dependency-inventory.csv) · [fuentes](source-inventory.json) · [evidencias](evidence-registry.json) · [requisitos](requirements-master.jsonl) · [findings](findings-master.csv) · [checklist](technology-checklist-master.csv) · [cobertura](discovery-coverage.json) · [capacidades bancarias](banking-capability-coverage.csv) · [referencias no resueltas](unresolved-references.csv)
- Generadores reproducibles: [_generator/](_generator/)
- Propuesta TO-BE: [../dominios to-be_fineract/](../dominios%20to-be_fineract/README.md)

## Aplicaciones

| ID | Aplicación | Capa | Tipo | Requisitos | Findings | Carpeta |
|---|---|---|---|---|---|---|
| APP-001 | Plataforma núcleo, configuración y multi-tenancy | Plataforma tecnológica | PLATFORM_RUNTIME | 1270 | 10 | [APP-001-Plataforma-Nucleo-MultiTenant](APP-001-Plataforma-Nucleo-MultiTenant/README.md) |
| APP-002 | Seguridad, usuarios y control de acceso | Seguridad e identidad | BUSINESS_APPLICATION | 433 | 7 | [APP-002-Seguridad-Usuarios-Acceso](APP-002-Seguridad-Usuarios-Acceso/README.md) |
| APP-003 | Procesamiento de comandos, maker-checker, auditoría y Batch API | Plataforma tecnológica | PLATFORM_SERVICE | 110 | 4 | [APP-003-Comandos-Auditoria-BatchAPI](APP-003-Comandos-Auditoria-BatchAPI/README.md) |
| APP-004 | Organización: oficinas, personal, cajas, festivos y divisas | Canales y red comercial | BUSINESS_APPLICATION | 377 | 4 | [APP-004-Organizacion-Oficinas-Cajas](APP-004-Organizacion-Oficinas-Cajas/README.md) |
| APP-005 | Clientes, grupos, centros y reuniones | Clientes | BUSINESS_APPLICATION | 1033 | 4 | [APP-005-Clientes-Grupos-Centros](APP-005-Clientes-Grupos-Centros/README.md) |
| APP-006 | Préstamos (cartera crediticia) | Préstamos y riesgo | BUSINESS_APPLICATION | 2737 | 6 | [APP-006-Prestamos](APP-006-Prestamos/README.md) |
| APP-007 | Originación de préstamos | Préstamos y riesgo | BUSINESS_APPLICATION | 136 | 2 | [APP-007-Originacion-Prestamos](APP-007-Originacion-Prestamos/README.md) |
| APP-008 | Préstamos de capital circulante (Working Capital Loan) | Préstamos y riesgo | BUSINESS_APPLICATION | 1204 | 3 | [APP-008-Prestamos-Capital-Circulante](APP-008-Prestamos-Capital-Circulante/README.md) |
| APP-009 | Ahorro y depósitos | Cuentas y depósitos | BUSINESS_APPLICATION | 1965 | 5 | [APP-009-Ahorro-Depositos](APP-009-Ahorro-Depositos/README.md) |
| APP-010 | Capital social (acciones) | Cuentas y depósitos | BUSINESS_APPLICATION | 260 | 3 | [APP-010-Capital-Social-Acciones](APP-010-Capital-Social-Acciones/README.md) |
| APP-011 | Contabilidad general, cierres y provisiones | Finanzas y contabilidad | BUSINESS_APPLICATION | 517 | 5 | [APP-011-Contabilidad-Provisiones](APP-011-Contabilidad-Provisiones/README.md) |
| APP-012 | Transferencias entre cuentas e instrucciones permanentes | Pagos y transferencias | BUSINESS_APPLICATION | 167 | 4 | [APP-012-Transferencias-Instrucciones](APP-012-Transferencias-Instrucciones/README.md) |
| APP-013 | Parametrización financiera: cargos, impuestos, tipos, fondos y medios de pago | Productos | BUSINESS_APPLICATION | 311 | 4 | [APP-013-Parametrizacion-Producto](APP-013-Parametrizacion-Producto/README.md) |
| APP-014 | Close-of-Business (COB) y planificación de jobs | Operaciones batch | PLATFORM_SERVICE | 243 | 4 | [APP-014-COB-Planificacion-Jobs](APP-014-COB-Planificacion-Jobs/README.md) |
| APP-015 | Eventos de negocio internos y externos | Integración | PLATFORM_SERVICE | 173 | 2 | [APP-015-Eventos-Negocio-Externos](APP-015-Eventos-Negocio-Externos/README.md) |
| APP-016 | Webhooks (hooks) | Integración | BUSINESS_APPLICATION | 50 | 3 | [APP-016-Webhooks](APP-016-Webhooks/README.md) |
| APP-017 | Comunicaciones: campañas SMS/email, notificaciones y push | Canales y red comercial | BUSINESS_APPLICATION | 387 | 3 | [APP-017-Comunicaciones-Notificaciones](APP-017-Comunicaciones-Notificaciones/README.md) |
| APP-018 | Informes, consultas ad-hoc y tablas de datos | Información y reporting | BUSINESS_APPLICATION | 507 | 3 | [APP-018-Informes-Consultas](APP-018-Informes-Consultas/README.md) |
| APP-019 | Gestión documental e imágenes | Información y reporting | BUSINESS_APPLICATION | 92 | 1 | [APP-019-Gestion-Documental](APP-019-Gestion-Documental/README.md) |
| APP-020 | Carga masiva (bulk import) | Operaciones batch | BUSINESS_APPLICATION | 51 | 2 | [APP-020-Carga-Masiva](APP-020-Carga-Masiva/README.md) |
| APP-021 | Propietarios externos de activos (inversores) | Préstamos y riesgo | BUSINESS_APPLICATION | 240 | 2 | [APP-021-Inversores-Activos-Externos](APP-021-Inversores-Activos-Externos/README.md) |
| APP-022 | Integración con buró de crédito | Préstamos y riesgo | BUSINESS_APPLICATION | 135 | 2 | [APP-022-Buro-Credito](APP-022-Buro-Credito/README.md) |
| APP-023 | Interoperabilidad de pagos | Pagos y transferencias | BUSINESS_APPLICATION | 118 | 3 | [APP-023-Interoperabilidad](APP-023-Interoperabilidad/README.md) |
| APP-024 | Encuestas y medición de desempeño social (SPM) | Clientes | BUSINESS_APPLICATION | 97 | 2 | [APP-024-Encuestas-SPM](APP-024-Encuestas-SPM/README.md) |
| APP-025 | SDK cliente Fineract (Retrofit/Feign) | Integración | LIBRARY | 28 | 0 | [APP-025-SDK-Cliente](APP-025-SDK-Cliente/README.md) |
| APP-026 | Extensiones personalizadas de ejemplo (custom/acme) | Plataforma tecnológica | SAMPLE_EXTENSION | 5 | 2 | [APP-026-Extension-Personalizada-Ejemplo](APP-026-Extension-Personalizada-Ejemplo/README.md) |
| APP-027 | Cadena de construcción, pruebas y entrega | DevSecOps | BUILD_TOOLING | 72 | 3 | [APP-027-Construccion-Entrega-Calidad](APP-027-Construccion-Entrega-Calidad/README.md) |

## Convenciones

- Requisitos `{APP}-{TIPO}-{NNNN}` (FR, FLD, VAL, BR, DATA, INT, BAT, ERR, AUTH, SEC, TRX, NFR, CFG, OPS, UI); evidencias `EVD-NNNNNN`; findings `{APP}-FND-{CAT}-NNN`.
- Estados: CONFIRMED, HYPOTHESIS, UNKNOWN, NOT_ACCESSIBLE, NOT_APPLICABLE. Los desconocidos no se convierten en cero.
- Los criterios de aceptación y escenarios se derivan del código; no son pruebas ejecutadas.
- Seguridad evaluada según el modelo de amenazas de `SECURITY.md` (disposiciones BY-DESIGN, KNOWN-NON-FINDING, OUT-OF-MODEL).
- Avisos de vulnerabilidad: OSV.dev consultado en la fecha indicada en cada finding; no se inventan CVE/CVSS/EOL.

## Reproducir

```bash
cd '_generator'
python3 extract.py && python3 requirements.py && python3 discover.py && python3 scan.py
python3 assess.py && python3 publish_asis.py && python3 html_app.py && python3 html_landscape.py && python3 root_docs.py && python3 validate_asis.py
python3 sdd_asis_premium.py   # SDD AS-IS con formato profesional: portada, índice paginado, gráficos y diagramas
```

Requiere Python 3, `python-docx`, `lxml` y `Pillow`; el formato profesional requiere además Graphviz, matplotlib, PyMuPDF y LibreOffice Writer (para paginar el índice), y un checkout de Fineract en `~/repos/fineract` en el commit indicado. `osv.json` y `bian_matrix.json` (consultas a OSV.dev y al portal BIAN) se guardan en el directorio de trabajo.
