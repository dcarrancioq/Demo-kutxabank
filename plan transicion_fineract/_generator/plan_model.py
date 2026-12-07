"""Modelo determinista del plan de transición por oleadas AS-IS -> TO-BE (Apache Fineract).

Lee sólo artefactos publicados en el repositorio (findings as-is_fineract / dominios to-be_fineract)
y produce registros JSON/CSV. Todo el contenido es PROPOSED: no se ha ejecutado ninguna migración.
"""
import collections as C
import csv
import glob
import json
import re
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
A = ROOT / "findings as-is_fineract"
T = ROOT / "dominios to-be_fineract"
OUT = ROOT / "plan transicion_fineract"
GEN_DATE = "2026-12-07"
COMMIT = "0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca"
GH = f"https://github.com/apache/fineract/blob/{COMMIT}/"



def rcsv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def wcsv(p, rows, headers):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("; ".join(map(str, v)) if isinstance(v, (list, tuple)) else v) for k, v in r.items()})


APPS = {r["application_id"]: r for r in rcsv(A / "application-inventory.csv")}
DOMS = {r["domain_id"]: r for r in rcsv(T / "domain-inventory.csv")}
TRACE = rcsv(T / "as-is-to-to-be-traceability.csv")
OWN = [r for r in TRACE if r["role"] == "OWNER"]
DEPS = rcsv(A / "dependency-inventory.csv")
FINDINGS = rcsv(A / "findings-master.csv")
TABLES = rcsv(T / "data-ownership-matrix.csv")
TDEPS = json.load(open(T / "domain-dependencies.json"))["dependencies"]
TINTS = json.load(open(T / "integration-master.json"))["integrations"]

# ---------------------------------------------------------------- oleadas
# Principio rector: cada dominio TO-BE cambia de sistema de registro COMPLETO en una única oleada
# (requisitos, tablas, rutas API, jobs, pasos COB, integraciones y eventos). No hay excepciones por capacidad.
WAVE_IDS = ["W0", "W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8", "W9", "W10", "W11"]
WI = {w: i for i, w in enumerate(WAVE_IDS)}
LAST = WAVE_IDS[-1]
DOMAIN_WAVE = {
    "DOM-T04": "W1", "DOM-T03": "W1",
    "DOM-T01": "W2", "DOM-T02": "W2",
    "DOM-F12": "W3", "DOM-F11": "W3", "DOM-F13": "W3",
    "DOM-F10": "W4", "DOM-F08": "W4",
    "DOM-F01": "W5",
    "DOM-F07": "W6", "DOM-F05": "W6",
    "DOM-F04": "W7", "DOM-F06": "W7",
    "DOM-F02": "W8",
    "DOM-F03": "W9",
    "DOM-F09": "W10",
}
# Los requisitos que no se migran sino que se retiran (con aprobación) se verifican en la decomisión final; no es una excepción por capacidad.
MAP_WAVE = {"RETIREMENT_CANDIDATE": LAST, "TECHNICAL_REPLACEMENT_PROPOSED": LAST}
JOB_API = "fineract-provider/src/main/java/org/apache/fineract/infrastructure/jobs/api/SchedulerJobApiResource.java#L167"


def in_waves(wid, spec):
    """True si la oleada wid está en una especificación tipo 'W3', 'W1-W10', 'W0, W6, W11' o 'W0/W2'."""
    for part in re.split(r"[,/;]\s*", spec or ""):
        part = part.strip()
        if re.fullmatch(r"W\d+[–-]W\d+", part):
            lo, hi = re.split("[–-]", part)
            if WI[lo] <= WI[wid] <= WI[hi]:
                return True
        elif part == wid:
            return True
    return False


def req_wave(r):
    return MAP_WAVE.get(r["mapping_type"]) or DOMAIN_WAVE[r["target_domain"]]


RINGS = ["Anillo 0: tenant de prueba con copia anonimizada", "Anillo 1: tenant piloto real de bajo volumen", "Anillo 2: resto de tenants por lotes"]


def _w(id, name, domains, objective, rationale, entry, activities, coexistence, tests, parallel, cutover, rollback, ponr, exit):
    return dict(id=id, name=name, domains_in_scope=domains, objective=objective, rationale=rationale, subwaves=[(f"{id}.{i}", r) for i, r in enumerate(RINGS)] if domains else [],
                entry=entry, activities=activities, coexistence=coexistence, tests=tests, parallel=parallel, cutover=cutover, rollback=rollback, ponr=ponr, exit=exit)


COMMON_EXIT = ["Todas las rutas, tablas, jobs, pasos COB e integraciones del dominio con sistema de registro TO-BE en todos los tenants (verificado en el registro de propiedad).",
               "Requisitos del dominio verificados (técnica de wave-requirements.csv) y firmados por negocio, operaciones, seguridad y riesgos."]

WAVES = [
    _w("W0", "Preparación, gobierno y habilitadores de convivencia", [],
       "Construir la plataforma de ejecución TO-BE y todos los mecanismos que mantienen AS-IS y TO-BE conectados, sin mover todavía el sistema de registro de ningún dominio.",
       "Ningún dominio es seguro de mover sin gateway, registro de propiedad, CDC, sincronización inversa, puente de eventos, ACL, comparador y reconciliación. Los findings bloqueantes de arquitectura (unidad de despliegue única, ciclo de 22 aplicaciones, 78 pares de FKs entre aplicaciones) se tratan aquí con decisiones, no con código de negocio.",
       ["Patrocinio y comité de transición constituidos (go/no-go por oleada y por anillo de tenants).",
        "ADR-001..ADR-007 revisados; ADR-002 (SPLIT de producto, 1.082 requisitos) y ADR-003 (pipeline tipado FSIP-5) aprobados o rechazados formalmente.",
        "1.138 requisitos PENDING_APPROVAL triados: aprobados, rechazados o diferidos con dueño.",
        "Inventario de tenants y bases de datos reales del banco (motor PostgreSQL/MariaDB/MySQL por tenant) disponible."],
       ["Infraestructura de ejecución TO-BE (runtime, CI/CD con SBOM y firma, observabilidad OpenTelemetry) sin sistema de registro de negocio.",
        "Gateway de convivencia delante de AS-IS en modo transparente (100 % a AS-IS) registrando tráfico para la línea base.",
        "Registro de propiedad (tenant, dominio, tipo de entidad, id) -> AS-IS | TO-BE; la conmutación se hace por dominio completo y por tenant.",
        "Bus de eventos TO-BE con outbox y Avro (ADR-005); puente que reemite el outbox AS-IS (m_external_event) con los mismos esquemas.",
        "CDC basado en log sobre la BD AS-IS de cada tenant; sincronización inversa TO-BE -> tablas legacy preparada (desactivada).",
        "ACL que traduce JsonCommand/CommandWrapper legacy a DTOs tipados y viceversa; adaptador de disparo de jobs AS-IS por su API (POST /v1/jobs/{jobId}?command=executeJob).",
        "Comparador de ejecución en paralelo (respuestas API, eventos Avro, saldos, calendarios, asientos) y motor de reconciliación.",
        "Línea base de rendimiento, volumetría y SLA medida en producción AS-IS (hoy UNKNOWN).",
        "Remediación previa de findings SEC con avisos publicados en dependencias, credenciales por defecto, keystore autofirmado y autenticación Basic.",
        "Arnés de regresión: las 226 features y 2.081 ficheros de test AS-IS automatizados como oráculo contra el gateway."],
       ["Todo el tráfico de negocio sigue en AS-IS; TO-BE sólo recibe tráfico espejado de lectura (shadow) para calibrar el comparador.",
        "Fecha de negocio, COB y jobs siguen gobernados por AS-IS."],
       ["Pruebas de plataforma: unitarias, componentes, contratos de gateway/ACL, CDC (latencia, orden, duplicados, reanudación).",
        "Seguridad (SAST, SCA, DAST) y revisión del modelo de amenazas de SECURITY.md para la arquitectura de convivencia.",
        "Resiliencia: caída del CDC, del bus y del gateway con recuperación sin pérdida (idempotencia).",
        "Ensayo de conmutación de un dominio ficticio por tenant en un único cambio de configuración, ida y vuelta."],
       "Shadow de lectura sobre tráfico real sin efecto en negocio; objetivo: comparador con 0 falsos positivos conocidos.",
       ["No hay cutover de negocio. Se activa el gateway en modo transparente por anillos de tenants."],
       "Retirar el gateway del camino (DNS/ingress) y volver al acceso directo AS-IS.", "No aplica.",
       ["Gateway, registro de propiedad, CDC, bus, ACL, comparador y reconciliación en producción con monitorización.",
        "Línea base de NFR medida y aprobada como umbral de no regresión.", "Entornos DEV, SIT, PRE (copia anonimizada) y PARALELO disponibles."]),
    _w("W1", "Plataforma núcleo y orquestación de operaciones", ["DOM-T04", "DOM-T03"],
       "Mover completos DOM-T04 (multi-tenancy, configuración global, códigos y valores, servicios externos, fecha de negocio, caché, resiliencia, pipeline de comandos tipado) y DOM-T03 (planificación de jobs, COB, particionado) a TO-BE.",
       "Son los dominios con más fan-in (DOM-T04: 16 dominios dependientes) y no mueven saldos. Van juntos porque la fecha de negocio (dato de DOM-T04) y su avance (jobs de DOM-T03) deben tener un único maestro. El orquestador TO-BE dispara por API los jobs y el COB que siguen ejecutando lógica AS-IS hasta que su dominio migra, así nunca hay dos planificadores sobre el mismo job.",
       ["W0 cerrada.", "Inventario por tenant de configuraciones (c_configuration), códigos (m_code, m_code_value), servicios externos y formatos de numeración congelado como contrato.",
        "Adaptador de disparo de jobs AS-IS probado para los 42 jobs y la cadena COB (incluido catch-up)."],
       ["DOM-T04 maestro en TO-BE de configuración, códigos, servicios externos, fecha de negocio y tenants; sincronización inversa inmediata a las tablas legacy (el AS-IS las lee en cada petición).",
        "DOM-T03: planificador TO-BE maestro; jobs de orquestación (INCREASE_BUSINESS_DATE_BY_1_DAY, INCREASE_COB_DATE_BY_1_DAY, LOAN_COB, WORKING_CAPITAL_LOAN_COB_JOB, UPDATE_NPA, EXECUTE_DIRTY_JOBS, JOURNAL_ENTRY_AGGREGATION, RETAINED_EARNING) disparados desde TO-BE.",
        "Quartz AS-IS: todos los triggers deshabilitados por tenant; el AS-IS sólo ejecuta lo que el orquestador TO-BE le ordena por la API de jobs.",
        "Requisitos de procesamiento de comandos legacy (TECHNICAL_REPLACEMENT_PROPOSED) no se migran: se retiran con aprobación en la decomisión final."],
       ["El código AS-IS lee configuración, códigos y fecha de negocio de sus tablas legacy, alimentadas por sincronización inversa antes de cada disparo de COB.",
        "Pasos COB de préstamos, ahorro e inversores siguen ejecutando su lógica en AS-IS (son de DOM-F03/F04/F09) pero los secuencia el orquestador TO-BE."],
       ["Paridad de configuración: mismo comportamiento AS-IS con la configuración servida desde TO-BE (requisitos CFG).",
        "Equivalencia de planificación: misma secuencia, horarios y parámetros de jobs que el Quartz AS-IS; catch-up de COB atrasado.",
        "Fecha de negocio: avance, COB atrasado y viaje en el tiempo en entorno de prueba.", "Rendimiento: latencia de la sincronización inversa de configuración por debajo del umbral W0."],
       "Planificador TO-BE en modo sombra (calcula qué dispararía) frente al Quartz AS-IS durante al menos un cierre mensual; configuración en paralelo con 0 diferencias.",
       ["Congelar cambios de configuración y códigos.", "Carga, reconciliación y conmutación de /v1/codes, /v1/configurations, /v1/externalservice, /v1/businessdate, /v1/jobs, /v1/scheduler y resto de rutas de DOM-T04/DOM-T03.",
        "En el mismo cambio: deshabilitar triggers Quartz AS-IS y habilitar el planificador TO-BE por tenant."],
       "Reactivar triggers Quartz AS-IS y rutas a AS-IS; las tablas legacy están completas por la sincronización inversa.",
       "Ninguno mientras la sincronización inversa de configuración y fecha sea completa.",
       COMMON_EXIT + ["APP-001 y APP-014 sin escrituras ni planificación propias (siguen alojando código ejecutado por orden de TO-BE)."]),
    _w("W2", "Identidad y acceso + Integración y eventos", ["DOM-T01", "DOM-T02"],
       "Mover completos DOM-T01 (usuarios, roles, permisos, autenticación, 2FA) y DOM-T02 (eventos externos, webhooks, carga masiva, API Batch, SDK, interoperabilidad técnica) a TO-BE.",
       "DOM-T01 (fan-in 15) y DOM-T02 (fan-in 14) son prerrequisito de cualquier dominio de negocio TO-BE. No mueven saldos y validan el patrón completo (enrutamiento, sincronización inversa, rollback) con riesgo bajo.",
       ["W1 cerrada.", "IdP OAuth2/OIDC corporativo operativo (ADR-007) y decisión sobre migración de credenciales.",
        "Matriz de permisos AS-IS (1.025 requisitos AUTH, códigos de permiso, maker-checker por tarea) congelada como contrato.",
        "Inventario de destinos de webhooks y consumidores Kafka/ActiveMQ del banco."],
       ["DOM-T01 maestro de m_appuser, m_role, m_permission, m_role_permission y políticas de contraseña; sincronización inversa a AS-IS; AS-IS valida tokens del IdP común (perfil OAuth2).",
        "Bandeja de checker unificada: el gateway agrega /v1/makercheckers de AS-IS y TO-BE.",
        "DOM-T02: bus TO-BE maestro para consumidores externos; webhooks, carga masiva (siempre vía gateway hacia el sistema de registro de cada entidad), API Batch y SDK en TO-BE.",
        "SEND_ASYNCHRONOUS_EVENTS y PURGE_EXTERNAL_EVENTS de TO-BE activos; la instancia AS-IS que drena m_external_event la dispara el orquestador TO-BE hasta la decomisión."],
       ["Tokens oauth_access_token y twofactor_access_token no se migran: re-autenticación en el corte.",
        "Los eventos de dominios aún en AS-IS se generan en m_external_event y el puente los publica en el bus TO-BE con el mismo esquema."],
       ["Matriz de autorización completa: endpoint x permiso x rol, en AS-IS y TO-BE, mismo resultado.", "Maker-checker extremo a extremo con bandeja unificada.",
        "Contratos AsyncAPI/Avro: compatibilidad hacia atrás de los 196 eventos; sin pérdida ni duplicado.", "Seguridad del IdP (MFA, expiración, revocación); webhooks con mismo payload."],
       "Shadow de autorización (0 discrepancias) durante un ciclo de altas/bajas y cambios de rol; doble emisión de webhooks en modo 'no enviar' durante un cierre mensual.",
       ["Congelar altas/cambios de usuarios y roles.", "Carga final y verificación de usuarios/roles/permisos.", "Conmutar rutas de DOM-T01 y DOM-T02 y suscripciones externas al bus TO-BE.", "Activar sincronización inversa."],
       "Rutas de vuelta a AS-IS; tablas legacy completas; el bus conserva offsets para reprocesar.", "Ninguno mientras la sincronización inversa y el outbox AS-IS sigan activos.",
       COMMON_EXIT),
    _w("W3", "Documentos, comunicaciones e informes (dominios funcionales sin saldos)", ["DOM-F12", "DOM-F11", "DOM-F13"],
       "Mover completos DOM-F12 (documentos e imágenes), DOM-F11 (campañas, SMS, email, notificaciones, encuestas) y DOM-F13 (informes y analítica).",
       "Son los primeros dominios de negocio y no modifican saldos: consumen datos de los demás por CDC/eventos. DOM-F12 (126 requisitos, 4 tablas) actúa como piloto del patrón en negocio.",
       ["W2 cerrada.", "Modelo de lectura con forma legacy alimentado por CDC para que los informes SQL (stretchy_report) funcionen sin reescritura inmediata.",
        "Inventario de pasarelas SMS/SMTP/FCM y almacenamiento S3/fichero."],
       ["DOM-F12: documentos e imágenes con referencias (entityType, entityId) válidas en ambos sistemas.",
        "DOM-F11: comunicaciones disparadas por eventos AS-IS (vía puente) y TO-BE; jobs EXECUTE_REPORT_MAILING_JOBS, UPDATE_SMS_OUTBOUND_WITH_CAMPAIGN_MESSAGE, SEND_MESSAGES_TO_SMS_GATEWAY, GET_DELIVERY_REPORTS_FROM_SMS_GATEWAY, UPDATE_EMAIL_OUTBOUND_WITH_CAMPAIGN_MESSAGE, EXECUTE_EMAIL.",
        "DOM-F13: informes y consultas sobre el modelo de lectura TO-BE; reescritura progresiva de SQL de informes."],
       ["Las entidades propietarias (cliente, préstamo...) siguen en AS-IS: se referencian por ID y se validan por API/CDC.", "Un único emisor de mensajes por tenant; AS-IS en modo 'no enviar' durante el paralelo."],
       ["Documentos: subida, descarga, borrado, límites y tipos; objetos verificados por checksum.", "Regresión de informes: mismos parámetros -> mismas filas y totales.",
        "E2E de comunicaciones con pasarelas de prueba; reintentos y DLQ."],
       "Doble ejecución de informes y doble generación de mensajes en modo 'no enviar' durante al menos un cierre mensual y una campaña completa.",
       ["Conmutar rutas de los tres dominios.", "Desactivar jobs de comunicaciones en AS-IS y activarlos en TO-BE por tenant en el mismo cambio."],
       "Reactivar jobs y rutas AS-IS; el bus mantiene offsets.", "Ninguno técnico mientras el outbox AS-IS siga activo.",
       COMMON_EXIT),
    _w("W4", "Datos de referencia: organización y catálogo de productos y precios", ["DOM-F10", "DOM-F08"],
       "Hacer de TO-BE el maestro completo de oficinas, personal, cajas, festivos y divisas (DOM-F10) y de productos, cargos, impuestos, tipos, fondos y formatos de cuenta (DOM-F08).",
       "DOM-F10 (fan-in 13) y DOM-F08 (fan-in 11) son datos de referencia de los dominios de cumplimiento. Moverlos antes que los contratos permite que el AS-IS siga funcionando con réplica legacy y que los contratos TO-BE nazcan con referencias nativas.",
       ["W3 cerrada.", "ADR-002 aprobado: DOM-F08 absorbe por SPLIT 1.082 requisitos de definición de producto de APP-006, APP-008, APP-009 y APP-010.",
        "Estrategia de identificadores: IDs legacy preservados; nuevos registros TO-BE en rango reservado."],
       ["DOM-F10: oficinas, jerarquía, personal, cajas/tellers, festivos, días laborables, divisas.",
        "DOM-F08: productos de préstamo, ahorro, depósitos, acciones y capital circulante, cargos, impuestos, tipos y tipos flotantes, fondos, formatos de número de cuenta, mezclas de productos (aplicación de referencia en app-dom-f08-catalogo-productos/).",
        "Sincronización inversa obligatoria a las tablas legacy (FKs de m_loan, m_savings_account, etc.)."],
       ["AS-IS lee productos y oficinas de sus tablas legacy alimentadas desde TO-BE.", "Cambios de producto que afectan a contratos vivos se validan contra ambos sistemas antes de publicarse."],
       ["Reconciliación campo a campo de catálogos (0 diferencias).", "Regresión de cálculo: calendarios y simulaciones AS-IS con producto replicado idénticos.",
        "Festivos: reprogramación de cuotas (APPLY_HOLIDAYS_TO_LOANS) idéntica."],
       "Comparación diaria de catálogos y de simulaciones de calendario durante al menos un cambio de tipos/cargos publicado.",
       ["Congelar cambios de catálogo.", "Carga, reconciliación y conmutación de todas las rutas de DOM-F10 y DOM-F08.", "Activar sincronización inversa."],
       "Rutas de vuelta a AS-IS; tablas legacy completas.", "Primer producto creado en TO-BE con atributo sin equivalente legacy (se prohíbe durante la convivencia).",
       COMMON_EXIT),
    _w("W5", "Parte y Cliente", ["DOM-F01"],
       "Mover completo el sistema de registro de clientes, grupos, centros, direcciones, identificadores, familia, notas, reuniones y asistencia.",
       "DOM-F01 tiene fan-in 14 y 47 FKs entrantes en AS-IS: es el maestro del que cuelgan todos los contratos. Se mueve antes que los contratos y se replica a legacy.",
       ["W4 cerrada.", "Calidad de datos de cliente perfilada con plan de limpieza aprobado.", "Datatables de usuario (x_registered_table) de m_client/m_group inventariadas por tenant."],
       ["Clientes, grupos, centros y relaciones en TO-BE.", "Transferencias de clientes entre oficinas/grupos orquestadas desde TO-BE con actualización de contratos AS-IS por ACL (SAGA-10).",
        "Búsqueda global (/v1/search) agregada por sistema de registro."],
       ["Contratos AS-IS referencian m_client legacy, alimentada por sincronización inversa con el mismo ID.", "Alta de cliente + apertura de cuenta: saga TO-BE (cliente) -> AS-IS (cuenta)."],
       ["Reconciliación 1:1 de clientes y relaciones.", "Ciclo de vida completo con mismos estados y eventos.", "Regresión de procesos AS-IS dependientes (apertura de préstamo/ahorro de un cliente migrado)."],
       "Shadow de escrituras: cada alta/modificación en TO-BE se verifica contra su reflejo legacy y la respuesta equivalente del AS-IS en entorno espejo.",
       ["Drenar maker-checker pendiente de entidades de cliente.", "Carga final + CDC catch-up + reconciliación.", "Conmutar rutas /v1/clients, /v1/groups, /v1/centers y resto del dominio.", "Activar sincronización inversa."],
       "Rutas de vuelta a AS-IS; legacy completo por sincronización inversa.", "Ninguno mientras la sincronización inversa sea completa.",
       COMMON_EXIT),
    _w("W6", "Contabilidad financiera + Capital social", ["DOM-F07", "DOM-F05"],
       "Mover completos el libro mayor (DOM-F07) y el capital social de socios (DOM-F05): primer movimiento de dinero, con riesgo acotado.",
       "Ahorro y préstamos contabilizan en DOM-F07; tener el mayor en TO-BE antes evita contabilizar desde TO-BE en AS-IS. DOM-F05 (166 requisitos, 6 tablas, 1 job) es el producto financiero más pequeño.",
       ["W5 cerrada.", "Contabilización AS-IS -> TO-BE probada: los asientos de préstamos y ahorro AS-IS llegan al mayor TO-BE por CDC/eventos sin pérdida ni duplicado.",
        "Calendario contable acordado: el corte se hace tras un cierre de periodo."],
       ["DOM-F07: plan de cuentas, mapeos, asientos manuales, cierres, provisiones, saldo acumulado y balance de comprobación (ACCOUNTING_RUNNING_BALANCE_UPDATE, UPDATE_TRIAL_BALANCE_DETAILS).",
        "DOM-F05: cuentas de acciones, compras/rescates, dividendos (POST_DIVIDENTS_FOR_SHARES) con abono en ahorro AS-IS por saga (SAGA-13)."],
       ["Préstamos y ahorro AS-IS siguen escribiendo acc_gl_journal_entry legacy; el CDC los ingiere en el mayor TO-BE con su id de origen (idempotencia).",
        "El AS-IS consulta saldos GL de la réplica legacy alimentada desde TO-BE."],
       ["Reconciliación contable diaria: balance de comprobación AS-IS (paralelo) == TO-BE por oficina, divisa y cuenta, tolerancia 0.",
        "Cierre de periodo, asientos de cierre y ganancias retenidas.", "Dividendos: cálculo y abono idénticos."],
       "Mayor en paralelo durante al menos dos cierres mensuales consecutivos y un ciclo de dividendos.",
       ["Tras el cierre de periodo: carga del mayor, reconciliación de saldos y conmutación de todas las rutas de DOM-F07 y DOM-F05."],
       "Antes del PONR: rutas a AS-IS y reaplicación de asientos TO-BE en legacy desde el log de sincronización inversa.",
       "Primer cierre de periodo contable ejecutado sólo en TO-BE.", COMMON_EXIT + ["Dos cierres con 0 diferencias."]),
    _w("W7", "Depósitos y ahorro + Pagos y transferencias", ["DOM-F04", "DOM-F06"],
       "Mover completos cuentas de ahorro, depósitos a plazo y recurrentes (DOM-F04) y transferencias, instrucciones permanentes e interoperabilidad (DOM-F06).",
       "DOM-F04 tiene 1.783 requisitos, 10 jobs y 6 pasos COB. DOM-F06 coordina movimientos entre ahorro y préstamos; se mueve con el ahorro para que el orquestador de sagas viva en TO-BE mientras los préstamos sigan en AS-IS.",
       ["W6 cerrada.", "Sagas ahorro (TO-BE) <-> préstamo (AS-IS) probadas con compensación e idempotencia.", "Retenciones de garantía sobre ahorro inventariadas por préstamo AS-IS."],
       ["DOM-F04: ciclo de vida de cuentas, depósitos, retiradas, bloqueos, intereses, cargos, dormancia, vencimientos y sus 10 jobs y 6 pasos COB.",
        "DOM-F06: transferencias, instrucciones permanentes (EXECUTE_STANDING_INSTRUCTIONS), /v1/interoperation, medios de pago."],
       ["Repago de préstamo AS-IS desde ahorro TO-BE, desembolso a ahorro y retenciones de garantía: sagas con reserva -> confirmación -> compensación.",
        "Por tenant, los jobs y pasos COB de ahorro se ejecutan en un único sistema."],
       ["Reconciliación de saldos por cuenta (saldo, disponible, retenido) y de transacciones; tolerancia 0.", "Abono de intereses en paralelo al céntimo.",
        "Sagas con fallos inyectados en cada paso.", "Interoperabilidad con el switch en entorno de prueba."],
       "Ahorro en paralelo durante al menos un abono de intereses, un cierre mensual, un vencimiento de depósitos y la ejecución de instrucciones permanentes.",
       ["Tras COB: drenar sagas y maker-checker; carga final; reconciliación; conmutar todas las rutas, jobs y pasos COB de DOM-F04 y DOM-F06 por tenant."],
       "Antes del PONR: rutas y jobs a AS-IS; legacy completo por sincronización inversa.", "Primer abono de intereses ejecutado sólo en TO-BE.",
       COMMON_EXIT),
    _w("W8", "Originación y evaluación de crédito", ["DOM-F02"],
       "Mover completa la originación (solicitudes, evaluación, buró de crédito ThitsaWorks) a TO-BE; la cartera de préstamos sigue en AS-IS.",
       "DOM-F02 (271 requisitos) es pequeño y ensaya, con riesgo acotado, la integración con DOM-F03 antes de mover el dominio más crítico. Las solicitudes aprobadas crean el préstamo en AS-IS por ACL.",
       ["W7 cerrada.", "Contrato ACL de creación de préstamo AS-IS desde TO-BE probado con idempotencia."],
       ["Solicitudes, evaluación, consulta y reporte a buró en TO-BE.", "Creación del préstamo aprobado en AS-IS por ACL con clave de idempotencia; compensación si falla."],
       ["DOM-F03 sigue en AS-IS: TO-BE lo invoca por gateway/ACL y recibe sus eventos por el puente."],
       ["E2E solicitud -> aprobación -> préstamo AS-IS.", "Integración con buró de crédito en entorno de prueba.", "Contratos ACL con fallos inyectados."],
       "Doble evaluación (AS-IS de referencia, TO-BE sin efectos) durante al menos un ciclo mensual de solicitudes.",
       ["Conmutar todas las rutas de DOM-F02 por tenant; conmutar el conector de buró."],
       "Rutas de originación a AS-IS.", "Ninguno: los préstamos creados siguen en AS-IS.", COMMON_EXIT),
    _w("W9", "Cumplimiento de préstamos (cartera completa y COB de préstamos)", ["DOM-F03"],
       "Mover completo DOM-F03 por tenant: préstamos, capital circulante, calendarios, transacciones, cargos, garantías, morosidad, reestructuraciones, 11 jobs y 19 pasos COB.",
       "Es el dominio más grande y crítico (3.185 requisitos propietarios, 73 tablas, 161 eventos, máquina de estados con 21 transiciones). Se mueve al final, cuando todos sus proveedores ya están en TO-BE, y por tenant completo para que nunca haya préstamos del mismo tenant en dos COB.",
       ["W8 cerrada.", "Equivalencia de cálculo certificada: calendarios, intereses, recálculo, morosidad, devengos y provisiones idénticos para todos los productos del banco."],
       ["Carga de cartera viva con estado y fecha de negocio coherentes; COB de préstamos y de capital circulante ejecutado en TO-BE.",
        "Jobs de APP-006 (UPDATE_LOAN_ARREARS_AGEING, APPLY_HOLIDAYS_TO_LOANS, ADD_ACCRUAL_ENTRIES, RECALCULATE_INTEREST_FOR_LOAN, GENERATE_LOANLOSS_PROVISIONING, LOAN_DELINQUENCY_CLASSIFICATION...) en TO-BE."],
       ["Hasta el corte del tenant, el orquestador TO-BE dispara el LOAN_COB AS-IS por la API de jobs; tras el corte ejecuta el COB TO-BE. Nunca ambos para el mismo tenant.",
        "Sagas con ahorro (SAGA-04/06/08/09) pasan a transacciones locales TO-BE."],
       ["Golden master: préstamos reales anonimizados recalculados en TO-BE y comparados cuota a cuota.", "Equivalencia COB paso a paso con mismos eventos.",
        "Las 21 transiciones de estado observadas.", "Rendimiento del COB con volumen real (umbral = línea base W0)."],
       "COB en paralelo (TO-BE en modo cálculo sin efectos) durante al menos un ciclo completo de cuotas, un cierre de mes con provisiones y la clasificación de morosidad.",
       ["Por tenant, tras COB: congelar operaciones, carga final, reconciliación (principal, intereses, cargos, penalizaciones, sobrepagos por préstamo), conmutar todas las rutas, jobs y pasos COB del dominio."],
       "Antes del primer COB TO-BE del tenant: rutas a AS-IS sin pérdida (la cartera AS-IS queda intacta hasta el PONR).",
       "Primer COB de préstamos ejecutado sólo en TO-BE para el tenant.", COMMON_EXIT + ["Cartera reconciliada al céntimo."]),
    _w("W10", "Transferencia de activos a inversores", ["DOM-F09"],
       "Mover completo DOM-F09: propietarios de activos externos, compras/recompras y el paso COB EXTERNAL_ASSET_OWNER_TRANSFER.",
       "Depende de DOM-F03 (préstamos transferidos) y DOM-F07 (contabilización); se mueve cuando ambos están en TO-BE, eliminando la última saga cruzada (SAGA-12).",
       ["W9 cerrada en todos los tenants."], ["Inversores, transferencias y su paso COB en TO-BE."],
       ["Hasta el corte, el paso COB AS-IS contabiliza en legacy y el CDC lo ingiere en el mayor TO-BE."],
       ["Reconciliación de titularidad y asientos por préstamo transferido.", "Equivalencia del paso COB."],
       "Paso COB en paralelo (modo cálculo) durante al menos un ciclo de transferencias.",
       ["Conmutar /v1/external-asset-owners y el paso COB por tenant."], "Rutas y paso COB a AS-IS.", "Primera transferencia liquidada sólo en TO-BE.",
       COMMON_EXIT),
    _w("W11", "Decomisión final y cierre de la transición", [],
       "Retirar el AS-IS: desactivar sincronizaciones, archivar históricos, retirar tablas legacy y el despliegue único del monolito.",
       "Fineract AS-IS es una unidad de despliegue única (APP-001-FND-ARQ-001): ninguna aplicación lógica se apaga físicamente hasta que ningún dominio tenga sistema de registro en AS-IS.",
       ["W10 cerrada en todos los tenants.", "Periodo de retención AS-IS acordado con cumplimiento normativo."],
       ["Desactivar sincronización inversa y CDC; archivar m_portfolio_command_source, request_audit_table, historiales de jobs y outbox como histórico de sólo lectura.",
        "Retirar las 27 aplicaciones lógicas AS-IS y el despliegue (JAR/WAR/Docker/Kubernetes); retirar puentes de convivencia del gateway.",
        "Retirar los 5 RETIREMENT_CANDIDATE y los 51 TECHNICAL_REPLACEMENT_PROPOSED con su aprobación registrada."],
       ["No queda convivencia: el gateway enruta el 100 % a TO-BE."],
       ["Acceso a histórico (consulta, auditoría, informes regulatorios) desde el archivo.", "Recuperación ante desastre del TO-BE completo."],
       "No aplica.", ["Apagado del AS-IS en sólo lectura durante el periodo de retención; después, retirada definitiva."],
       "Reactivación del AS-IS en sólo lectura desde la última copia (no hay vuelta atrás operativa).", "Retirada de la BD AS-IS.",
       ["Las 27 aplicaciones AS-IS decomisionadas; 12.718 requisitos verificados en TO-BE o retirados con aprobación."]),
]

WAVE = {w["id"]: w for w in WAVES}
BASE_EXIT = {w["id"]: list(w["exit"]) for w in WAVES}

# ---------------------------------------------------------------- requisitos por oleada
REQ_TYPE_TEST = {
    "FR": ("E2E + contrato API + paralelo", "Misma respuesta y mismos efectos que AS-IS para el mismo caso"),
    "BR": ("Componente + paralelo comparativo", "Misma decisión/resultado de la regla"),
    "VAL": ("Contrato negativo", "Mismo rechazo y mismo código de error"),
    "FLD": ("Contrato", "Mismo tipo, obligatoriedad, formato y valores por defecto"),
    "ERR": ("Negativo + mapeo de errores", "Mismo código, estado HTTP y mensaje funcional"),
    "AUTH": ("Matriz de autorización", "Mismo permitido/denegado por rol y permiso"),
    "TRX": ("Integración con inyección de fallos", "Mismo límite de atomicidad; en sagas, estado final consistente"),
    "DATA": ("Reconciliación de migración", "Recuentos, checksums y sumas de control idénticos"),
    "BAT": ("Equivalencia de batch/COB", "Mismos efectos y eventos por ejecución"),
    "CFG": ("Paridad de configuración", "Mismo comportamiento con la misma configuración"),
    "INT": ("Contrato API/AsyncAPI + compatibilidad Avro", "Consumidores existentes sin cambios"),
    "NFR": ("Rendimiento / resiliencia", "No regresión frente a la línea base W0"),
    "OPS": ("Aceptación operativa (OAT)", "Procedimientos de operación ensayados"),
    "SEC": ("Seguridad (SAST/DAST/pentest)", "Sin regresión frente a SECURITY.md"),
    "UI": ("No aplica", "NOT_APPLICABLE: la UI es un repositorio externo"),
}


def build_requirements():
    rows = []
    for r in OWN:
        w = req_wave(r)
        tl, cr = REQ_TYPE_TEST.get(r["requirement_type"], ("Revisión", ""))
        rows.append(dict(requirement_id=r["requirement_id"], as_is_application=r["as_is_application"], requirement_type=r["requirement_type"],
                         capability=r["capability"], title=r["title"], target_domain=r["target_domain"], mapping_type=r["mapping_type"],
                         approval_status=r["approval_status"], wave=w, subwave=("RETIRADA" if r["mapping_type"] in MAP_WAVE else "DOMINIO COMPLETO"),
                         verification=tl, acceptance=cr, evidence_ids=r["evidence_ids"]))
    return rows


def app_main_domain(app, reqs):
    c = C.Counter(r["target_domain"] for r in reqs if r["as_is_application"] == app)
    return c.most_common(1)[0][0] if c else None


PLATFORM_HOSTS = {"APP-001": "Arranque, multi-tenancy y configuración de todas las aplicaciones AS-IS restantes",
                  "APP-003": "Pipeline de comandos, maker-checker y auditoría de las aplicaciones AS-IS restantes",
                  "APP-014": "Ejecución, por orden del orquestador TO-BE (W1), de los jobs y pasos COB de dominios aún en AS-IS hasta W10",
                  "APP-015": "Outbox de eventos externos de las aplicaciones AS-IS restantes",
                  "APP-026": "Extensión de ejemplo acoplada al core (RETIREMENT_CANDIDATE)",
                  "APP-027": "Construcción, pruebas y entrega del AS-IS mientras exista"}


def build_apps(reqs):
    by_app = C.defaultdict(list)
    for r in reqs:
        by_app[r["as_is_application"]].append(r)
    func = {}
    for a, rs in by_app.items():
        func[a] = max((r["wave"] for r in rs), key=WI.get)
        if a in PLATFORM_HOSTS:
            func[a] = LAST
    # consumidores AS-IS (FK / import) de cada aplicación: sus tablas legacy deben existir hasta que todos se decomisionen
    consumers = C.defaultdict(set)
    for d in DEPS:
        if d["target"].startswith("APP-") and d["type"] in ("DATA_FOREIGN_KEY", "CODE_IMPORT"):
            consumers[d["target"]].add(d["source"])
    rows = []
    for a in sorted(APPS):
        rs = by_app.get(a, [])
        dw = C.Counter(r["wave"] for r in rs)
        cons = sorted(c for c in consumers[a] if c in func)
        last = max([func[a]] + [func[c] for c in cons], key=WI.get)
        rows.append(dict(application_id=a, name=APPS[a]["name"], requirements=len(rs),
                         target_domains=sorted({r["target_domain"] for r in rs}),
                         requirements_by_wave={k: dw[k] for k in WAVE_IDS if dw[k]},
                         first_wave=min(dw, key=WI.get) if dw else "", functional_decommission_wave=func.get(a, LAST),
                         legacy_data_retirement_wave=last, physical_decommission_wave=LAST,
                         as_is_consumers=cons, hosts=PLATFORM_HOSTS.get(a, ""),
                         jobs=APPS[a]["jobs"], cob_steps=APPS[a]["cob_steps"], tables=APPS[a]["tables"], endpoints=APPS[a]["endpoints"]))
    return rows


# ---------------------------------------------------------------- tablas
T04_REFERENCE_TABLES = ("m_code", "m_code_value", "c_configuration", "c_external_service", "c_external_service_properties", "c_account_number_format", "r_enum_value",
                        "timezones", "ref_loan_transaction_processing_strategy", "mix_taxonomy", "mix_taxonomy_mapping", "mix_xbrl_namespace", "m_business_date")
HISTORY = ("batch_job_execution", "batch_step_execution", "job_run_history", "m_portfolio_command_source", "request_audit_table", "m_command",
           "_history", "m_external_event")
TRANSIENT = ("_locks", "c_cache", "oauth_access_token", "oauth_refresh_token", "twofactor_access_token", "acme_note_dummy")
TENANCY = ("tenants", "tenant_server_connections", "m_tenant_oidc_config")


def table_category(t, owner):
    if t in TENANCY:
        return "TENANT_REGISTRY"
    if any(t.endswith(x) or t == x for x in TRANSIENT):
        return "TRANSIENT"
    if any(x in t for x in HISTORY) or t.startswith("batch_job_execution"):
        return "HISTORY"
    if owner in ("DOM-F08", "DOM-F10") or t in T04_REFERENCE_TABLES:
        return "REFERENCE"
    if any(x in t for x in ("transaction", "journal_entry", "repayment_schedule", "_schedule", "charge_paid", "_installment", "dividend", "_balance")):
        return "TRANSACTIONAL"
    return "MASTER"


STRATEGY = {
    "REFERENCE": "Carga completa + reconciliación campo a campo; congelación de cambios durante el corte",
    "MASTER": "Carga inicial masiva + CDC de puesta al día + reconciliación; corte tras drenar maker-checker",
    "TRANSACTIONAL": "Carga histórica por lotes + CDC hasta el corte + reconciliación con sumas de control monetarias",
    "HISTORY": "No se migra como dato operativo: se archiva en sólo lectura (retención normativa) en W11",
    "TRANSIENT": "No se migra: se drena (vacía) antes del corte y se regenera en TO-BE",
    "TENANT_REGISTRY": "Registro de tenants: TO-BE lo lee del AS-IS por CDC desde W0; maestro en TO-BE con DOM-T04 (W1) y sincronización inversa al AS-IS hasta W11",
}


def table_wave(t, owner):
    return DOMAIN_WAVE[owner]


def money_columns():
    out = {}
    for f in glob.glob(str(T / "DOM-*" / "data-model.json")):
        for t in json.load(open(f))["tables"]:
            out[t["name"]] = [c["name"] for c in t["columns"] if str(c.get("type", "")).upper().startswith("DECIMAL")]
    return out


def build_tables():
    money = money_columns()
    fk_in = C.Counter()
    for d in DEPS:
        if d["type"] == "DATA_FOREIGN_KEY":
            fk_in[d["target"]] += 1
    rows = []
    for r in TABLES:
        t, owner = r["table"], r["owner_domain"]
        w = table_wave(t, owner)
        cat = table_category(t, owner)
        cons = [c for c in r["consumer_domains"].split(";") if c]
        earlier = sorted({DOMAIN_WAVE[c] for c in cons if WI[DOMAIN_WAVE[c]] < WI[w]}, key=WI.get)
        later = [c for c in cons if WI[DOMAIN_WAVE[c]] > WI[w]]
        # tablas con consumidores AS-IS posteriores (FK/código) necesitan réplica legacy hasta que ese consumidor migre
        rev_until = max([DOMAIN_WAVE[c] for c in later] + [w], key=WI.get) if later else ""
        if cat in ("MASTER", "REFERENCE", "TRANSACTIONAL") and not rev_until and fk_in[r["as_is_application"]] and owner not in ("DOM-F03",):
            rev_until = LAST
        checks = ["recuento de filas", "checksum por fila de columnas de negocio", "integridad referencial (IDs preservados)"]
        if money.get(t):
            checks.append("sumas de control de " + ", ".join(money[t][:6]) + ("…" if len(money[t]) > 6 else ""))
        if cat in ("HISTORY", "TRANSIENT"):
            checks = ["recuento archivado" if cat == "HISTORY" else "tabla vacía antes del corte"]
        rows.append(dict(table=t, owner_domain=owner, as_is_application=r["as_is_application"], category=cat, migration_wave=w,
                         strategy=STRATEGY[cat], cdc_to_to_be_from=(earlier[0] if earlier else ("W0" if cat == "TENANT_REGISTRY" else "")),
                         reverse_sync_until=("" if cat in ("HISTORY", "TRANSIENT") else rev_until), consumer_domains=cons,
                         money_columns=money.get(t, []), reconciliation=checks, as_is_requirement=r["as_is_requirement"]))
    return rows


# ---------------------------------------------------------------- endpoints / enrutamiento
AGGREGATED = {"/v1/makercheckers": "Bandeja de checker agregada AS-IS + TO-BE (W2-W10)", "/v1/audits": "Auditoría agregada AS-IS + TO-BE (W1-W10)",
              "/v2/audits": "Auditoría agregada AS-IS + TO-BE (W1-W10)", "/v1/search": "Búsqueda agregada por sistema de registro (W5-W10)",
              "/v1/jobs": "Lista de jobs: planificador TO-BE maestro con estado de las ejecuciones AS-IS disparadas (W1-W10)", "/v1/scheduler": "Estado del planificador TO-BE y de las ejecuciones AS-IS disparadas (W1-W10)"}


def build_routes():
    rows = []
    n = 0
    for f in sorted(glob.glob(str(T / "DOM-*" / "contracts" / "openapi.json"))):
        dom = pathlib.Path(f).parts[-3][:7]
        o = json.load(open(f))
        for path, ops in o["paths"].items():
            for m, op in ops.items():
                if not isinstance(op, dict) or "x-as-is" not in op:
                    continue
                x = op["x-as-is"]
                pre = "/".join(path.split("/")[:3])
                w = DOMAIN_WAVE[dom]
                agg = AGGREGATED.get(pre, "")
                key = "tenant + método + ruta"
                if dom == "DOM-F03" and pre in ("/v1/loans", "/v1/working-capital-loans"):
                    key = "tenant + método + ruta (cartera completa del tenant, anillos W9)"
                n += 1
                rows.append(dict(route_id=f"ROUTE-{n:04d}", method=m.upper(), path=path, operation_id=op.get("operationId", ""),
                                 as_is_application=x.get("application", ""), as_is_class=x.get("class", ""), target_domain=dom, cutover_wave=w,
                                 before="AS-IS", during_observation=("AGREGADO" if agg else ("SHADOW (lectura espejada)" if m.lower() == "get" else "AS-IS con verificación en TO-BE")),
                                 after=("AGREGADO hasta W10; TO-BE en W11" if agg else "TO-BE"), routing_key=key, aggregation=agg,
                                 typed_dispatch=x.get("typed_dispatch", False), requirements=x.get("requirements", []),
                                 evidence=f"{x.get('file', '')}:{x.get('line', '')}"))
    return rows


# ---------------------------------------------------------------- integraciones en convivencia
def bridge(style, first, src_first):
    s = " ".join(style)
    if src_first:  # origen ya en TO-BE, destino aún en AS-IS
        if "EVENT" in s:
            return "TO-BE consume los eventos AS-IS del outbox m_external_event republicados por el puente en el bus TO-BE"
        if "SYNC_API" in s:
            return "TO-BE invoca la API AS-IS a través del gateway y la ACL (comandos legacy), con clave de idempotencia"
        return "TO-BE lee la réplica CDC de las tablas AS-IS (referencia por ID + API de consulta AS-IS)"
    if "EVENT" in s:
        return "AS-IS sigue publicando en su outbox; TO-BE (destino) se suscribe vía puente; respuestas de TO-BE reflejadas en legacy por sincronización inversa"
    if "SYNC_API" in s:
        return "El código AS-IS llama a su servicio interno, que opera sobre la réplica legacy; las escrituras sobre entidades del destino se redirigen por ACL a la API TO-BE"
    return "AS-IS lee sus tablas legacy alimentadas por sincronización inversa desde TO-BE (mismos IDs, FKs intactas)"


def build_integrations():
    rows = []
    for i in TINTS:
        s = i["source_domain"]
        ws = DOMAIN_WAVE[s]
        if i["target_kind"] == "DOMAIN":
            wt = DOMAIN_WAVE[i["target"]]
            lo, hi = sorted([ws, wt], key=WI.get)
            cross = f"{lo}–{WAVE_IDS[WI[hi] - 1]}" if lo != hi else ""
            b = bridge(i.get("proposed_styles", []), lo, WI[ws] < WI[wt]) if lo != hi else "Ambos lados migran en la misma oleada: integración nativa TO-BE"
            rows.append(dict(integration_id=i["integration_id"], source_domain=s, target=i["target"], target_kind="DOMAIN",
                             source_wave=ws, target_wave=wt, intra_as_is_until=(WAVE_IDS[WI[lo] - 1] if WI[lo] > 0 else ""),
                             cross_system_window=cross, native_to_be_from=hi, proposed_styles=i.get("proposed_styles", []), bridge=b,
                             tests="Contrato consumidor-proveedor en ambos sentidos + E2E cruzado + inyección de fallos" if cross else "Contrato + E2E",
                             evidence_ids=i.get("evidence_ids", [])))
        else:
            rows.append(dict(integration_id=i["integration_id"], source_domain=s, target=i["target"], target_kind="EXTERNAL_SYSTEM",
                             source_wave=ws, target_wave="", intra_as_is_until=(WAVE_IDS[WI[ws] - 1] if WI[ws] > 0 else ""),
                             cross_system_window="", native_to_be_from=ws, proposed_styles=i.get("proposed_styles", []),
                             bridge="Conexión duplicada AS-IS y TO-BE hacia el sistema externo durante el paralelo; sólo el sistema de registro emite efectos (el otro en modo 'no enviar')",
                             tests="Prueba de conectividad, contrato y E2E con el sistema externo en entorno de prueba", evidence_ids=i.get("evidence_ids", [])))
    return rows


EXT_NAMES = {d["target"]: d["target_name"] for d in DEPS if not d["target"].startswith("APP-")}
EXT_PLAN = {
    "EXT-RDBMS": ("W0-W11", "BD por tenant AS-IS de origen del CDC; BD TO-BE por dominio/esquema. Validar motor por tenant (SQL específico de motor)."),
    "EXT-OAUTH2-IDP": ("W2", "IdP común para AS-IS (perfil OAuth2) y TO-BE desde W2 (DOM-T01)."),
    "EXT-WEB-APP": ("W0-W11", "La web-app (repo externo) apunta al gateway: el enrutamiento es transparente si los contratos REST se mantienen."),
    "EXT-S3": ("W3", "Mismo bucket o copia verificada por checksum; DOM-F12 maestro desde W3."),
    "EXT-LOCALSTACK": ("W0", "Sólo pruebas: emulación S3 en entornos de integración."),
    "EXT-KAFKA": ("W0/W2", "Bus TO-BE desde W0; consumidores externos conmutados con DOM-T02 en W2; outbox AS-IS puenteado hasta W11."),
    "EXT-ACTIVEMQ": ("W0/W2", "Igual que Kafka para despliegues con JMS; armonizar versión del broker (finding TEC)."),
    "EXT-SMTP": ("W3", "Envíos desde TO-BE en W3 (DOM-F11); AS-IS en modo 'no enviar' durante el paralelo."),
    "EXT-SMS-GATEWAY": ("W3", "Campañas y 2FA por SMS desde TO-BE; un único emisor por tenant."),
    "EXT-FCM": ("W3", "Notificaciones push desde TO-BE."),
    "EXT-TWILIO": ("W3", "Hook SMS desde TO-BE."),
    "EXT-PENTAHO": ("W3", "Informes Pentaho contra el modelo de lectura TO-BE con forma legacy."),
    "EXT-OTEL": ("W0", "Trazas correlacionadas extremo a extremo gateway -> AS-IS/TO-BE."),
    "EXT-QUARTZ-STORE": ("W1", "Planificador TO-BE (DOM-T03) maestro desde W1; triggers Quartz AS-IS deshabilitados; el AS-IS ejecuta sólo lo que el orquestador le ordena por la API de jobs."),
    "EXT-WEBHOOK-TARGETS": ("W2", "Destinos de webhooks reciben desde TO-BE; mismo payload."),
    "EXT-THITSAWORKS": ("W8", "Buró de crédito invocado desde TO-BE con la originación."),
    "EXT-INTEROP-SWITCH": ("W7", "El switch de interoperabilidad conmuta a TO-BE con DOM-F06."),
}


def build_externals():
    return [dict(system_id=k, name=EXT_NAMES.get(k, k), switch_wave=v[0], approach=v[1]) for k, v in EXT_PLAN.items()]


# ---------------------------------------------------------------- jobs y COB
DELEGATED_JOB_LOGIC = {"LOAN_COB": "DOM-F03", "WORKING_CAPITAL_LOAN_COB_JOB": "DOM-F03", "UPDATE_NPA": "DOM-F03", "EXECUTE_DIRTY_JOBS": "DOM-F03",
                       "JOURNAL_ENTRY_AGGREGATION": "DOM-F07", "RETAINED_EARNING": "DOM-F07",
                       "SEND_ASYNCHRONOUS_EVENTS": None, "PURGE_EXTERNAL_EVENTS": None, "PURGE_PROCESSED_COMMANDS": None}


def build_jobs(reqs):
    rows = []
    for f in sorted(glob.glob(str(A / "APP-*" / "batch-catalogue.json"))):
        b = json.load(open(f))
        a = b["application_id"]
        md = app_main_domain(a, reqs)
        for j in b.get("jobs", []):
            w = DOMAIN_WAVE[md]
            note = ""
            if j["enum"] in DELEGATED_JOB_LOGIC:
                ld = DELEGATED_JOB_LOGIC[j["enum"]]
                note = (f"Disparo y planificación en TO-BE desde {w} (dominio {md} completo); la lógica sigue ejecutándose en AS-IS por orden del orquestador (API de jobs, {JOB_API}) hasta que {ld} migra en {DOMAIN_WAVE[ld]}"
                        if ld else f"TO-BE ejecuta su equivalente desde {w}; la instancia AS-IS (outbox/comandos legacy) la dispara el orquestador TO-BE hasta {LAST}")
            rows.append(dict(kind="JOB", name=j["enum"], display_name=j.get("display_name", ""), as_is_application=a, target_domain=md, transfer_wave=w,
                             rule="Por tenant, se desactiva en AS-IS y se activa en TO-BE en el mismo cambio controlado (nunca doble ejecución)", note=note,
                             evidence=f"{j['file']}:{j['line']}"))
        for s in b.get("cob_steps", []):
            w = DOMAIN_WAVE["DOM-F09" if a == "APP-021" else md]
            rows.append(dict(kind="COB_STEP", name=s["enum"], display_name=s.get("name", ""), as_is_application=a, target_domain=("DOM-F09" if a == "APP-021" else md),
                             transfer_wave=w, rule="Se ejecuta dentro del COB del sistema de registro del contrato; equivalencia paso a paso probada en paralelo",
                             note="", evidence=f"{s['file']}:{s['line']}"))
    return rows


# ---------------------------------------------------------------- flujos transaccionales cruzados (sagas)
SAGAS = [
    ("SAGA-01", "Contabilización de transacciones de préstamo en el mayor", "DOM-F03", "DOM-F07", None, None,
     "Asiento generado por el préstamo AS-IS en la misma transacción BD; CDC lo ingiere en el mayor TO-BE con id de origen.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/loanaccount/service/LoanJournalEntryPosterImpl.java", 90),
    ("SAGA-02", "Contabilización de transacciones de ahorro en el mayor", "DOM-F04", "DOM-F07", None, None,
     "Igual que SAGA-01 hasta que el ahorro migra; después, evento de contabilización TO-BE nativo.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/savings/domain/SavingsAccountDomainServiceJpa.java", 306),
    ("SAGA-03", "Contabilización de operaciones de acciones", "DOM-F05", "DOM-F07", None, None,
     "Ambos migran juntos: contabilización nativa TO-BE.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/shareaccounts/service/ShareAccountWritePlatformServiceJpaRepositoryImpl.java", 92),
    ("SAGA-04", "Transferencia ahorro -> repago de préstamo", "DOM-F06", "DOM-F03", None, None,
     "Saga TO-BE: retención en ahorro -> repago AS-IS por ACL con clave de idempotencia -> confirmación; compensación: liberar retención.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/account/service/AccountTransfersWritePlatformServiceImpl.java", 188),
    ("SAGA-05", "Transferencia entre cuentas de ahorro", "DOM-F06", "DOM-F04", None, None,
     "Ambos migran juntos: transacción local TO-BE.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/account/service/AccountTransfersWritePlatformServiceImpl.java", 154),
    ("SAGA-06", "Ejecución de instrucciones permanentes", "DOM-F06", "DOM-F03", None, None,
     "Como SAGA-04 cuando el destino es un préstamo AS-IS.",
     "fineract-account-transfer/src/main/java/org/apache/fineract/portfolio/account/service/StandingInstructionExecutionServiceImpl.java", 61),
    ("SAGA-07", "Transferencia de intereses a ahorro (job)", "DOM-F04", "DOM-F04", None, None,
     "Job movido con el ahorro.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/savings/jobs/transferinteresttosavings/TransferInterestToSavingsTasklet.java", 50),
    ("SAGA-08", "Desembolso de préstamo a cuenta de ahorro", "DOM-F03", "DOM-F04", None, None,
     "AS-IS desembolsa e invoca depósito TO-BE por ACL; si el depósito falla, se revierte el desembolso (compensación) antes de confirmar.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/loanaccount/api/LoanTransactionsApiResource.java", 684),
    ("SAGA-09", "Retención de fondos de garantes sobre ahorro", "DOM-F03", "DOM-F04", None, None,
     "Retenciones existentes migradas con el ahorro; nuevas retenciones solicitadas por AS-IS a TO-BE por ACL.",
     "fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/guarantor/service/GuarantorDomainServiceImpl.java", 169),
    ("SAGA-10", "Transferencia de clientes entre grupos/oficinas con sus préstamos", "DOM-F01", "DOM-F03", None, None,
     "TO-BE mueve el cliente y ordena por ACL la actualización de oficina/grupo/oficial en los préstamos AS-IS; compensación: revertir el cliente.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/transfer/service/TransferWritePlatformServiceJpaRepositoryImpl.java", 208),
    ("SAGA-11", "Interoperabilidad: depósitos/retiradas desde switch", "DOM-F06", "DOM-F04", None, None,
     "Ambos migran juntos.",
     "fineract-provider/src/main/java/org/apache/fineract/interoperation/service/InteropServiceImpl.java", 448),
    ("SAGA-12", "Transferencia de préstamos a inversores en COB y su contabilización", "DOM-F09", "DOM-F07", None, None,
     "Paso COB AS-IS contabiliza en legacy (CDC al mayor TO-BE) hasta que DOM-F09 migra (W10).",
     "fineract-investor/src/main/java/org/apache/fineract/investor/cob/loan/LoanAccountOwnerTransferBusinessStep.java", 155),
    ("SAGA-13", "Abono de dividendos de acciones en ahorro", "DOM-F05", "DOM-F04", None, None,
     "TO-BE calcula dividendos y abona en ahorro AS-IS por ACL con idempotencia; reconciliación del ciclo.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/shareaccounts/service/ShareAccountSchedularServiceImpl.java", 45),
]


def build_sagas():
    rows = []
    for sid, name, src, dst, _frm, _to, how, f, ln in SAGAS:
        frm, to = sorted([DOMAIN_WAVE[src], DOMAIN_WAVE[dst]], key=WI.get)
        rows.append(dict(saga_id=sid, flow=name, source_domain=src, target_domain=dst, cross_system_from=frm, cross_system_until=to,
                         cross_system=(frm != to), handling=how,
                         guarantees="Clave de idempotencia; outbox; compensación definida; reconciliación diaria; alerta si queda en estado intermedio" if frm != to else "Transacción local TO-BE",
                         evidence=f"{GH}{f}#L{ln}"))
    return rows


# ---------------------------------------------------------------- riesgos
def build_risks():
    rows = []
    blockers = C.defaultdict(list)
    for f in FINDINGS:
        if f["potential_blocker"] == "True":
            blockers[f["title"].split("(")[0].strip()].append(f["finding_id"])
    base = [
        ("RSK-01", "W0", "Ciclo de dependencias de código entre 22 aplicaciones impide aislar dominios", "Dependencia circular de código entre aplicaciones lógicas",
         "ALTA", "ALTA", "Estrangulamiento por API/gateway y no por separación de código del monolito; ADR-001 (monolito modular primero).", "Mantener el dominio en AS-IS y ampliar la ACL."),
        ("RSK-02", "W4-W10", "FKs entre tablas de distintas aplicaciones rompen al mover el sistema de registro", "Integridad referencial entre tablas de distintas aplicaciones",
         "ALTA", "ALTA", "Preservación de IDs + sincronización inversa a tablas legacy hasta la decomisión de los consumidores (ADR-004).", "Rollback de rutas; la réplica legacy está completa."),
        ("RSK-03", "W0-W11", "Unidad de despliegue única: no se puede apagar una aplicación AS-IS de forma independiente", "Unidad de despliegue única para 24 aplicaciones lógicas",
         "ALTA", "MEDIA", "Decomisión funcional (sin rutas ni escrituras ni jobs) por oleada; retirada física sólo en W11.", "N/A"),
        ("RSK-04", "W1-W10", "Doble ejecución de jobs/COB sobre el mismo contrato", "", "MEDIA", "ALTA",
         "Regla 'un único sistema por tenant y job'; conmutación atómica; alarmas de ejecución duplicada.", "Detener ambos planificadores; reconciliar; reprocesar en el sistema de registro."),
        ("RSK-05", "W7-W9", "Pérdida de atomicidad en movimientos ahorro <-> préstamo entre sistemas", "", "MEDIA", "ALTA",
         "Sagas SAGA-04/06/08/09 con idempotencia, compensación y reconciliación diaria.", "Compensación manual guiada por el informe de sagas pendientes."),
        ("RSK-06", "W6", "Diferencias contables entre el mayor AS-IS y TO-BE", "", "MEDIA", "ALTA",
         "Dos cierres mensuales en paralelo con tolerancia 0 antes del corte; corte tras cierre de periodo.", "Mantener AS-IS como mayor oficial y repetir el paralelo."),
        ("RSK-07", "W9", "Diferencias de cálculo en calendarios, intereses y morosidad de préstamos", "", "MEDIA", "ALTA",
         "Golden master con cartera real anonimizada; equivalencia COB paso a paso; corte por tenant.", "No conmutar el tenant; corregir y repetir."),
        ("RSK-08", "W0", "NFR, volumetría y SLA desconocidos (UNKNOWN en el descubrimiento)", "", "ALTA", "MEDIA",
         "Medir la línea base en producción AS-IS en W0 y usarla como umbral de no regresión.", "Escalado de la plataforma TO-BE antes de cada corte."),
        ("RSK-09", "W3", "Informes SQL (stretchy_report) y datatables de usuario acoplados al esquema legacy", "", "ALTA", "MEDIA",
         "Modelo de lectura con forma legacy hasta W11; inventario por tenant de x_registered_table; reescritura progresiva.", "Ejecutar el informe en AS-IS (sólo lectura) mientras exista."),
        ("RSK-10", "W0", "SQL por concatenación de cadenas y dependencias con avisos publicados", "Construcción de SQL por concatenación de cadenas",
         "MEDIA", "MEDIA", "No portar el patrón a TO-BE; consultas parametrizadas; SCA en CI; actualizar dependencias con aviso.", "Bloquear la oleada si SAST/SCA detecta regresión."),
        ("RSK-11", "W2", "Migración de credenciales y 2FA al IdP", "Autenticación Basic habilitada por defecto", "MEDIA", "MEDIA",
         "Decidir hash compatible o re-enrolamiento; comunicación previa; ventana de doble validación.", "Mantener autenticación AS-IS para el anillo afectado."),
        ("RSK-12", "W0-W10", "Requisitos PENDING_APPROVAL (1.138) sin decisión bloquean el diseño de DOM-F08 y DOM-T04", "", "ALTA", "MEDIA",
         "Triaje en W0 con dueño de negocio; la oleada no entra sin decisión.", "Mantener el comportamiento AS-IS (PRESERVED) por defecto."),
        ("RSK-13", "W2-W11", "Eventos perdidos o duplicados en el puente outbox AS-IS -> bus TO-BE", "Eventos externos con esquemas Avro pero sin especificación A",
         "MEDIA", "ALTA", "Idempotencia por id de evento; reconciliación de recuentos por tipo; AsyncAPI publicada.", "Reprocesar desde el outbox AS-IS (no purgar hasta conciliar)."),
        ("RSK-14", "W0-W11", "SQL y DDL específicos de motor y procedimiento almacenado en Liquibase", "SQL y DDL específicos de motor", "MEDIA", "MEDIA",
         "Pruebas de migración por motor real de cada tenant.", "Excluir el tenant del anillo hasta validar."),
        ("RSK-16", "W1-W10", "Un dominio grande movido completo concentra el riesgo de su oleada (p. ej. DOM-F03 con 3.185 requisitos)", "", "MEDIA", "ALTA",
         "Dominio completo pero por anillos de tenants (prueba -> piloto -> resto); paralelo en ciclos de negocio; PONR por tenant; cada tenant con rollback independiente.", "Detener el despliegue de anillos y mantener el resto de tenants en AS-IS."),
        ("RSK-15", "W0-W11", "Extensiones custom acopladas a paquetes internos del core", "Extensiones custom acopladas a paquetes internos del core", "BAJA", "MEDIA",
         "Inventario de extensiones reales del banco; reimplementación sobre contratos TO-BE.", "Mantener la extensión en AS-IS hasta W11."),
    ]
    for rid, w, desc, ftitle, prob, imp, mit, cont in base:
        fids = []
        for k, v in blockers.items():
            if ftitle and k.startswith(ftitle[:40]):
                fids += v
        if ftitle and not fids:
            fids = [f["finding_id"] for f in FINDINGS if f["title"].startswith(ftitle[:40])]
        rows.append(dict(risk_id=rid, waves=w, risk=desc, source_findings=fids, probability=prob, impact=imp, mitigation=mit, contingency=cont,
                         indicator="Ver KPIs de convivencia", status="PROPOSED", rating_basis="Valoración cualitativa del plan (no medida)"))
    return rows


# ---------------------------------------------------------------- pruebas
TEST_TYPES = [
    ("TST-01", "Unitarias", "Lógica de dominio TO-BE", "W0-W10", "Equipo de dominio", "Cobertura de reglas BR/VAL de la oleada"),
    ("TST-02", "Componente", "Servicio de dominio con dependencias simuladas", "W0-W10", "Equipo de dominio", "Todas las reglas y errores de la oleada"),
    ("TST-03", "Contrato API (OpenAPI)", "Compatibilidad de los endpoints heredados", "W1-W10", "Equipo de dominio + QA", "100 % de rutas de la oleada"),
    ("TST-04", "Contrato de eventos (AsyncAPI/Avro)", "Compatibilidad hacia atrás de los 196 eventos", "W2-W10", "Integración", "100 % de eventos del dominio"),
    ("TST-05", "Integración de convivencia", "Gateway, ACL, CDC, sincronización inversa, puente de eventos", "W0-W11", "Plataforma", "Sin pérdida/duplicado; latencias en umbral"),
    ("TST-06", "Extremo a extremo (E2E)", "Procesos de negocio completos cruzando AS-IS y TO-BE", "W1-W10", "QA", "Procesos de la oleada + procesos cruzados"),
    ("TST-07", "Regresión AS-IS", "Suite AS-IS (226 features, tests de integración) contra el gateway", "W0-W10", "QA", "0 regresiones en lo que sigue en AS-IS"),
    ("TST-08", "Ejecución en paralelo", "Comparador de respuestas, eventos, saldos y asientos", "W1-W10", "QA + negocio", "0 diferencias no explicadas en la ventana"),
    ("TST-09", "Reconciliación de datos", "Recuentos, checksums, sumas monetarias, invariantes", "W1-W11", "Datos", "0 diferencias"),
    ("TST-10", "Ensayos de migración (mock)", "Mock 1 subconjunto, mock 2 copia completa anonimizada, mock 3 ensayo cronometrado", "W1-W10", "Datos + operaciones", "3 ensayos superados; tiempos dentro de la ventana"),
    ("TST-11", "Ensayo de cutover y rollback", "Ejecución completa del runbook y su vuelta atrás", "W1-W10", "Operaciones", "Rollback ensayado y medido"),
    ("TST-12", "Rendimiento y carga", "Picos, COB, cierres, carga masiva", "W0-W10", "Rendimiento", "No regresión frente a la línea base W0"),
    ("TST-13", "Resiliencia y caos", "Caídas de CDC, bus, gateway, BD; particiones de red", "W0-W10", "Plataforma", "Recuperación sin pérdida"),
    ("TST-14", "Seguridad", "SAST, SCA, DAST, pentest, matriz de autorización, modelo SECURITY.md", "W0-W11", "Seguridad", "Sin hallazgos críticos/altos abiertos"),
    ("TST-15", "Batch y COB", "Equivalencia de jobs y pasos COB; catch-up; fecha de negocio", "W1-W10", "QA + operaciones", "Mismos efectos y eventos"),
    ("TST-16", "Multi-tenant", "Aislamiento y enrutamiento por tenant; anillos", "W0-W10", "Plataforma", "Sin fuga entre tenants"),
    ("TST-17", "Aceptación de usuario (UAT)", "Escenarios de negocio por rol", "W1-W10", "Negocio", "Firma de negocio"),
    ("TST-18", "Aceptación operativa (OAT)", "Monitorización, alertas, backups, procedimientos", "W0-W11", "Operaciones", "Runbooks ensayados"),
    ("TST-19", "Recuperación ante desastre", "RPO/RTO de AS-IS + TO-BE en convivencia", "W0, W6, W11", "Operaciones", "RPO/RTO acordados (hoy UNKNOWN)"),
    ("TST-20", "Archivo e histórico", "Acceso a auditoría e históricos tras la decomisión", "W11", "Cumplimiento", "Consultas regulatorias disponibles"),
]


def build_tests():
    return [dict(test_id=t[0], type=t[1], scope=t[2], waves=t[3], owner_role=t[4], exit_criterion=t[5]) for t in TEST_TYPES]


def regression_baseline():
    out = []
    for f in sorted(glob.glob(str(A / "APP-*" / "source-coverage.json"))):
        s = json.load(open(f))
        out.append(dict(application_id=s["application_id"], test_files=s.get("files_by_category", {}).get("test", 0)))
    return out


# ---------------------------------------------------------------- métricas de secuenciación
def domain_metrics(reqs, tables, jobs):
    fo, fi = C.Counter(), C.Counter()
    ext = C.defaultdict(set)
    for d in TDEPS:
        if d["target_kind"] == "DOMAIN":
            fo[d["source_domain"]] += 1
            fi[d["target"]] += 1
        else:
            ext[d["source_domain"]].add(d["target"])
    rq = C.Counter(r["target_domain"] for r in reqs)
    tb = C.Counter(t["owner_domain"] for t in tables)
    jb = C.Counter(j["target_domain"] for j in jobs)
    out = []
    for d in sorted(DOMS):
        r = DOMS[d]
        out.append(dict(domain_id=d, name=r["name"], wave=DOMAIN_WAVE[d], requirements=rq[d], tables=tb[d], apis=int(r["apis"]), events=int(r["events"]),
                        jobs_and_cob=jb[d], fan_in=fi[d], fan_out=fo[d], external_systems=len(ext[d]), as_is_apps=r["primary_as_is_applications"],
                        money=("SÍ" if d in ("DOM-F03", "DOM-F04", "DOM-F05", "DOM-F06", "DOM-F07", "DOM-F09") else "NO")))
    return out


def build():
    reqs = build_requirements()
    apps = build_apps(reqs)
    tables = build_tables()
    routes = build_routes()
    ints = build_integrations()
    jobs = build_jobs(reqs)
    for w in WAVES:
        w["exit"] = BASE_EXIT[w["id"]] + ([f"Aplicaciones AS-IS en decomisión funcional al cierre: {', '.join(a['application_id'] for a in apps if a['functional_decommission_wave'] == w['id'])}."]
                                          if any(a["functional_decommission_wave"] == w["id"] for a in apps) else [])
    model = dict(generated=GEN_DATE, commit=COMMIT, status="PROPOSED", waves=WAVES, domain_wave=DOMAIN_WAVE,
                 migration_unit="DOMINIO_COMPLETO", capability_overrides=[],
                 retirement_exceptions=[dict(mapping_type=k, wave=v, requirements=sum(1 for r in reqs if r["mapping_type"] == k)) for k, v in MAP_WAVE.items()],
                 metrics=domain_metrics(reqs, tables, jobs), apps=apps, externals=build_externals(), sagas=build_sagas(),
                 risks=build_risks(), tests=build_tests(), regression_baseline=regression_baseline(),
                 counts=dict(requirements=len(reqs), tables=len(tables), routes=len(routes), integrations=len(ints), jobs=len([j for j in jobs if j["kind"] == "JOB"]),
                             cob_steps=len([j for j in jobs if j["kind"] == "COB_STEP"]), apps=len(apps), domains=len(DOMS)))
    return model, reqs, tables, routes, ints, jobs


def publish():
    model, reqs, tables, routes, ints, jobs = build()
    OUT.mkdir(exist_ok=True)
    json.dump(model, open(OUT / "transition-plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    wcsv(OUT / "wave-requirements.csv", reqs, list(reqs[0].keys()))
    wcsv(OUT / "application-decommission.csv", model["apps"], list(model["apps"][0].keys()))
    wcsv(OUT / "data-migration-plan.csv", tables, list(tables[0].keys()))
    wcsv(OUT / "routing-plan.csv", routes, list(routes[0].keys()))
    wcsv(OUT / "integration-coexistence.csv", ints, list(ints[0].keys()))
    wcsv(OUT / "batch-transition.csv", jobs, list(jobs[0].keys()))
    wcsv(OUT / "cross-system-sagas.csv", model["sagas"], list(model["sagas"][0].keys()))
    wcsv(OUT / "risk-register.csv", model["risks"], list(model["risks"][0].keys()))
    wcsv(OUT / "test-strategy.csv", model["tests"], list(model["tests"][0].keys()))
    wcsv(OUT / "external-systems-transition.csv", model["externals"], list(model["externals"][0].keys()))
    return model, reqs, tables, routes, ints, jobs


if __name__ == "__main__":
    m, *_ = publish()
    print(json.dumps(m["counts"], ensure_ascii=False))
