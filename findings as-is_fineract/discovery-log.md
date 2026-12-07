# Registro de descubrimiento (discovery log)

Repositorio: https://github.com/apache/fineract · commit `0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca` · rama `develop` · fecha de extracción 2026-12-07.

## Iteración 1: Initial discovery

**Objetivo:** Inventario, puntos de entrada, documentación y límites de aplicación

**Acciones:**

- Lectura de README.md, SECURITY.md, AGENTS.md, settings.gradle y punto de entrada ServerApplication.
- Inventario completo con git ls-files y clasificación por lenguaje/categoría.
- Asignación de ficheros a aplicaciones lógicas por reglas de paquete Java, directorio y changelog Liquibase de módulo.
- Entrada principal: ServerApplication (EVD-013603); límites de alcance en SECURITY.md (EVD-013604).

- Nuevas aplicaciones: APP-001, APP-002, APP-003, APP-004, APP-005, APP-006, APP-007, APP-008, APP-009, APP-010, APP-011, APP-012, APP-013, APP-014, APP-015, APP-016, APP-017, APP-018, APP-019, APP-020, APP-021, APP-022, APP-023, APP-024, APP-025, APP-026, APP-027
- Nuevas dependencias: 0
- Nuevos sistemas externos: EXT-RDBMS, EXT-REVERSE-PROXY, EXT-SELFSERVICE, EXT-WEB-APP
- Capacidades nuevas o cambiadas: ninguna
- Nuevas fuentes: 9485
- Estable: no
- Totales: {"applications": 27, "dependencies": 0, "external_systems": 4, "capabilities_covered": 0, "capabilities_partial": 0, "capabilities_not_found": 0, "sources": 9485}

| Evento | Detalle | Evidencias |
|---|---|---|
| Aplicación descubierta: APP-001 — Plataforma núcleo, configuración y multi-tenancy | Reglas de agrupación: dir:fineract-provider, package:infrastructure/core, package:infrastructure/core (test); 1135 ficheros (561 de producción) | EVD-013605, EVD-013602 |
| Aplicación descubierta: APP-002 — Seguridad, usuarios y control de acceso | Reglas de agrupación: package:infrastructure/security, package:useradministration, package:infrastructure/security (test); 220 ficheros (181 de producción) | EVD-013606, EVD-013602 |
| Aplicación descubierta: APP-003 — Procesamiento de comandos, maker-checker, auditoría y Batch API | Reglas de agrupación: package:batch, package:command, package:batch (test); 395 ficheros (223 de producción) | EVD-013607, EVD-013602 |
| Aplicación descubierta: APP-004 — Organización: oficinas, personal, cajas, festivos y divisas | Reglas de agrupación: package:organisation, package:organisation (test), dir:fineract-branch; 204 ficheros (185 de producción) | EVD-013608, EVD-013602 |
| Aplicación descubierta: APP-005 — Clientes, grupos, centros y reuniones | Reglas de agrupación: package:portfolio/client, package:portfolio/group, package:portfolio/calendar; 567 ficheros (521 de producción) | EVD-013609, EVD-013602 |
| Aplicación descubierta: APP-006 — Préstamos (cartera crediticia) | Reglas de agrupación: package:portfolio/loanaccount, package:portfolio/loanproduct, package:portfolio/loanaccount (test); 1212 ficheros (1020 de producción) | EVD-013610, EVD-013602 |
| Aplicación descubierta: APP-007 — Originación de préstamos | Reglas de agrupación: package:portfolio/loanorigination, package:portfolio/loanorigination (test), liquibase-module:loanorigination; 77 ficheros (59 de producción) | EVD-013611, EVD-013602 |
| Aplicación descubierta: APP-008 — Préstamos de capital circulante (Working Capital Loan) | Reglas de agrupación: package:portfolio/workingcapitalloan, liquibase-module:workingcapitalloan, package:portfolio/workingcapitalloan (test); 563 ficheros (379 de producción) | EVD-013612, EVD-013602 |
| Aplicación descubierta: APP-009 — Ahorro y depósitos | Reglas de agrupación: package:portfolio/savings, package:portfolio/interestratechart, package:portfolio/savings (test); 584 ficheros (496 de producción) | EVD-013613, EVD-013602 |
| Aplicación descubierta: APP-010 — Capital social (acciones) | Reglas de agrupación: package:portfolio/shareaccounts, package:portfolio/shareproducts, package:portfolio/accounts; 97 ficheros (91 de producción) | EVD-013614, EVD-013602 |
| Aplicación descubierta: APP-011 — Contabilidad general, cierres y provisiones | Reglas de agrupación: package:accounting, package:accounting (test), package:organisation/provisioning; 329 ficheros (285 de producción) | EVD-013615, EVD-013602 |
| Aplicación descubierta: APP-012 — Transferencias entre cuentas e instrucciones permanentes | Reglas de agrupación: package:portfolio/account, package:portfolio/account (test), package:portfolio/transfer; 137 ficheros (114 de producción) | EVD-013616, EVD-013602 |
| Aplicación descubierta: APP-013 — Parametrización financiera: cargos, impuestos, tipos, fondos y medios de pago | Reglas de agrupación: package:portfolio/charge, package:portfolio/tax, package:portfolio/floatingrates; 234 ficheros (212 de producción) | EVD-013617, EVD-013602 |
| Aplicación descubierta: APP-014 — Close-of-Business (COB) y planificación de jobs | Reglas de agrupación: package:cob, package:infrastructure/jobs, package:infrastructure/jobs (test); 347 ficheros (280 de producción) | EVD-013618, EVD-013602 |
| Aplicación descubierta: APP-015 — Eventos de negocio internos y externos | Reglas de agrupación: package:infrastructure/event, dir:fineract-avro-schemas, package:infrastructure/event (test); 491 ficheros (348 de producción) | EVD-013619, EVD-013602 |
| Aplicación descubierta: APP-016 — Webhooks (hooks) | Reglas de agrupación: package:infrastructure/hooks, package:infrastructure/hooks (test); 62 ficheros (56 de producción) | EVD-013620, EVD-013602 |
| Aplicación descubierta: APP-017 — Comunicaciones: campañas SMS/email, notificaciones y push | Reglas de agrupación: package:infrastructure/campaigns, package:notification, package:infrastructure/sms; 211 ficheros (190 de producción) | EVD-013621, EVD-013602 |
| Aplicación descubierta: APP-018 — Informes, consultas ad-hoc y tablas de datos | Reglas de agrupación: package:infrastructure/dataqueries, package:infrastructure/reportmailingjob, package:infrastructure/dataqueries (test); 187 ficheros (161 de producción) | EVD-013622, EVD-013602 |
| Aplicación descubierta: APP-019 — Gestión documental e imágenes | Reglas de agrupación: package:infrastructure/documentmanagement, package:infrastructure/contentstore, dir:fineract-document; 100 ficheros (82 de producción) | EVD-013623, EVD-013602 |
| Aplicación descubierta: APP-020 — Carga masiva (bulk import) | Reglas de agrupación: package:infrastructure/bulkimport, package:infrastructure/bulkimport (test); 158 ficheros (106 de producción) | EVD-013624, EVD-013602 |
| Aplicación descubierta: APP-021 — Propietarios externos de activos (inversores) | Reglas de agrupación: package:investor, liquibase-module:investor, package:investor (test); 169 ficheros (118 de producción) | EVD-013625, EVD-013602 |
| Aplicación descubierta: APP-022 — Integración con buró de crédito | Reglas de agrupación: package:infrastructure/creditbureau, package:infrastructure/creditbureau (test); 67 ficheros (62 de producción) | EVD-013626, EVD-013602 |
| Aplicación descubierta: APP-023 — Interoperabilidad de pagos | Reglas de agrupación: package:interoperation, package:interoperation (test); 55 ficheros (54 de producción) | EVD-013627, EVD-013602 |
| Aplicación descubierta: APP-024 — Encuestas y medición de desempeño social (SPM) | Reglas de agrupación: package:spm, package:infrastructure/survey, package:infrastructure/survey (test); 68 ficheros (65 de producción) | EVD-013628, EVD-013602 |
| Aplicación descubierta: APP-025 — SDK cliente Fineract (Retrofit/Feign) | Reglas de agrupación: package:client, package:client (test), dir:fineract-client; 59 ficheros (29 de producción) | EVD-013629, EVD-013602 |
| Aplicación descubierta: APP-026 — Extensiones personalizadas de ejemplo (custom/acme) | Reglas de agrupación: dir:custom; 53 ficheros (13 de producción) | EVD-013630, EVD-013602 |
| Aplicación descubierta: APP-027 — Cadena de construcción, pruebas y entrega | Reglas de agrupación: dir:integration-tests, dir:fineract-e2e-tests-core, dir:fineract-doc; 1704 ficheros (0 de producción) | EVD-013631, EVD-013602 |
| Sistema externo descubierto: EXT-WEB-APP — Mifos/Fineract Community web-app (openMF/web-app) | SECURITY.md §3: UI en repositorio externo | EVD-013632 |
| Sistema externo descubierto: EXT-SELFSERVICE — Self-service plugin (openMF/selfservice-plugin) | SECURITY.md §3: self-service externo | EVD-013633 |
| Sistema externo descubierto: EXT-RDBMS — Base de datos relacional del tenant (PostgreSQL / MariaDB / MySQL) | SECURITY.md §4/§5: PostgreSQL recomendado | EVD-013634 |
| Sistema externo descubierto: EXT-REVERSE-PROXY — Reverse proxy / WAF / API gateway (responsabilidad del operador) | SECURITY.md §10: reverse proxy/WAF obligatorio | EVD-013635 |

## Iteración 2: Dependency expansion

**Objetivo:** Dependencias de build, código, eventos, datos e integraciones externas

**Acciones:**

- Expansión de dependencias Gradle entre módulos (project(...)).
- Dependencias por imports Java entre aplicaciones lógicas.
- Dependencias por eventos de negocio (productor → APP-015).
- Dependencias de datos por claves foráneas entre tablas de distintas aplicaciones.
- Integraciones externas por patrones de código/configuración.
- Variables de entorno y propiedades referenciadas.

- Nuevas aplicaciones: ninguna
- Nuevas dependencias: 392
- Nuevos sistemas externos: EXT-ACTIVEMQ, EXT-FCM, EXT-INTEROP-SWITCH, EXT-KAFKA, EXT-LOCALSTACK, EXT-OAUTH2-IDP, EXT-OTEL, EXT-PENTAHO, EXT-QUARTZ-STORE, EXT-S3, EXT-SMS-GATEWAY, EXT-SMTP, EXT-THITSAWORKS, EXT-TWILIO, EXT-WEBHOOK-TARGETS
- Capacidades nuevas o cambiadas: ninguna
- Nuevas fuentes: 0
- Estable: no
- Totales: {"applications": 27, "dependencies": 392, "external_systems": 19, "capabilities_covered": 0, "capabilities_partial": 0, "capabilities_not_found": 0, "sources": 9485}

| Evento | Detalle | Evidencias |
|---|---|---|
| Sistema externo descubierto: EXT-KAFKA — Apache Kafka (eventos externos y mensajería de jobs remotos) | Patrones de integración (10 ficheros) | EVD-010277, EVD-010278, EVD-010279 |
| Sistema externo descubierto: EXT-ACTIVEMQ — ActiveMQ / JMS (eventos externos y particionado remoto) | Patrones de integración (17 ficheros) | EVD-010286, EVD-010288, EVD-010289 |
| Sistema externo descubierto: EXT-S3 — Amazon S3 (almacenamiento de documentos) | Patrones de integración (10 ficheros) | EVD-010302, EVD-010306, EVD-010303 |
| Sistema externo descubierto: EXT-SMTP — Servidor SMTP (correo) | Patrones de integración (19 ficheros) | EVD-010312, EVD-010313, EVD-010314 |
| Sistema externo descubierto: EXT-SMS-GATEWAY — Pasarela SMS (message-gateway) | Patrones de integración (13 ficheros) | EVD-010326, EVD-010327, EVD-010328 |
| Sistema externo descubierto: EXT-FCM — Firebase Cloud Messaging / GCM (push) | Patrones de integración (4 ficheros) | EVD-010338, EVD-010339, EVD-010340 |
| Sistema externo descubierto: EXT-THITSAWORKS — Buró de crédito ThitsaWorks | Patrones de integración (3 ficheros) | EVD-010342, EVD-010343, EVD-010344 |
| Sistema externo descubierto: EXT-PENTAHO — Motor de informes Pentaho (plugin externo) | Patrones de integración (7 ficheros) | EVD-010345, EVD-010346, EVD-010347 |
| Sistema externo descubierto: EXT-TWILIO — Twilio (hook SMS) | Patrones de integración (2 ficheros) | EVD-010351, EVD-010352 |
| Sistema externo descubierto: EXT-WEBHOOK-TARGETS — Destinos HTTP de webhooks configurados por el usuario | Patrones de integración (7 ficheros) | EVD-010353, EVD-010354, EVD-010355 |
| Sistema externo descubierto: EXT-OAUTH2-IDP — Proveedor de identidad OAuth2/OIDC (p. ej. Keycloak) | Patrones de integración (5 ficheros) | EVD-010359, EVD-010360, EVD-010361 |
| Sistema externo descubierto: EXT-INTEROP-SWITCH — Switch de interoperabilidad (Mojaloop u otro) consumidor de /interoperation | Patrones de integración (1 ficheros) | EVD-010367 |
| Sistema externo descubierto: EXT-OTEL — Observabilidad (OpenTelemetry / Prometheus / Grafana / Tempo / Loki) | Patrones de integración (14 ficheros) | EVD-010369, EVD-010370, EVD-010371 |
| Sistema externo descubierto: EXT-QUARTZ-STORE — Almacén de Quartz/planificador en BD | Patrones de integración (13 ficheros) | EVD-010375, EVD-010381, EVD-010376 |
| Sistema externo descubierto: EXT-LOCALSTACK — LocalStack (emulación AWS en pruebas) | Patrones de integración (4 ficheros) | EVD-010385 |

## Iteración 3: Banking capability gap analysis

**Objetivo:** Contraste con catálogo de capacidades bancarias

**Acciones:**

- Análisis de brechas sobre un catálogo de referencia de 55 capacidades bancarias.
- Búsqueda en paquetes Java, tablas, endpoints REST, títulos de documentación y features Cucumber.

- Nuevas aplicaciones: ninguna
- Nuevas dependencias: 0
- Nuevos sistemas externos: ninguno
- Capacidades nuevas o cambiadas: CAP-01, CAP-02, CAP-03, CAP-04, CAP-05, CAP-06, CAP-07, CAP-08, CAP-09, CAP-10, CAP-11, CAP-12, CAP-13, CAP-14, CAP-15, CAP-16, CAP-17, CAP-18, CAP-19, CAP-20, CAP-21, CAP-22, CAP-23, CAP-24, CAP-25, CAP-26, CAP-27, CAP-28, CAP-29, CAP-30, CAP-31, CAP-32, CAP-33, CAP-34, CAP-35, CAP-36, CAP-37, CAP-38, CAP-39, CAP-40, CAP-41, CAP-42, CAP-43, CAP-44, CAP-45, CAP-46, CAP-47, CAP-48, CAP-49, CAP-50, CAP-51, CAP-52, CAP-53, CAP-54, CAP-55
- Nuevas fuentes: 0
- Estable: no
- Totales: {"applications": 27, "dependencies": 392, "external_systems": 19, "capabilities_covered": 47, "capabilities_partial": 5, "capabilities_not_found": 3, "sources": 9485}

## Iteración 4: Reverse reference verification

**Objetivo:** Proveedores/consumidores inversos, contenedores, pruebas y referencias pendientes

**Acciones:**

- Verificación inversa de proveedores/consumidores: imágenes de contenedor en docker-compose/Kubernetes.
- Búsqueda de capacidades no encontradas con sinónimos en nombres de ficheros de prueba.
- Revisión de ficheros asignados por regla por defecto (posibles aplicaciones no detectadas).
- Resolución de referencias pendientes.

- Nuevas aplicaciones: ninguna
- Nuevas dependencias: 6
- Nuevos sistemas externos: EXT-CONTAINER-REGISTRY, EXT-GITHUB-ACTIONS, EXT-MAVEN-REPOS
- Capacidades nuevas o cambiadas: CAP-16
- Nuevas fuentes: 0
- Estable: no
- Totales: {"applications": 27, "dependencies": 398, "external_systems": 22, "capabilities_covered": 47, "capabilities_partial": 6, "capabilities_not_found": 2, "sources": 9485}

| Evento | Detalle | Evidencias |
|---|---|---|
| Sistema externo descubierto: EXT-GITHUB-ACTIONS — GitHub Actions (CI) | Workflows .github/workflows | EVD-014962 |
| Sistema externo descubierto: EXT-MAVEN-REPOS — Repositorios de artefactos Maven/Gradle | Resolución de dependencias Gradle | EVD-015006, EVD-015007 |
| Sistema externo descubierto: EXT-CONTAINER-REGISTRY — Registro de imágenes de contenedor (Docker Hub) | Publicación/consumo de imágenes (jib/docker) | EVD-014990, EVD-015008 |

## Iteración 5: Convergence sweep

**Objetivo:** Re-barrido completo para confirmar estabilidad

**Acciones:**

- Re-ejecución completa de todas las búsquedas (estructura, dependencias, integraciones, contenedores y capacidades) para verificar estabilidad.

- Nuevas aplicaciones: ninguna
- Nuevas dependencias: 0
- Nuevos sistemas externos: ninguno
- Capacidades nuevas o cambiadas: ninguna
- Nuevas fuentes: 0
- Estable: sí
- Totales: {"applications": 27, "dependencies": 398, "external_systems": 22, "capabilities_covered": 47, "capabilities_partial": 6, "capabilities_not_found": 2, "sources": 9485}

## Iteración 6: Convergence sweep

**Objetivo:** Re-barrido completo para confirmar estabilidad

**Acciones:**

- Re-ejecución completa de todas las búsquedas (estructura, dependencias, integraciones, contenedores y capacidades) para verificar estabilidad.

- Nuevas aplicaciones: ninguna
- Nuevas dependencias: 0
- Nuevos sistemas externos: ninguno
- Capacidades nuevas o cambiadas: ninguna
- Nuevas fuentes: 0
- Estable: sí
- Totales: {"applications": 27, "dependencies": 398, "external_systems": 22, "capabilities_covered": 47, "capabilities_partial": 6, "capabilities_not_found": 2, "sources": 9485}

## Criterio de convergencia

Convergencia: **alcanzada** tras 6 iteraciones; 2 barridos consecutivos sin nuevas aplicaciones, dependencias materiales, sistemas externos, capacidades ni fuentes accesibles.
