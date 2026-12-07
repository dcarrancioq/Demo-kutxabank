# Plan de descubrimiento — Demo-kutxabank (AS-IS → TO-BE BIAN)

- Repositorio principal: https://github.com/dcarrancioq/Demo-kutxabank — commit analizado `043a6487905c39eeaedd5131999a723f409b34e1` (rama `main`). Re-escaneo tras la incorporación de descriptores de integración bancaria (`*banking*integration*`, 23 ficheros dentro de los componentes upstream) y del registro `infra-observabilidad-iac/cmdb/banking-integrations-registry.json`; el análisis anterior se hizo sobre `6c431b05d7c438a0add851e3ea241a9b5b464fd1`.
- Semillas: `api-gateway-config/`, `esb-orquestacion-soa/`, `infra-observabilidad-iac/`. Documentación de referencia: `docs-arquitectura-funcional/`.
- Restricción: SOURCE_CODE_MODIFICATION = Not allowed. Solo se escribe en `findings as-is/` y `dominios to-be/`.

## Estructura detectada (evidencia: listado de ficheros del commit)
- 47 carpetas de primer nivel. 46 corresponden a servicios del catálogo CMDB (`infra-observabilidad-iac/cmdb/service-catalog.yaml`) + 1 repositorio de documentación.
- Cada carpeta contiene **código bancario propio** (src/, cobol/, jcl/, sql/, rules/, yaml…; 126 ficheros, ~1.500 líneas) y, en 26 carpetas, un **proyecto open source upstream embebido** (directorio con LICENSE propio: keycloak, OpenMetadata, fineract, flowable-engine, prowide-iso20022, hyperswitch, espocrm, bigcapital, ballerine, xs2a, jPOS, quickfixj, Strata, paperless-ngx, ghostfolio, mifos-mobile, web-app, bank-of-anthos, Bank-of-Z, aws-mainframe-modernization-carddemo, camel-examples, debezium-examples, watchman…).

## Estrategia
1. **Descubrimiento recursivo ejecutado por script** (`_generator/discover.py`): iteración 1 = semillas + docs; iteración 2 = expansión de dependencias (URLs, hostnames `*.internal`, colas `MQ.*`, tópicos `bank.*`, rutas `repo:/path`, nombres de repo en texto) con búsqueda bidireccional; iteración 3 = gap analysis contra la arquitectura bancaria de referencia (búsqueda de sinónimos en todo el código propio y docs); iteraciones 4..N hasta 2 iteraciones consecutivas sin novedades.
2. **Descriptores de integración bancaria**: los ficheros listados en `banking-integrations-registry.json` (campo `integrationFile`) son código bancario propio inyectado en los componentes upstream; se clasifican como código propio y se analizan línea a línea. Sus dependencias se contrastan con el registro CMDB (`registry_vs_code`) y entre extremos (`counterpart_declared`, ver `dependency-declaration-consistency.csv`).
3. **Ingeniería inversa**: código propio analizado al 100 % línea a línea (extracción automática de construcciones con número de línea + curación manual de reglas de negocio). Upstream OSS: inventario por manifiesto/versión/licencia/LOC por lenguaje; análisis funcional profundo = lote pendiente (estado `PARTIALLY_ANALYZED`, no se contabiliza como cubierto).
4. **Registros estructurados** (JSON/JSONL/CSV) como fuente única; DOCX (python-docx) y HTML autocontenidos se generan desde los registros (`_generator/render_*.py`).
5. **Checklist Anexo A**: 341 puntos × aplicación (`_generator/checklist-anexo-a.txt`).
6. **TO-BE**: mapping a nivel de requisito a dominios inspirados en BIAN (provisional: sin acceso a la documentación oficial de BIAN en esta ejecución), SDD funcional/técnico/integración por dominio, contratos propuestos, landscape TO-BE con Sankey.

## Identificadores
APP-NNN, EVD-NNNNNN, {APP}-{TYPE}-NNNNNN, {APP}-FND-{CAT}-NNN, IF-NNNN, ENT-NNNN, JOB-NNN, SCR-NNN, DOM-NNN, {DOM}-FR-NNNNNN, {DOM}-TR-NNNNNN, TIF-NNNN.

## Estado de ejecución y diseño TO-BE (para reanudar)
- AS-IS generado con `_generator/{discover,integrations,requirements,build_asis,render_asis,landscape_asis,docs_asis}.py` (quality gate PASS_WITH_DOCUMENTED_LIMITATIONS).
- TO-BE: modelo en `_generator/tobe_model.py` (14 dominios PROPOSED, APP_DOMAIN, KEYWORD_DOMAIN). Pendiente `_generator/tobe.py`:
  - mapping por requisito: dominio primario de la app + dominios por palabras clave (many-to-many); disposición: PRESERVE (código activo), TRANSFORM (SEC/findings), RETIRE_CANDIDATE (lifecycle OBSOLETE), PRESERVE_PENDING_VALIDATION (doc SDD), PLATFORM_CAPABILITY (DOM-013 CFG/INT), CONTEXT (README); conservar columna `TO-BE` documental (Dxx) de los SDD como `documented_target`.
  - requisitos TO-BE {DOM}-FR-nnnnnn / {DOM}-TR-nnnnnn (TR desde recomendaciones de findings); integraciones TIF-nnnn desde dependencias AS-IS proyectadas a dominios.
  - por dominio: SDD-Funcional / SDD-Tecnico / Especificacion-Integracion (.docx), requirements.jsonl, technical-requirements.jsonl, inherited-requirements.csv, traceability.csv, integrations.json, data-model.csv, ownership.csv, decisions.md, open-questions.md, contracts/ (OpenAPI/AsyncAPI PROPOSED solo con evidencia: GetBalance WSDL, posicion-global, p2p, PISP/AISP, onboarding, pos-financing, tópicos Kafka).
  - globales: README, bian-reference.md, domain-inventory.csv, domain-mapping.csv, as-is-to-to-be-traceability.csv, requirements-master.jsonl, domain-dependencies.json, integration-master.json, data-ownership-matrix.csv, architecture-decisions.md, unassigned-requirements.csv, modernization-coverage.json, to-be-quality-gate.md, to-be-landscape.html (hover/click/filtros/Sankey), modernization-progress.html.
