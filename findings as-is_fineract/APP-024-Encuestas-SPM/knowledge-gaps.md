# Knowledge gaps — APP-024 Encuestas y medición de desempeño social (SPM)

Los desconocidos se mantienen como desconocidos; no se infieren valores.

## Gaps declarados en requisitos

| Gap | Nº de requisitos |
|---|---|
| Comportamiento en producción, volumetría y SLA: NOT_ACCESSIBLE (sin acceso a entornos). | 96 |
| Pantallas, campos de UI y navegación pertenecen a repositorios externos NOT_ACCESSIBLE en este alcance. | 1 |

## Capacidades bancarias parciales o sin evidencia relacionadas

- Ninguna.

## Puntos de la checklist no evaluables (UNKNOWN / NOT_ACCESSIBLE)

| ID | Punto | Estado | Gap |
|---|---|---|---|
| TEC-06 | Servidores web. | UNKNOWN | Producto y versión de reverse proxy en producción: NOT_ACCESSIBLE. |
| TEC-13 | Componentes End of Life (EOL). | UNKNOWN | Verificar políticas de soporte oficiales (Spring, JDK, motores BD, imágenes) con fecha de consulta. |
| TEC-14 | Componentes End of Support (EOS). | UNKNOWN | Verificar políticas de soporte oficiales (Spring, JDK, motores BD, imágenes) con fecha de consulta. |
| TEC-15 | Componentes en soporte extendido. | UNKNOWN | Verificar políticas de soporte oficiales (Spring, JDK, motores BD, imágenes) con fecha de consulta. |
| TEC-16 | Componentes sin posibilidad de actualización. | UNKNOWN | Verificar políticas de soporte oficiales (Spring, JDK, motores BD, imágenes) con fecha de consulta. |
| TEC-17 | Tecnologías discontinuadas por fabricantes. | UNKNOWN | Verificar políticas de soporte oficiales (Spring, JDK, motores BD, imágenes) con fecha de consulta. |
| TEC-25 | Disponibilidad de profesionales con conocimiento de estas tecnologías. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| ARQ-19 | Gestión de la concurrencia. | UNKNOWN | Confirmar Bloqueos / concurrencia optimista-pesimista con el equipo/entorno. |
| ARQ-31 | Cumplimiento de los estándares de arquitectura corporativa. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| COD-05 | Código duplicado. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-06 | Código muerto o no utilizado. | UNKNOWN | Requiere análisis de alcanzabilidad. |
| COD-07 | Código comentado sin justificación. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-08 | Complejidad ciclomática. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-09 | Complejidad cognitiva. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-10 | Profundidad de anidamiento. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-14 | Índice de mantenibilidad. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-15 | Deuda técnica estimada. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-16 | Densidad de defectos. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-18 | Gestión incorrecta de recursos. | UNKNOWN | Confirmar Dependencia de sistema de ficheros local con el equipo/entorno. |
| COD-19 | Fugas de memoria. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-20 | Condiciones de carrera y problemas de concurrencia. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-29 | Nivel de cumplimiento de estándares de codificación. | NOT_ACCESSIBLE | Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere. |
| COD-36 | Correspondencia entre código fuente y versión desplegada en producción. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| COD-37 | Capacidad de recompilar la aplicación desde cero. | UNKNOWN | Compilación no ejecutada (restricción no intrusiva). |
| COD-40 | Porcentaje de código potencialmente reutilizable, convertible o que requiere rediseño. | UNKNOWN | Stack destino no definido. |
| DEP-07 | Criticidad de cada aplicación dependiente. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| DEP-10 | Acoplamiento temporal entre aplicaciones. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DEP-13 | Dependencias sobre aplicaciones pendientes de modernización. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| DEP-14 | Dependencias sobre aplicaciones próximas a su retirada. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| DEP-31 | Dependencias observadas en ejecución, pero no identificadas en el código. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DEP-32 | Dependencias activadas únicamente en determinados periodos del año. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DEP-33 | Necesidad de sincronizar los roadmaps de modernización. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| DEP-34 | Disponibilidad de entornos de prueba de las aplicaciones dependientes. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| DEP-35 | Número de equipos y propietarios que deben coordinarse. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-03 | Integraciones con organismos públicos y reguladores. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-09 | Contratos técnicos y funcionales con terceros. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-10 | SLA comprometidos por terceros. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-11 | Ventanas de disponibilidad de servicios externos. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-13 | Dependencias sobre VPN, MPLS o conexiones dedicadas. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-15 | Restricciones de consumo, cuotas y rate limits. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-16 | Costes asociados a transacciones externas. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-17 | Versionado y políticas de deprecación de APIs externas. | UNKNOWN | Políticas de terceros no accesibles. |
| EXT-18 | Disponibilidad de sandboxes externos. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-19 | Necesidad de recertificación u homologación de interfaces. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-20 | Capacidad de los terceros para adaptar sus sistemas. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-21 | Plazos de modificación de integraciones externas. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| EXT-24 | Riesgo de interrupción de servicios externos. | UNKNOWN | N/A |
| EXT-26 | Restricciones contractuales de migración, portabilidad y salida. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| INT-25 | Frecuencia de invocación por interfaz. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INT-26 | Volumen de datos intercambiados. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INT-27 | Tamaño medio y máximo de los mensajes. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INT-28 | Latencia actual y máxima permitida. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INT-29 | Throughput requerido. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INT-30 | Timeouts configurados. | UNKNOWN | Confirmar Timeouts configurados con el equipo/entorno. |
| INT-31 | Políticas de reintentos. | UNKNOWN | Confirmar Circuit breakers / reintentos con el equipo/entorno. |
| INT-32 | Existencia de circuit breakers. | UNKNOWN | Confirmar Circuit breakers / reintentos con el equipo/entorno. |
| INT-34 | Gestión de mensajes duplicados. | UNKNOWN | Confirmar Idempotencia con el equipo/entorno. |
| INT-35 | Idempotencia de operaciones. | UNKNOWN | Confirmar Idempotencia con el equipo/entorno. |
| INT-37 | Garantías de ordenamiento de mensajes. | UNKNOWN | N/A |
| INT-38 | Gestión de mensajes no procesables y Dead Letter Queues. | UNKNOWN | Confirmar Dead Letter Queues con el equipo/entorno. |
| INT-42 | Monitorización y trazabilidad de integraciones. | UNKNOWN | Confirmar Observabilidad / trazabilidad con el equipo/entorno. |
| INT-43 | Existencia de API Gateway. | UNKNOWN | Gateway real NOT_ACCESSIBLE. |
| INT-44 | Existencia de un catálogo corporativo de APIs. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| INT-51 | Disponibilidad de mocks y stubs de servicios. | UNKNOWN | Confirmar Mocks / stubs de servicios con el equipo/entorno. |
| INT-52 | Existencia de pruebas automatizadas de contratos. | UNKNOWN | Confirmar Pruebas de contrato con el equipo/entorno. |
| INT-53 | Interfaces sin propietario identificado. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| INT-54 | Interfaces aparentemente obsoletas, pero todavía activas. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-05 | Número de registros por entidad. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-06 | Volumen total de datos almacenados. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-07 | Crecimiento diario, mensual y anual. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-25 | Niveles de aislamiento transaccional. | UNKNOWN | Confirmar Niveles de aislamiento con el equipo/entorno. |
| DAT-26 | Bloqueos y contención de recursos. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-27 | Dependencias sobre secuencias e identificadores. | UNKNOWN | Confirmar Secuencias / identificadores autoincrementales con el equipo/entorno. |
| DAT-29 | Datos huérfanos. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-30 | Registros duplicados. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-31 | Inconsistencias y problemas de calidad de datos. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| DAT-32 | Datos históricos y archivados. | UNKNOWN | Confirmar Purgado / archivado / retención con el equipo/entorno. |
| DAT-33 | Políticas de retención. | UNKNOWN | Política de retención regulatoria no accesible. |
| DAT-34 | Políticas de purgado. | UNKNOWN | Confirmar Purgado / archivado / retención con el equipo/entorno. |
| DAT-45 | Codificación de caracteres. | UNKNOWN | Confirmar Codificación de caracteres con el equipo/entorno. |
| DAT-46 | Precisión y representación de datos numéricos. | UNKNOWN | Confirmar Precisión numérica BigDecimal/MathContext con el equipo/entorno. |
| DAT-48 | Datos binarios y objetos serializados. | UNKNOWN | Confirmar Datos binarios / objetos serializados con el equipo/entorno. |
| DAT-49 | Capacidad de exportación e importación masiva. | UNKNOWN | Confirmar Ficheros CSV/Excel (import/export) con el equipo/entorno. |
| DAT-52 | Capacidad de migración de datos sin interrupción. | UNKNOWN | Requiere estrategia de migración. |
| DAT-53 | Disponibilidad de mecanismos de validación de datos migrados. | UNKNOWN | N/A |
| DAT-54 | Capacidad de reversión de una migración de datos. | UNKNOWN | N/A |
| BAT-11 | Duración media y máxima de cada proceso. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| BAT-18 | Volumen de registros procesados. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| BAT-19 | Consumo de CPU, memoria e I/O. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| BAT-21 | Mecanismos de checkpoint y restart. | UNKNOWN | Confirmar Checkpoint / restart Spring Batch con el equipo/entorno. |
| BAT-22 | Capacidad de reiniciar un job parcialmente ejecutado. | UNKNOWN | Confirmar Checkpoint / restart Spring Batch con el equipo/entorno. |
| BAT-26 | Posibilidad de paralelizar procesos. | UNKNOWN | Confirmar Paralelización / particionado con el equipo/entorno. |
| BAT-29 | Dependencias sobre operadores especializados. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| BAT-30 | SLA de finalización de cadenas batch. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| BAT-31 | Procesos con incumplimientos recurrentes de sus ventanas. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INF-01 | Modelo de hosting: on-premise, cloud, híbrido, mainframe, etc. | UNKNOWN | Modelo de hosting de la entidad no accesible. |
| INF-02 | Inventario de servidores físicos. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-03 | Inventario de máquinas virtuales. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-06 | Arquitectura de procesadores: x86, ARM, IBM Z, Power, etc. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-07 | Capacidad de CPU instalada y utilizada. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INF-08 | Capacidad de memoria instalada y utilizada. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INF-09 | Capacidad y utilización de almacenamiento. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |
| INF-10 | Dependencias sobre SAN y NAS. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-21 | Dependencias sobre direcciones IP estáticas. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-22 | Dependencias sobre servicios de red corporativos. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-23 | Topología de red y segmentación. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-25 | Dependencias sobre datacenters concretos. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-26 | Configuración de alta disponibilidad. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-28 | Aprovisionamiento manual de infraestructura. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-36 | Restricciones de conectividad híbrida. | NOT_ACCESSIBLE | Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo. |
| INF-37 | Costes de infraestructura y licenciamiento. | NOT_ACCESSIBLE | Requiere información organizativa/contractual no disponible en el repositorio. |
| INF-38 | Existencia de recursos sobredimensionados o infrautilizados. | NOT_ACCESSIBLE | Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente). |

## Fuentes no accesibles

- Interfaz de usuario y self-service (openMF/web-app, openMF/selfservice-plugin): NOT_ACCESSIBLE.
- Entornos productivos, monitorización, volumetría, SLA, incidencias y contratos: NOT_ACCESSIBLE.
