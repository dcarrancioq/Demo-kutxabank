"""Modelo determinista del plan de transición por oleadas AS-IS -> TO-BE (Apache Fineract).

Lee sólo artefactos publicados en el repositorio (findings as-is_fineract / dominios to-be_fineract)
y produce registros JSON/CSV. Todo el contenido es PROPOSED: no se ha ejecutado ninguna migración.
"""
import collections as C
import csv
import glob
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
A = ROOT / "findings as-is_fineract"
T = ROOT / "dominios to-be_fineract"
OUT = ROOT / "plan transicion_fineract"
GEN_DATE = "2026-12-07"
COMMIT = "0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca"
GH = f"https://github.com/apache/fineract/blob/{COMMIT}/"

WAVE_IDS = ["W0", "W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"]
WI = {w: i for i, w in enumerate(WAVE_IDS)}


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
DOMAIN_WAVE = {
    "DOM-T04": "W0",
    "DOM-T01": "W1", "DOM-F12": "W1",
    "DOM-F13": "W2", "DOM-F11": "W2", "DOM-T02": "W2",
    "DOM-F10": "W3", "DOM-F08": "W3",
    "DOM-F01": "W4",
    "DOM-F07": "W5", "DOM-F05": "W5", "DOM-T03": "W5",
    "DOM-F04": "W6", "DOM-F06": "W6",
    "DOM-F02": "W7", "DOM-F03": "W7", "DOM-F09": "W7",
}
# Excepciones por capacidad dentro de un dominio (la capacidad cambia de sistema de registro en otra oleada)
CAP_WAVE = {
    ("DOM-T04", "Códigos y valores"): "W3",
    ("DOM-T04", "Configuración global y servicios externos"): "W3",
    ("DOM-T04", "Fecha de negocio"): "W5",
    ("DOM-T03", "Close-of-Business"): "W7",
    ("DOM-T03", "Close-of-Business (COB) y planificación de jobs"): "W7",
    ("DOM-T03", "Particionado Spring Batch"): "W7",
}
MAP_WAVE = {"RETIREMENT_CANDIDATE": "W8", "TECHNICAL_REPLACEMENT_PROPOSED": "W8"}


def req_wave(r):
    return MAP_WAVE.get(r["mapping_type"]) or CAP_WAVE.get((r["target_domain"], r["capability"])) or DOMAIN_WAVE[r["target_domain"]]


SUBWAVE = {"DOM-F02": "W7A", "DOM-F03": "W7A/W7B", "DOM-F09": "W7C"}

WAVES = [
    dict(id="W0", name="Preparación, gobierno y habilitadores de convivencia",
         objective="Construir la plataforma TO-BE y todos los mecanismos que permiten que AS-IS y TO-BE convivan conectados, sin mover todavía ningún sistema de registro de negocio.",
         rationale="DOM-T04, DOM-T01 y DOM-T02 tienen el mayor fan-in del modelo (16, 15 y 14 dominios dependientes): ninguna oleada de negocio es segura sin plataforma, identidad y eventos comunes. Los findings bloqueantes de arquitectura (unidad de despliegue única, ciclo de 22 aplicaciones, 78 pares de FKs entre aplicaciones) se tratan aquí con decisiones, no con código de negocio.",
         subwaves=[],
         entry=["Patrocinio y comité de transición constituidos (go/no-go por oleada).",
                "ADR-001..ADR-007 revisados; ADR-002 (SPLIT de producto, 1.082 requisitos) y ADR-003 (pipeline tipado FSIP-5) aprobados o rechazados formalmente.",
                "1.138 requisitos PENDING_APPROVAL triados: aprobados, rechazados o diferidos con dueño.",
                "Inventario de tenants y bases de datos reales del banco (motor PostgreSQL/MariaDB/MySQL por tenant) disponible."],
         activities=[
             "Plataforma TO-BE (DOM-T04): runtime, multi-tenancy por cabecera Fineract-Platform-TenantId (ADR-006), configuración externa, observabilidad OpenTelemetry, CI/CD con SBOM y firma de artefactos.",
             "Pipeline de escritura tipado (CommandDispatcher, ADR-003) como estándar en TO-BE; sin handlers legacy nuevos.",
             "Gateway de convivencia delante de AS-IS: inicialmente enruta el 100 % al AS-IS (modo transparente) y registra tráfico para la línea base.",
             "Registro de propiedad (system-of-record registry): (tenant, tipo de entidad, id) -> AS-IS | TO-BE; único punto de verdad del enrutamiento.",
             "Bus de eventos TO-BE (DOM-T02) con outbox y Avro (ADR-005); puente que reemite los eventos del outbox AS-IS (m_external_event) con los mismos esquemas.",
             "CDC basado en log sobre la BD AS-IS de cada tenant hacia modelos de lectura TO-BE; sincronización inversa TO-BE -> tablas legacy preparada (desactivada).",
             "Capa anticorrupción (ACL) que traduce JsonCommand/CommandWrapper legacy a DTOs tipados y viceversa.",
             "Comparador de ejecución en paralelo (respuestas API, eventos Avro, saldos, calendarios, asientos) y motor de reconciliación de datos.",
             "Línea base de rendimiento, volumetría y SLA medida en producción AS-IS (hoy UNKNOWN en el descubrimiento).",
             "Remediación previa de findings SEC con avisos publicados en dependencias, credenciales por defecto, keystore autofirmado y autenticación Basic (ver registro de riesgos).",
             "Arnés de regresión: automatizar como oráculo las 226 features y 2.081 ficheros de test AS-IS (fineract-e2e-tests, integration-tests, unitarios)."],
         coexistence=["Todo el tráfico de negocio sigue en AS-IS; TO-BE sólo recibe tráfico espejado de lectura (shadow) para calibrar el comparador.",
                      "Fecha de negocio, COB y jobs siguen gobernados por AS-IS."],
         tests=["Pruebas de la plataforma: unitarias, componentes, contratos de gateway/ACL, CDC (latencia, orden, duplicados, reanudación).",
                "Pruebas de seguridad (SAST, SCA, DAST) y revisión del modelo de amenazas de SECURITY.md para la arquitectura de convivencia.",
                "Pruebas de resiliencia: caída del CDC, del bus y del gateway con recuperación sin pérdida (idempotencia).",
                "Ensayo de enrutamiento: activar/desactivar una ruta ficticia por tenant en < 1 cambio de configuración."],
         parallel="Shadow de lectura sobre tráfico real sin efecto en negocio; objetivo: comparador con 0 falsos positivos conocidos.",
         cutover=["No hay cutover de negocio. Se activa el gateway en modo transparente por anillos de tenants."],
         rollback="Retirar el gateway del camino (DNS/ingress) y volver al acceso directo AS-IS.",
         ponr="No aplica.",
         exit=["Gateway, registro de propiedad, CDC, bus, ACL, comparador y reconciliación en producción con monitorización.",
               "Línea base de NFR medida y aprobada como umbral de no regresión.",
               "Plan de pruebas maestro y entornos (DEV, SIT, PRE con copia anonimizada, PARALELO) disponibles."]),
    dict(id="W1", name="Identidad y acceso + Gestión documental (piloto de convivencia)",
         objective="Mover el sistema de registro de usuarios, roles y permisos a TO-BE y pilotar la convivencia con un dominio de bajo riesgo financiero (documentos).",
         rationale="DOM-T01 es prerequisito de cualquier operación TO-BE (fan-in 15). DOM-F12 tiene 126 requisitos, 4 tablas, fan-out 3 y no mueve dinero: valida el patrón completo (enrutamiento, sincronización inversa, rollback) con riesgo mínimo.",
         subwaves=[],
         entry=["W0 cerrada.", "IdP OAuth2/OIDC corporativo operativo (ADR-007) y decisión sobre migración de credenciales (hash compatible o re-enrolamiento).",
                "Matriz de permisos AS-IS (1.025 requisitos AUTH, códigos de permiso, maker-checker por tarea) congelada como contrato."],
         activities=["TO-BE DOM-T01 como maestro de m_appuser, m_role, m_permission, m_role_permission y políticas de contraseña; sincronización inversa a AS-IS.",
                     "AS-IS pasa a validar tokens del IdP común (perfil OAuth2 de Fineract) para que una sesión sirva en ambos sistemas.",
                     "Mismos códigos de permiso en TO-BE (sin renombrar) y misma configuración maker-checker por tarea.",
                     "DOM-F12: documentos e imágenes de clientes, préstamos, etc. con almacenamiento S3/fichero; referencias por (entityType, entityId) válidas en ambos sistemas.",
                     "Bandeja de checker unificada: el gateway agrega /v1/makercheckers de AS-IS y TO-BE."],
         coexistence=["Las entidades propietarias de documentos (cliente, préstamo...) siguen en AS-IS: DOM-F12 las referencia por ID y valida existencia por API/CDC.",
                      "Tokens oauth_access_token y twofactor_access_token no se migran: re-autenticación en el corte."],
         tests=["Matriz de autorización completa: cada endpoint x permiso x rol, en AS-IS y TO-BE, mismo resultado (permitido/denegado).",
                "Pruebas de maker-checker extremo a extremo con bandeja unificada.", "Pruebas de seguridad del IdP (MFA, expiración, revocación).",
                "Documentos: subida, descarga, borrado, tamaños límite y tipos, con objetos S3 verificados por checksum."],
         parallel="Shadow de autorización: cada decisión del AS-IS se recalcula en TO-BE y se compara (objetivo 0 discrepancias) durante al menos un ciclo de altas/bajas de usuarios y un cambio de roles.",
         cutover=["Congelar altas/cambios de usuarios y roles.", "Carga final + verificación de usuarios/roles/permisos.", "Cambiar rutas /v1/users, /v1/roles, /v1/permissions, /v1/passwordpreferences, /v1/twofactor y documentos a TO-BE en el registro de propiedad.",
                  "Activar sincronización inversa a tablas legacy.", "Smoke test por rol crítico; hypercare."],
         rollback="Rutas de vuelta a AS-IS; las tablas legacy están completas por la sincronización inversa.",
         ponr="Primera baja/alta de usuario realizada sólo en el IdP sin réplica legacy (se evita mientras dure la convivencia).",
         exit=["0 discrepancias de autorización en el periodo de paralelo.", "APP-002 y APP-019 sin escrituras propias en AS-IS (decomisión funcional)."]),
    dict(id="W2", name="Informes, comunicaciones e integración periférica",
         objective="Migrar consumidores de datos y eventos que no son sistema de registro de saldos: informes, comunicaciones, webhooks, carga masiva, SDK y la fachada de eventos externos.",
         rationale="DOM-F13, DOM-F11 y DOM-T02 consumen datos de casi todos los dominios pero no los modifican financieramente; pueden alimentarse por CDC/eventos desde AS-IS y validar el bus de eventos con consumidores reales antes de mover saldos.",
         subwaves=[],
         entry=["W1 cerrada.", "Modelo de lectura con forma legacy (vista de compatibilidad) alimentado por CDC para que los informes SQL (stretchy_report) sigan funcionando sin reescritura inmediata.",
                "Inventario de destinos de webhooks, pasarelas SMS/SMTP/FCM y consumidores Kafka/ActiveMQ del banco."],
         activities=["DOM-F13: informes y consultas ad-hoc ejecutados sobre el modelo de lectura TO-BE; inventario y reescritura progresiva de los SQL de informes.",
                     "DOM-F11: campañas SMS/email, notificaciones y encuestas en TO-BE, disparadas por eventos (AS-IS vía puente y TO-BE nativos).",
                     "DOM-T02: webhooks, carga masiva (siempre por API del gateway, que enruta al sistema de registro de cada entidad), API Batch y SDK cliente; los consumidores externos se suscriben al bus TO-BE.",
                     "Jobs que cambian de sistema: EXECUTE_REPORT_MAILING_JOBS, UPDATE_SMS_OUTBOUND_WITH_CAMPAIGN_MESSAGE, SEND_MESSAGES_TO_SMS_GATEWAY, GET_DELIVERY_REPORTS_FROM_SMS_GATEWAY, UPDATE_EMAIL_OUTBOUND_WITH_CAMPAIGN_MESSAGE, EXECUTE_EMAIL."],
         coexistence=["Los eventos AS-IS se siguen generando en m_external_event (SEND_ASYNCHRONOUS_EVENTS/PURGE_EXTERNAL_EVENTS activos en AS-IS hasta W8) y el puente los publica en el bus TO-BE.",
                      "Los webhooks AS-IS se desactivan por tenant sólo cuando su equivalente TO-BE dispara para el mismo (entidad, acción)."],
         tests=["Regresión de informes: mismos parámetros -> mismo resultado (filas, totales) en AS-IS y TO-BE.",
                "Contratos AsyncAPI/Avro: compatibilidad hacia atrás de los 196 eventos; sin pérdida ni duplicado (idempotencia por id de evento).",
                "Pruebas de extremo a extremo de comunicaciones con pasarelas de prueba; reintentos y DLQ.",
                "Carga masiva: plantillas existentes producen las mismas altas, enrutadas al sistema de registro correcto."],
         parallel="Doble ejecución de informes y doble generación de mensajes en modo 'no enviar' durante al menos un cierre mensual y una campaña completa.",
         cutover=["Desactivar jobs de comunicaciones en AS-IS y activarlos en TO-BE por tenant.", "Conmutar suscripciones de consumidores externos al bus TO-BE.", "Conmutar rutas de informes y hooks."],
         rollback="Reactivar jobs y rutas AS-IS; el bus mantiene el offset para reprocesar sin pérdida.",
         ponr="Ninguno técnico mientras el outbox AS-IS siga activo.",
         exit=["Paridad de informes y mensajes en el periodo de paralelo.", "APP-016, APP-017, APP-018, APP-020, APP-024, APP-025 en decomisión funcional."]),
    dict(id="W3", name="Datos de referencia: organización, productos, precios y parametrización",
         objective="Hacer de TO-BE el maestro de oficinas, personal, cajas, festivos, divisas, productos, cargos, impuestos, tipos y códigos, manteniendo réplica legacy para los contratos que siguen en AS-IS.",
         rationale="DOM-F10 (fan-in 13) y DOM-F08 (fan-in 11) son datos de referencia de los dominios de cumplimiento. Moverlos antes que los contratos permite que los nuevos contratos TO-BE nazcan con referencias nativas; el AS-IS sigue funcionando con la réplica legacy.",
         subwaves=[],
         entry=["W2 cerrada.", "ADR-002 aprobado: DOM-F08 absorbe por SPLIT 1.082 requisitos de definición de producto de APP-006, APP-008, APP-009 y APP-010.",
                "Estrategia de identificadores: se preservan los IDs legacy; los nuevos registros TO-BE usan un rango reservado sin colisión."],
         activities=["DOM-F10: oficinas, jerarquía, personal, cajas/tellers, festivos, días laborables, divisas.",
                     "DOM-F08: productos de préstamo, ahorro, depósitos, acciones y capital circulante, cargos, impuestos, tipos, fondos, formatos de número de cuenta.",
                     "DOM-T04 (capacidades de referencia): códigos y valores, configuración global, servicios externos.",
                     "Sincronización inversa obligatoria a las tablas legacy (FKs de m_loan, m_savings_account, etc.)."],
         coexistence=["AS-IS lee productos/oficinas/códigos de sus tablas legacy, alimentadas desde TO-BE.",
                      "Cambios de producto que afectan a contratos vivos (p. ej. tipos) se validan contra ambos sistemas antes de publicarse."],
         tests=["Reconciliación campo a campo de catálogos (0 diferencias).",
                "Regresión de cálculo: calendarios de amortización y simulaciones AS-IS con producto replicado == antes del corte.",
                "Festivos y días laborables: reprogramación de cuotas (APPLY_HOLIDAYS_TO_LOANS) idéntica."],
         parallel="Comparación diaria de catálogos y de simulaciones de calendario durante al menos un cambio de tipos/cargos publicado.",
         cutover=["Congelar cambios de catálogo.", "Carga, reconciliación, conmutación de rutas /v1/offices, /v1/staff, /v1/tellers, /v1/holidays, /v1/currencies, /v1/loanproducts, /v1/savingsproducts, /v1/charges, /v1/taxes, /v1/codes, /v1/configurations...", "Activar sincronización inversa."],
         rollback="Rutas de vuelta a AS-IS; tablas legacy completas.",
         ponr="Primer producto creado en TO-BE con atributo sin equivalente legacy (se prohíbe durante la convivencia).",
         exit=["Catálogos reconciliados; APP-004 y APP-013 en decomisión funcional."]),
    dict(id="W4", name="Parte y Cliente",
         objective="Mover el sistema de registro de clientes, grupos, centros, direcciones, identificadores, notas, reuniones y familia a TO-BE.",
         rationale="DOM-F01 tiene fan-in 14 y 47 FKs entrantes en AS-IS: es el maestro del que cuelgan todos los contratos. Se mueve antes que los contratos y se replica a legacy.",
         subwaves=[],
         entry=["W3 cerrada.", "Calidad de datos de cliente perfilada (duplicados, identificadores, direcciones) con plan de limpieza aprobado.",
                "Datatables de usuario (x_registered_table) asociadas a m_client/m_group inventariadas en cada tenant."],
         activities=["Clientes, grupos, centros, direcciones, identificadores, familia, notas, reuniones y asistencia en TO-BE.",
                     "Transferencias de clientes entre oficinas/grupos: orquestadas desde TO-BE con actualización de contratos AS-IS por ACL (los préstamos JLG del cliente siguen en AS-IS).",
                     "Búsqueda global (/v1/search) agregada: clientes desde TO-BE y cuentas desde el sistema de registro de cada producto."],
         coexistence=["Contratos AS-IS referencian m_client legacy, alimentada por sincronización inversa con el mismo ID.",
                      "Alta de cliente y apertura de cuenta en la misma operación: saga TO-BE (cliente) -> AS-IS (cuenta)."],
         tests=["Reconciliación 1:1 de clientes y relaciones.", "Ciclo de vida: alta, activación, rechazo, retirada, cierre, reactivación, transferencia, con mismos estados y eventos.",
                "Regresión de procesos dependientes AS-IS (apertura de préstamo/ahorro de un cliente migrado)."],
         parallel="Shadow de escrituras: cada alta/modificación se ejecuta en TO-BE como sistema de registro y se verifica su reflejo legacy y la respuesta equivalente del AS-IS en entorno espejo.",
         cutover=["Drenar el maker-checker pendiente de entidades de cliente.", "Carga final + CDC catch-up + reconciliación.", "Conmutar rutas /v1/clients, /v1/groups, /v1/centers.", "Activar sincronización inversa."],
         rollback="Rutas de vuelta a AS-IS; legacy completo por sincronización inversa.",
         ponr="Ninguno mientras la sincronización inversa sea completa.",
         exit=["APP-005 en decomisión funcional; datos de cliente reconciliados."]),
    dict(id="W5", name="Contabilidad, capital social y orquestación de cierre",
         objective="Mover el libro mayor, el capital social y la fecha de negocio/planificador a TO-BE; primer dominio que mueve dinero (acciones) con riesgo acotado.",
         rationale="Los productos que migran después (ahorro, préstamos) contabilizan en DOM-F07; tener el mayor en TO-BE evita contabilizar desde TO-BE en AS-IS. DOM-F05 (166 requisitos, 6 tablas, 1 job) es el producto financiero más pequeño. La fecha de negocio debe ser única para ambos sistemas.",
         subwaves=[],
         entry=["W4 cerrada.", "Contabilización AS-IS -> TO-BE probada: los asientos que siguen generando préstamos y ahorro AS-IS llegan al mayor TO-BE por CDC/eventos sin pérdida ni duplicado.",
                "Calendario contable acordado: el corte se hace tras un cierre de periodo."],
         activities=["DOM-F07: plan de cuentas, mapeos, asientos manuales, cierres, provisiones, saldo acumulado y balance de comprobación (ACCOUNTING_RUNNING_BALANCE_UPDATE, UPDATE_TRIAL_BALANCE_DETAILS, JOURNAL_ENTRY_AGGREGATION, RETAINED_EARNING).",
                     "DOM-F05: cuentas de acciones, compras/rescates, dividendos (POST_DIVIDENTS_FOR_SHARES) con abono en ahorro AS-IS por saga.",
                     "DOM-T03 (planificación): fecha de negocio y fecha COB maestras en TO-BE; un orquestador de cierre conjunto secuencia COB AS-IS y TO-BE (INCREASE_BUSINESS_DATE_BY_1_DAY, INCREASE_COB_DATE_BY_1_DAY)."],
         coexistence=["Préstamos y ahorro AS-IS siguen escribiendo acc_gl_journal_entry legacy; el CDC los ingiere en el mayor TO-BE como asientos de subledger con su id de origen (idempotencia).",
                      "El AS-IS consulta saldos GL de la réplica legacy alimentada desde TO-BE para sus propias validaciones."],
         tests=["Reconciliación contable diaria: balance de comprobación AS-IS (paralelo) == TO-BE, por oficina, divisa y cuenta, tolerancia 0.",
                "Pruebas de cierre: cierre de periodo, asientos de cierre, ganancias retenidas.", "Dividendos: cálculo y abono idénticos.",
                "Pruebas de fecha de negocio: avance, COB atrasado (catch-up) y viaje en el tiempo en entorno de prueba."],
         parallel="Mayor en paralelo durante al menos dos cierres mensuales consecutivos y un ciclo de dividendos.",
         cutover=["Tras el cierre de periodo: carga del mayor, reconciliación de saldos, conmutación de rutas /v1/glaccounts, /v1/journalentries, /v1/accountingrules, /v1/glclosures, /v1/shareproduct, /v1/accounts/share.", "Mover el gobierno de fecha de negocio al orquestador TO-BE."],
         rollback="Antes del PONR: rutas a AS-IS y reaplicación de asientos TO-BE en legacy desde el log de sincronización inversa.",
         ponr="Primer cierre de periodo contable ejecutado sólo en TO-BE.",
         exit=["Dos cierres con 0 diferencias.", "APP-010 y APP-011 en decomisión funcional."]),
    dict(id="W6", name="Depósitos y ahorro + Pagos y transferencias",
         objective="Mover cuentas de ahorro, depósitos a plazo fijo y recurrentes, transferencias entre cuentas, instrucciones permanentes e interoperabilidad a TO-BE.",
         rationale="DOM-F04 tiene 1.783 requisitos, 10 jobs y 6 pasos COB. DOM-F06 coordina movimientos entre ahorro y préstamos; se mueve con el ahorro para que el orquestador de sagas viva en TO-BE mientras los préstamos sigan en AS-IS.",
         subwaves=[],
         entry=["W5 cerrada.", "Sagas cruzadas ahorro (TO-BE) <-> préstamo (AS-IS) probadas con compensación e idempotencia.",
                "Retenciones de garantía sobre ahorro (guarantor hold) inventariadas por préstamo AS-IS."],
         activities=["DOM-F04: ciclo de vida de cuentas, depósitos, retiradas, bloqueos, intereses, cargos, dormancia, vencimientos, SAVINGS_COB.",
                     "DOM-F06: transferencias, instrucciones permanentes (EXECUTE_STANDING_INSTRUCTIONS), /v1/interoperation, medios de pago.",
                     "Jobs que cambian de sistema: APPLY_ANNUAL_FEE_FOR_SAVINGS, POST_INTEREST_FOR_SAVINGS, PAY_DUE_SAVINGS_CHARGES, UPDATE_DEPOSITS_ACCOUNT_MATURITY_DETAILS, TRANSFER_INTEREST_TO_SAVINGS, GENERATE_RD_SCEHDULE, UPDATE_SAVINGS_DORMANT_ACCOUNTS, GENERATE_ADHOC_CLIENT_SCHEDULE, ADD_PERIODIC_ACCRUAL_ENTRIES_FOR_SAVINGS_WITH_INCOME_POSTED_AS_TRANSACTIONS, SAVINGS_COB."],
         coexistence=["Repago de préstamo AS-IS desde ahorro TO-BE, desembolso a ahorro y retenciones de garantía: sagas con reserva -> confirmación -> compensación.",
                      "Por tenant, los jobs de ahorro se ejecutan en un único sistema (se desactivan en AS-IS en el mismo cambio que se activan en TO-BE)."],
         tests=["Reconciliación de saldos por cuenta (saldo, disponible, retenido) y de transacciones; tolerancia 0.",
                "Intereses: abono de intereses en paralelo con mismo resultado al céntimo.",
                "Sagas: fallos inyectados en cada paso (timeout, rechazo, caída) con estado final consistente.",
                "Interoperabilidad: pruebas con el switch de interoperabilidad en entorno de prueba."],
         parallel="Ahorro en paralelo durante al menos un ciclo de abono de intereses, un cierre mensual, un vencimiento de depósitos y la ejecución de instrucciones permanentes.",
         cutover=["Tras COB: drenar sagas y maker-checker; carga final; reconciliación; conmutar rutas /v1/savingsaccounts, /v1/fixeddepositaccounts, /v1/recurringdepositaccounts, /v1/accounttransfers, /v1/standinginstructions, /v1/interoperation.", "Conmutar jobs por tenant."],
         rollback="Antes del PONR: rutas y jobs a AS-IS; legacy completo por sincronización inversa.",
         ponr="Primer abono de intereses ejecutado sólo en TO-BE.",
         exit=["Paralelo sin diferencias; APP-009, APP-012, APP-023 en decomisión funcional."]),
    dict(id="W7", name="Originación, préstamos, inversores y COB de préstamos",
         objective="Mover el dominio más grande y crítico (3.185 requisitos propietarios, 73 tablas, 161 eventos) en tres sub-oleadas: nuevo negocio, cartera viva e inversores.",
         rationale="DOM-F03 concentra la mayor complejidad (11 jobs, 11 pasos COB de préstamos y 8 de capital circulante, máquina de estados con 21 transiciones). Se mueve al final, cuando todos sus proveedores (cliente, producto, ahorro, contabilidad, pagos) ya están en TO-BE.",
         subwaves=[("W7A", "Nuevo negocio: originación (DOM-F02) y nuevos préstamos creados en TO-BE; la cartera existente sigue en AS-IS."),
                   ("W7B", "Cartera viva: migración de los préstamos existentes por tenant completo tras COB; COB de préstamos y capital circulante en TO-BE."),
                   ("W7C", "Inversores (DOM-F09): propietarios de activos externos y paso COB EXTERNAL_ASSET_OWNER_TRANSFER.")],
         entry=["W6 cerrada.", "Equivalencia de cálculo certificada: calendarios, intereses, recálculo, morosidad, devengos y provisiones idénticos para todos los productos de préstamo del banco.",
                "Decisión sobre exclusión de préstamos migrados en el COB AS-IS (los bloqueos m_loan_account_locks son candidatos pero su semántica debe validarse)."],
         activities=["W7A: originación y buró de crédito (ThitsaWorks) en TO-BE; solicitudes aprobadas crean préstamo TO-BE.",
                     "W7B: carga de cartera viva (préstamos, calendarios, transacciones, cargos, garantías, morosidad, reestructuraciones) con estado y fecha de negocio coherentes; COB de préstamos (LOAN_COB, WORKING_CAPITAL_LOAN_COB_JOB, UPDATE_NPA, EXECUTE_DIRTY_JOBS, jobs de APP-006) en TO-BE.",
                     "W7C: inversores, compras/recompras y su paso COB."],
         coexistence=["En W7A, un mismo tenant tiene préstamos en ambos sistemas: el registro de propiedad enruta por id de préstamo; los préstamos TO-BE no se replican a legacy y el COB AS-IS sólo procesa los suyos.",
                      "En W7B el corte es por tenant completo para no tener dos COB sobre la misma cartera."],
         tests=["Golden master de cálculo: miles de préstamos reales anonimizados recalculados en TO-BE y comparados cuota a cuota.",
                "Equivalencia COB: paso a paso, mismo resultado y mismos eventos.",
                "Máquina de estados: las 21 transiciones observadas con sus eventos de negocio.",
                "Pruebas de rendimiento del COB con volumen real (umbral = línea base W0)."],
         parallel="COB en paralelo (TO-BE en modo cálculo sin efectos) durante al menos un ciclo completo de cuotas mensual, un cierre de mes con provisiones y la clasificación de morosidad.",
         cutover=["W7A: conmutar la creación de solicitudes/préstamos al TO-BE.",
                  "W7B por tenant: tras COB, congelar operaciones, carga final, reconciliación (principal, intereses, cargos, penalizaciones, sobrepagos por préstamo), conmutar rutas /v1/loans, /v1/working-capital-loans, /v1/rescheduleloans, /v1/collectionsheet y jobs.",
                  "W7C: conmutar /v1/external-asset-owners y el paso COB."],
         rollback="W7A: rutas de creación a AS-IS. W7B: antes del primer COB TO-BE, rutas a AS-IS sin pérdida (la cartera AS-IS queda intacta hasta el PONR).",
         ponr="Primer COB de préstamos ejecutado sólo en TO-BE para el tenant.",
         exit=["Cartera reconciliada al céntimo; APP-006, APP-007, APP-008, APP-021, APP-022 en decomisión funcional."]),
    dict(id="W8", name="Decomisión final y cierre de la transición",
         objective="Retirar el AS-IS: desactivar sincronizaciones, archivar históricos, retirar tablas legacy y el despliegue único del monolito.",
         rationale="Fineract AS-IS es una unidad de despliegue única (APP-001-FND-ARQ-001): ninguna aplicación lógica se apaga físicamente hasta que no quede ninguna con sistema de registro en AS-IS.",
         subwaves=[],
         entry=["W7 cerrada en todos los tenants.", "Periodo de retención AS-IS acordado con cumplimiento normativo."],
         activities=["Desactivar sincronización inversa y CDC; archivar m_portfolio_command_source, request_audit_table, historiales de jobs y outbox como histórico de sólo lectura.",
                     "Retirar las 27 aplicaciones lógicas AS-IS y el despliegue (JAR/WAR/Docker/Kubernetes); retirar puentes de convivencia del gateway.",
                     "Retirar los 5 RETIREMENT_CANDIDATE y los 51 TECHNICAL_REPLACEMENT_PROPOSED con su aprobación registrada."],
         coexistence=["No queda convivencia: el gateway enruta el 100 % a TO-BE."],
         tests=["Prueba de acceso a histórico (consulta, auditoría, informes regulatorios) desde el archivo.", "Prueba de recuperación ante desastre del TO-BE completo."],
         parallel="No aplica.",
         cutover=["Apagado del AS-IS en modo sólo-lectura durante el periodo de retención; después, retirada definitiva."],
         rollback="Reactivación del AS-IS en sólo lectura desde la última copia (no hay vuelta atrás operativa).",
         ponr="Retirada de la BD AS-IS.",
         exit=["Las 27 aplicaciones AS-IS decomisionadas; 12.718 requisitos verificados en TO-BE o retirados con aprobación."]),
]
WAVE = {w["id"]: w for w in WAVES}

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
                         approval_status=r["approval_status"], wave=w, subwave=SUBWAVE.get(r["target_domain"], "") if w == "W7" else "",
                         verification=tl, acceptance=cr, evidence_ids=r["evidence_ids"]))
    return rows


def app_main_domain(app, reqs):
    c = C.Counter(r["target_domain"] for r in reqs if r["as_is_application"] == app)
    return c.most_common(1)[0][0] if c else None


PLATFORM_HOSTS = {"APP-001": "Arranque, multi-tenancy y configuración de todas las aplicaciones AS-IS restantes",
                  "APP-003": "Pipeline de comandos, maker-checker y auditoría de las aplicaciones AS-IS restantes",
                  "APP-014": "Planificador y COB de los préstamos AS-IS hasta W7B",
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
            func[a] = "W8"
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
                         first_wave=min(dw, key=WI.get) if dw else "", functional_decommission_wave=func.get(a, "W8"),
                         legacy_data_retirement_wave=last, physical_decommission_wave="W8",
                         as_is_consumers=cons, hosts=PLATFORM_HOSTS.get(a, ""),
                         jobs=APPS[a]["jobs"], cob_steps=APPS[a]["cob_steps"], tables=APPS[a]["tables"], endpoints=APPS[a]["endpoints"]))
    return rows


# ---------------------------------------------------------------- tablas
T04_TABLE_WAVE = {"m_code": "W3", "m_code_value": "W3", "c_configuration": "W3", "c_external_service": "W3", "c_external_service_properties": "W3",
                  "c_account_number_format": "W3", "r_enum_value": "W3", "timezones": "W3", "ref_loan_transaction_processing_strategy": "W3",
                  "mix_taxonomy": "W3", "mix_taxonomy_mapping": "W3", "mix_xbrl_namespace": "W3", "m_template_m_templatemappers": "W1",
                  "m_business_date": "W5", "m_selfservice_beneficiaries_tpt": "W6", "m_selfservice_user_client_mapping": "W4",
                  "m_pocket": "W6", "m_pocket_accounts_mapping": "W6", "m_entity_to_entity_access": "W1", "rpt_sequence": "W2"}
T03_TABLE_WAVE = {"m_loan_account_locks": "W7", "m_wc_loan_account_locks": "W7"}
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
    if owner in ("DOM-F08", "DOM-F10") or DOMAIN_WAVE.get(owner) == "W3" or T04_TABLE_WAVE.get(t) == "W3":
        return "REFERENCE"
    if any(x in t for x in ("transaction", "journal_entry", "repayment_schedule", "_schedule", "charge_paid", "_installment", "dividend", "_balance")):
        return "TRANSACTIONAL"
    return "MASTER"


STRATEGY = {
    "REFERENCE": "Carga completa + reconciliación campo a campo; congelación de cambios durante el corte",
    "MASTER": "Carga inicial masiva + CDC de puesta al día + reconciliación; corte tras drenar maker-checker",
    "TRANSACTIONAL": "Carga histórica por lotes + CDC hasta el corte + reconciliación con sumas de control monetarias",
    "HISTORY": "No se migra como dato operativo: se archiva en sólo lectura (retención normativa) en W8",
    "TRANSIENT": "No se migra: se drena (vacía) antes del corte y se regenera en TO-BE",
    "TENANT_REGISTRY": "Registro de tenants compartido: TO-BE lo lee del AS-IS por CDC desde W0; maestro en TO-BE en W8",
}


def table_wave(t, owner):
    if owner == "DOM-T04":
        return T04_TABLE_WAVE.get(t, "W8")
    if owner == "DOM-T03":
        return T03_TABLE_WAVE.get(t, "W5")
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
            rev_until = "W8"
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
T04_PATH_WAVE = {"/v1/codes": "W3", "/v1/configurations": "W3", "/v1/externalservice": "W3", "/v1/businessdate": "W5"}
AGGREGATED = {"/v1/makercheckers": "Bandeja de checker agregada AS-IS + TO-BE (W1-W7)", "/v1/audits": "Auditoría agregada AS-IS + TO-BE (W1-W7)",
              "/v2/audits": "Auditoría agregada AS-IS + TO-BE (W1-W7)", "/v1/search": "Búsqueda agregada por sistema de registro (W4-W7)",
              "/v1/jobs": "Lista de jobs agregada de ambos planificadores (W5-W7)", "/v1/scheduler": "Estado de ambos planificadores (W5-W7)"}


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
                w = T04_PATH_WAVE.get(pre) if dom == "DOM-T04" else None
                if not w:
                    caps = {r["capability"] for r in OWN if r["requirement_id"] in set(x.get("requirements", []))}
                    ws = [CAP_WAVE.get((dom, c)) for c in caps if CAP_WAVE.get((dom, c))]
                    w = ws[0] if ws else DOMAIN_WAVE[dom]
                agg = AGGREGATED.get(pre, "")
                key = "tenant + método + ruta"
                if dom == "DOM-F03" and pre in ("/v1/loans", "/v1/working-capital-loans"):
                    key = "tenant + método + ruta + id de préstamo (registro de propiedad, W7A)"
                n += 1
                rows.append(dict(route_id=f"ROUTE-{n:04d}", method=m.upper(), path=path, operation_id=op.get("operationId", ""),
                                 as_is_application=x.get("application", ""), as_is_class=x.get("class", ""), target_domain=dom, cutover_wave=w,
                                 before="AS-IS", during_observation=("AGREGADO" if agg else ("SHADOW (lectura espejada)" if m.lower() == "get" else "AS-IS con verificación en TO-BE")),
                                 after=("AGREGADO hasta W8; TO-BE en W8" if agg else "TO-BE"), routing_key=key, aggregation=agg,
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
    "EXT-RDBMS": ("W0-W8", "BD por tenant AS-IS de origen del CDC; BD TO-BE por dominio/esquema. Validar motor por tenant (SQL específico de motor)."),
    "EXT-OAUTH2-IDP": ("W1", "IdP común para AS-IS (perfil OAuth2) y TO-BE desde W1."),
    "EXT-WEB-APP": ("W0-W8", "La web-app (repo externo) apunta al gateway: el enrutamiento es transparente si los contratos REST se mantienen."),
    "EXT-S3": ("W1", "Mismo bucket o copia verificada por checksum; DOM-F12 maestro desde W1."),
    "EXT-LOCALSTACK": ("W0", "Sólo pruebas: emulación S3 en entornos de integración."),
    "EXT-KAFKA": ("W0/W2", "Bus TO-BE desde W0; consumidores externos conmutados en W2; outbox AS-IS puenteado hasta W8."),
    "EXT-ACTIVEMQ": ("W0/W2", "Igual que Kafka para despliegues con JMS; armonizar versión del broker (finding TEC)."),
    "EXT-SMTP": ("W2", "Envíos desde TO-BE en W2; AS-IS en modo 'no enviar' durante el paralelo."),
    "EXT-SMS-GATEWAY": ("W2", "Campañas y 2FA por SMS desde TO-BE; un único emisor por tenant."),
    "EXT-FCM": ("W2", "Notificaciones push desde TO-BE."),
    "EXT-TWILIO": ("W2", "Hook SMS desde TO-BE."),
    "EXT-PENTAHO": ("W2", "Informes Pentaho contra el modelo de lectura TO-BE con forma legacy."),
    "EXT-OTEL": ("W0", "Trazas correlacionadas extremo a extremo gateway -> AS-IS/TO-BE."),
    "EXT-QUARTZ-STORE": ("W5", "Planificador TO-BE maestro en W5; Quartz AS-IS limitado a los jobs no migrados."),
    "EXT-WEBHOOK-TARGETS": ("W2", "Destinos de webhooks reciben desde TO-BE; mismo payload."),
    "EXT-THITSAWORKS": ("W7A", "Buró de crédito invocado desde TO-BE con la originación."),
    "EXT-INTEROP-SWITCH": ("W6", "El switch de interoperabilidad conmuta a TO-BE con DOM-F06."),
}


def build_externals():
    return [dict(system_id=k, name=EXT_NAMES.get(k, k), switch_wave=v[0], approach=v[1]) for k, v in EXT_PLAN.items()]


# ---------------------------------------------------------------- jobs y COB
JOB_WAVE = {"INCREASE_BUSINESS_DATE_BY_1_DAY": "W5", "INCREASE_COB_DATE_BY_1_DAY": "W5", "JOURNAL_ENTRY_AGGREGATION": "W5", "RETAINED_EARNING": "W5",
            "LOAN_COB": "W7", "WORKING_CAPITAL_LOAN_COB_JOB": "W7", "UPDATE_NPA": "W7", "EXECUTE_DIRTY_JOBS": "W7",
            "SEND_ASYNCHRONOUS_EVENTS": "W8", "PURGE_EXTERNAL_EVENTS": "W8", "PURGE_PROCESSED_COMMANDS": "W8"}


def build_jobs(reqs):
    rows = []
    for f in sorted(glob.glob(str(A / "APP-*" / "batch-catalogue.json"))):
        b = json.load(open(f))
        a = b["application_id"]
        md = app_main_domain(a, reqs)
        for j in b.get("jobs", []):
            w = JOB_WAVE.get(j["enum"]) or DOMAIN_WAVE.get(md, "W8")
            note = "Equivalente TO-BE activo desde W2 para eventos TO-BE; el AS-IS mantiene su outbox hasta W8" if j["enum"] in ("SEND_ASYNCHRONOUS_EVENTS", "PURGE_EXTERNAL_EVENTS") else ""
            rows.append(dict(kind="JOB", name=j["enum"], display_name=j.get("display_name", ""), as_is_application=a, target_domain=md, transfer_wave=w,
                             rule="Por tenant, se desactiva en AS-IS y se activa en TO-BE en el mismo cambio controlado (nunca doble ejecución)", note=note,
                             evidence=f"{j['file']}:{j['line']}"))
        for s in b.get("cob_steps", []):
            w = "W7" if a in ("APP-006", "APP-008", "APP-021") else DOMAIN_WAVE.get(md, "W8")
            rows.append(dict(kind="COB_STEP", name=s["enum"], display_name=s.get("name", ""), as_is_application=a, target_domain=("DOM-F09" if a == "APP-021" else md),
                             transfer_wave=w, rule="Se ejecuta dentro del COB del sistema de registro del contrato; equivalencia paso a paso probada en paralelo",
                             note="", evidence=f"{s['file']}:{s['line']}"))
    return rows


# ---------------------------------------------------------------- flujos transaccionales cruzados (sagas)
SAGAS = [
    ("SAGA-01", "Contabilización de transacciones de préstamo en el mayor", "DOM-F03", "DOM-F07", "W5", "W7",
     "Asiento generado por el préstamo AS-IS en la misma transacción BD; CDC lo ingiere en el mayor TO-BE con id de origen.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/loanaccount/service/LoanJournalEntryPosterImpl.java", 90),
    ("SAGA-02", "Contabilización de transacciones de ahorro en el mayor", "DOM-F04", "DOM-F07", "W5", "W6",
     "Igual que SAGA-01 hasta que el ahorro migra; después, evento de contabilización TO-BE nativo.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/savings/domain/SavingsAccountDomainServiceJpa.java", 306),
    ("SAGA-03", "Contabilización de operaciones de acciones", "DOM-F05", "DOM-F07", "W5", "W5",
     "Ambos migran juntos: contabilización nativa TO-BE.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/shareaccounts/service/ShareAccountWritePlatformServiceJpaRepositoryImpl.java", 92),
    ("SAGA-04", "Transferencia ahorro -> repago de préstamo", "DOM-F06", "DOM-F03", "W6", "W7",
     "Saga TO-BE: retención en ahorro -> repago AS-IS por ACL con clave de idempotencia -> confirmación; compensación: liberar retención.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/account/service/AccountTransfersWritePlatformServiceImpl.java", 188),
    ("SAGA-05", "Transferencia entre cuentas de ahorro", "DOM-F06", "DOM-F04", "W6", "W6",
     "Ambos migran juntos: transacción local TO-BE.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/account/service/AccountTransfersWritePlatformServiceImpl.java", 154),
    ("SAGA-06", "Ejecución de instrucciones permanentes", "DOM-F06", "DOM-F03", "W6", "W7",
     "Como SAGA-04 cuando el destino es un préstamo AS-IS.",
     "fineract-account-transfer/src/main/java/org/apache/fineract/portfolio/account/service/StandingInstructionExecutionServiceImpl.java", 61),
    ("SAGA-07", "Transferencia de intereses a ahorro (job)", "DOM-F04", "DOM-F04", "W6", "W6",
     "Job movido con el ahorro.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/savings/jobs/transferinteresttosavings/TransferInterestToSavingsTasklet.java", 50),
    ("SAGA-08", "Desembolso de préstamo a cuenta de ahorro", "DOM-F03", "DOM-F04", "W6", "W7",
     "AS-IS desembolsa e invoca depósito TO-BE por ACL; si el depósito falla, se revierte el desembolso (compensación) antes de confirmar.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/loanaccount/api/LoanTransactionsApiResource.java", 684),
    ("SAGA-09", "Retención de fondos de garantes sobre ahorro", "DOM-F03", "DOM-F04", "W6", "W7",
     "Retenciones existentes migradas con el ahorro; nuevas retenciones solicitadas por AS-IS a TO-BE por ACL.",
     "fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/guarantor/service/GuarantorDomainServiceImpl.java", 169),
    ("SAGA-10", "Transferencia de clientes entre grupos/oficinas con sus préstamos", "DOM-F01", "DOM-F03", "W4", "W7",
     "TO-BE mueve el cliente y ordena por ACL la actualización de oficina/grupo/oficial en los préstamos AS-IS; compensación: revertir el cliente.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/transfer/service/TransferWritePlatformServiceJpaRepositoryImpl.java", 208),
    ("SAGA-11", "Interoperabilidad: depósitos/retiradas desde switch", "DOM-F06", "DOM-F04", "W6", "W6",
     "Ambos migran juntos.",
     "fineract-provider/src/main/java/org/apache/fineract/interoperation/service/InteropServiceImpl.java", 448),
    ("SAGA-12", "Transferencia de préstamos a inversores en COB y su contabilización", "DOM-F09", "DOM-F07", "W5", "W7",
     "Paso COB AS-IS contabiliza en legacy (CDC al mayor TO-BE) hasta W7C.",
     "fineract-investor/src/main/java/org/apache/fineract/investor/cob/loan/LoanAccountOwnerTransferBusinessStep.java", 155),
    ("SAGA-13", "Abono de dividendos de acciones en ahorro", "DOM-F05", "DOM-F04", "W5", "W6",
     "TO-BE calcula dividendos y abona en ahorro AS-IS por ACL con idempotencia; reconciliación del ciclo.",
     "fineract-provider/src/main/java/org/apache/fineract/portfolio/shareaccounts/service/ShareAccountSchedularServiceImpl.java", 45),
]


def build_sagas():
    rows = []
    for sid, name, src, dst, frm, to, how, f, ln in SAGAS:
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
        ("RSK-02", "W3-W7", "FKs entre tablas de distintas aplicaciones rompen al mover el sistema de registro", "Integridad referencial entre tablas de distintas aplicaciones",
         "ALTA", "ALTA", "Preservación de IDs + sincronización inversa a tablas legacy hasta la decomisión de los consumidores (ADR-004).", "Rollback de rutas; la réplica legacy está completa."),
        ("RSK-03", "W0-W8", "Unidad de despliegue única: no se puede apagar una aplicación AS-IS de forma independiente", "Unidad de despliegue única para 24 aplicaciones lógicas",
         "ALTA", "MEDIA", "Decomisión funcional (sin rutas ni escrituras ni jobs) por oleada; retirada física sólo en W8.", "N/A"),
        ("RSK-04", "W5-W7", "Doble ejecución de jobs/COB sobre el mismo contrato", "", "MEDIA", "ALTA",
         "Regla 'un único sistema por tenant y job'; conmutación atómica; alarmas de ejecución duplicada.", "Detener ambos planificadores; reconciliar; reprocesar en el sistema de registro."),
        ("RSK-05", "W6-W7", "Pérdida de atomicidad en movimientos ahorro <-> préstamo entre sistemas", "", "MEDIA", "ALTA",
         "Sagas SAGA-04/06/08/09 con idempotencia, compensación y reconciliación diaria.", "Compensación manual guiada por el informe de sagas pendientes."),
        ("RSK-06", "W5", "Diferencias contables entre el mayor AS-IS y TO-BE", "", "MEDIA", "ALTA",
         "Dos cierres mensuales en paralelo con tolerancia 0 antes del corte; corte tras cierre de periodo.", "Mantener AS-IS como mayor oficial y repetir el paralelo."),
        ("RSK-07", "W7", "Diferencias de cálculo en calendarios, intereses y morosidad de préstamos", "", "MEDIA", "ALTA",
         "Golden master con cartera real anonimizada; equivalencia COB paso a paso; corte por tenant.", "No conmutar el tenant; corregir y repetir."),
        ("RSK-08", "W0", "NFR, volumetría y SLA desconocidos (UNKNOWN en el descubrimiento)", "", "ALTA", "MEDIA",
         "Medir la línea base en producción AS-IS en W0 y usarla como umbral de no regresión.", "Escalado de la plataforma TO-BE antes de cada corte."),
        ("RSK-09", "W2", "Informes SQL (stretchy_report) y datatables de usuario acoplados al esquema legacy", "", "ALTA", "MEDIA",
         "Modelo de lectura con forma legacy hasta W8; inventario por tenant de x_registered_table; reescritura progresiva.", "Ejecutar el informe en AS-IS (sólo lectura) mientras exista."),
        ("RSK-10", "W0", "SQL por concatenación de cadenas y dependencias con avisos publicados", "Construcción de SQL por concatenación de cadenas",
         "MEDIA", "MEDIA", "No portar el patrón a TO-BE; consultas parametrizadas; SCA en CI; actualizar dependencias con aviso.", "Bloquear la oleada si SAST/SCA detecta regresión."),
        ("RSK-11", "W1", "Migración de credenciales y 2FA al IdP", "Autenticación Basic habilitada por defecto", "MEDIA", "MEDIA",
         "Decidir hash compatible o re-enrolamiento; comunicación previa; ventana de doble validación.", "Mantener autenticación AS-IS para el anillo afectado."),
        ("RSK-12", "W0-W7", "Requisitos PENDING_APPROVAL (1.138) sin decisión bloquean el diseño de DOM-F08 y DOM-T04", "", "ALTA", "MEDIA",
         "Triaje en W0 con dueño de negocio; la oleada no entra sin decisión.", "Mantener el comportamiento AS-IS (PRESERVED) por defecto."),
        ("RSK-13", "W2-W8", "Eventos perdidos o duplicados en el puente outbox AS-IS -> bus TO-BE", "Eventos externos con esquemas Avro pero sin especificación A",
         "MEDIA", "ALTA", "Idempotencia por id de evento; reconciliación de recuentos por tipo; AsyncAPI publicada.", "Reprocesar desde el outbox AS-IS (no purgar hasta conciliar)."),
        ("RSK-14", "W0-W8", "SQL y DDL específicos de motor y procedimiento almacenado en Liquibase", "SQL y DDL específicos de motor", "MEDIA", "MEDIA",
         "Pruebas de migración por motor real de cada tenant.", "Excluir el tenant del anillo hasta validar."),
        ("RSK-15", "W0-W8", "Extensiones custom acopladas a paquetes internos del core", "Extensiones custom acopladas a paquetes internos del core", "BAJA", "MEDIA",
         "Inventario de extensiones reales del banco; reimplementación sobre contratos TO-BE.", "Mantener la extensión en AS-IS hasta W8."),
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
    ("TST-01", "Unitarias", "Lógica de dominio TO-BE", "W0-W7", "Equipo de dominio", "Cobertura de reglas BR/VAL de la oleada"),
    ("TST-02", "Componente", "Servicio de dominio con dependencias simuladas", "W0-W7", "Equipo de dominio", "Todas las reglas y errores de la oleada"),
    ("TST-03", "Contrato API (OpenAPI)", "Compatibilidad de los endpoints heredados", "W1-W7", "Equipo de dominio + QA", "100 % de rutas de la oleada"),
    ("TST-04", "Contrato de eventos (AsyncAPI/Avro)", "Compatibilidad hacia atrás de los 196 eventos", "W2-W7", "Integración", "100 % de eventos del dominio"),
    ("TST-05", "Integración de convivencia", "Gateway, ACL, CDC, sincronización inversa, puente de eventos", "W0-W8", "Plataforma", "Sin pérdida/duplicado; latencias en umbral"),
    ("TST-06", "Extremo a extremo (E2E)", "Procesos de negocio completos cruzando AS-IS y TO-BE", "W1-W7", "QA", "Procesos de la oleada + procesos cruzados"),
    ("TST-07", "Regresión AS-IS", "Suite AS-IS (226 features, tests de integración) contra el gateway", "W0-W7", "QA", "0 regresiones en lo que sigue en AS-IS"),
    ("TST-08", "Ejecución en paralelo", "Comparador de respuestas, eventos, saldos y asientos", "W1-W7", "QA + negocio", "0 diferencias no explicadas en la ventana"),
    ("TST-09", "Reconciliación de datos", "Recuentos, checksums, sumas monetarias, invariantes", "W1-W8", "Datos", "0 diferencias"),
    ("TST-10", "Ensayos de migración (mock)", "Mock 1 subconjunto, mock 2 copia completa anonimizada, mock 3 ensayo cronometrado", "W1-W7", "Datos + operaciones", "3 ensayos superados; tiempos dentro de la ventana"),
    ("TST-11", "Ensayo de cutover y rollback", "Ejecución completa del runbook y su vuelta atrás", "W1-W7", "Operaciones", "Rollback ensayado y medido"),
    ("TST-12", "Rendimiento y carga", "Picos, COB, cierres, carga masiva", "W0-W7", "Rendimiento", "No regresión frente a la línea base W0"),
    ("TST-13", "Resiliencia y caos", "Caídas de CDC, bus, gateway, BD; particiones de red", "W0-W7", "Plataforma", "Recuperación sin pérdida"),
    ("TST-14", "Seguridad", "SAST, SCA, DAST, pentest, matriz de autorización, modelo SECURITY.md", "W0-W8", "Seguridad", "Sin hallazgos críticos/altos abiertos"),
    ("TST-15", "Batch y COB", "Equivalencia de jobs y pasos COB; catch-up; fecha de negocio", "W2-W7", "QA + operaciones", "Mismos efectos y eventos"),
    ("TST-16", "Multi-tenant", "Aislamiento y enrutamiento por tenant; anillos", "W0-W7", "Plataforma", "Sin fuga entre tenants"),
    ("TST-17", "Aceptación de usuario (UAT)", "Escenarios de negocio por rol", "W1-W7", "Negocio", "Firma de negocio"),
    ("TST-18", "Aceptación operativa (OAT)", "Monitorización, alertas, backups, procedimientos", "W0-W8", "Operaciones", "Runbooks ensayados"),
    ("TST-19", "Recuperación ante desastre", "RPO/RTO de AS-IS + TO-BE en convivencia", "W0, W5, W8", "Operaciones", "RPO/RTO acordados (hoy UNKNOWN)"),
    ("TST-20", "Archivo e histórico", "Acceso a auditoría e históricos tras la decomisión", "W8", "Cumplimiento", "Consultas regulatorias disponibles"),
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
    model = dict(generated=GEN_DATE, commit=COMMIT, status="PROPOSED", waves=WAVES, domain_wave=DOMAIN_WAVE,
                 capability_overrides=[dict(domain=k[0], capability=k[1], wave=v) for k, v in CAP_WAVE.items()],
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
