"""Shared constants and helpers for the Apache Fineract AS-IS / TO-BE assessment generator."""
import csv
import datetime
import json
import re
from pathlib import Path

GEN = Path(__file__).resolve().parent
ROOT = GEN.parents[1]
ASIS = ROOT / "findings as-is_fineract"
TOBE = ROOT / "dominios to-be_fineract"
SRC = Path.home() / "repos" / "fineract"
WORK = Path.home() / "work" / "fa"
WORK.mkdir(parents=True, exist_ok=True)

MAIN_REPO_URL = "https://github.com/apache/fineract"
RESULTS_REPO_URL = "https://github.com/dcarrancioq/Demo-kutxabank"
LOGICAL_REPO = "apache/fineract"
COMMIT = "0c1124ac75b8a143edb24fcbcd1ab6c97e1e8fca"
BRANCH = "develop"
COMMIT_DATE = "2026-12-07T11:01:22Z"
TODAY = datetime.date.today().isoformat()
BIAN_URL = "https://bian.org/servicelandscape-12-0-0/"
BIAN_VERSION = "BIAN Service Landscape 12.0.0"


def permalink(path, a=None, b=None):
    url = f"{MAIN_REPO_URL}/blob/{COMMIT}/{path}"
    if a:
        url += f"#L{a}" + (f"-L{b}" if b and b != a else "")
    return url


# ---------------------------------------------------------------------------
# Logical application catalogue (boundaries reconstructed from Gradle modules,
# Java packages, Spring starters, Liquibase module changelogs and SECURITY.md).
# ---------------------------------------------------------------------------
APPS = [
    # id, slug, name, layer, type, description
    ("APP-001", "Plataforma-Nucleo-MultiTenant", "Plataforma núcleo, configuración y multi-tenancy", "Plataforma tecnológica",
     "PLATFORM_RUNTIME", "Arranque Spring Boot, infraestructura común, multi-tenancy, fecha de negocio, configuración global, códigos, formatos de número de cuenta, plantillas, caché y empaquetado JAR/WAR/Docker/Kubernetes."),
    ("APP-002", "Seguridad-Usuarios-Acceso", "Seguridad, usuarios y control de acceso", "Seguridad e identidad",
     "BUSINESS_APPLICATION", "Autenticación (Basic, OAuth2, 2FA), usuarios, roles, permisos, política de contraseñas y control de acceso a datos por oficina."),
    ("APP-003", "Comandos-Auditoria-BatchAPI", "Procesamiento de comandos, maker-checker, auditoría y Batch API", "Plataforma tecnológica",
     "PLATFORM_SERVICE", "Pipeline de comandos legacy (CommandWrapper/@CommandType) y tipado (CommandDispatcher), maker-checker, auditoría de comandos, idempotencia y API Batch transaccional."),
    ("APP-004", "Organizacion-Oficinas-Cajas", "Organización: oficinas, personal, cajas, festivos y divisas", "Canales y red comercial",
     "BUSINESS_APPLICATION", "Jerarquía de oficinas, personal, cajeros/tellers, festivos, días laborables y monedas."),
    ("APP-005", "Clientes-Grupos-Centros", "Clientes, grupos, centros y reuniones", "Clientes",
     "BUSINESS_APPLICATION", "Alta y ciclo de vida de clientes, grupos y centros, direcciones, identificadores, notas, calendarios/reuniones, hojas de cobro y búsqueda."),
    ("APP-006", "Prestamos", "Préstamos (cartera crediticia)", "Préstamos y riesgo",
     "BUSINESS_APPLICATION", "Productos y cuentas de préstamo, calendario de amortización (acumulativo y progresivo), desembolsos, reembolsos, cargos, reestructuraciones, morosidad, garantías y avalistas, COB de préstamos."),
    ("APP-007", "Originacion-Prestamos", "Originación de préstamos", "Préstamos y riesgo",
     "BUSINESS_APPLICATION", "Módulo fineract-loan-origination: originadores y su vinculación con préstamos."),
    ("APP-008", "Prestamos-Capital-Circulante", "Préstamos de capital circulante (Working Capital Loan)", "Préstamos y riesgo",
     "BUSINESS_APPLICATION", "Productos y cuentas Working Capital Loan, incumplimientos (breach/near-breach), calendario y COB específico."),
    ("APP-009", "Ahorro-Depositos", "Ahorro y depósitos", "Cuentas y depósitos",
     "BUSINESS_APPLICATION", "Cuentas de ahorro, depósitos a plazo fijo y recurrentes, tablas de tipos de interés, retenciones, bloqueos, inactividad y COB de ahorro."),
    ("APP-010", "Capital-Social-Acciones", "Capital social (acciones)", "Cuentas y depósitos",
     "BUSINESS_APPLICATION", "Productos y cuentas de acciones, compras/redenciones y dividendos."),
    ("APP-011", "Contabilidad-Provisiones", "Contabilidad general, cierres y provisiones", "Finanzas y contabilidad",
     "BUSINESS_APPLICATION", "Plan de cuentas, asientos, reglas contables, mapeo producto-cuenta, cierres, devengos, balance de comprobación, resultados retenidos y provisiones por pérdidas."),
    ("APP-012", "Transferencias-Instrucciones", "Transferencias entre cuentas e instrucciones permanentes", "Pagos y transferencias",
     "BUSINESS_APPLICATION", "Transferencias internas entre cuentas, instrucciones permanentes, transferencias de clientes entre oficinas y asociaciones de cuentas."),
    ("APP-013", "Parametrizacion-Producto", "Parametrización financiera: cargos, impuestos, tipos, fondos y medios de pago", "Productos",
     "BUSINESS_APPLICATION", "Definición de cargos/comisiones, impuestos, tipos (rates), tipos flotantes, fondos, tipos y detalles de pago."),
    ("APP-014", "COB-Planificacion-Jobs", "Close-of-Business (COB) y planificación de jobs", "Operaciones batch",
     "PLATFORM_SERVICE", "Framework COB con Spring Batch (particionado local/remoto), pasos de negocio configurables, bloqueo de cuentas y planificador de jobs Quartz/Spring."),
    ("APP-015", "Eventos-Negocio-Externos", "Eventos de negocio internos y externos", "Integración",
     "PLATFORM_SERVICE", "Publicación de eventos de negocio (Avro) vía Kafka/JMS, outbox de eventos externos y configuración de eventos."),
    ("APP-016", "Webhooks", "Webhooks (hooks)", "Integración",
     "BUSINESS_APPLICATION", "Registro de hooks y entrega HTTP (Web, SMS bridge, Twilio) tras comandos."),
    ("APP-017", "Comunicaciones-Notificaciones", "Comunicaciones: campañas SMS/email, notificaciones y push", "Canales y red comercial",
     "BUSINESS_APPLICATION", "Campañas SMS/email, envío a SMS gateway, notificaciones internas y push (GCM/FCM)."),
    ("APP-018", "Informes-Consultas", "Informes, consultas ad-hoc y tablas de datos", "Información y reporting",
     "BUSINESS_APPLICATION", "Informes stretchy/Pentaho, consultas ad-hoc, datatables extensibles, entity-datatable checks y envío programado de informes."),
    ("APP-019", "Gestion-Documental", "Gestión documental e imágenes", "Información y reporting",
     "BUSINESS_APPLICATION", "Documentos e imágenes de entidades con almacenamiento en fichero o Amazon S3."),
    ("APP-020", "Carga-Masiva", "Carga masiva (bulk import)", "Operaciones batch",
     "BUSINESS_APPLICATION", "Plantillas y procesamiento de importación masiva de entidades mediante hojas Excel."),
    ("APP-021", "Inversores-Activos-Externos", "Propietarios externos de activos (inversores)", "Préstamos y riesgo",
     "BUSINESS_APPLICATION", "Venta/recompra de préstamos a propietarios externos, transferencias de activos y contabilidad asociada."),
    ("APP-022", "Buro-Credito", "Integración con buró de crédito", "Préstamos y riesgo",
     "BUSINESS_APPLICATION", "Configuración de burós de crédito y obtención/almacenamiento de informes de crédito."),
    ("APP-023", "Interoperabilidad", "Interoperabilidad de pagos", "Pagos y transferencias",
     "BUSINESS_APPLICATION", "API de interoperabilidad (cuentas, cuotas, transferencias, identificadores) para switches de pago externos."),
    ("APP-024", "Encuestas-SPM", "Encuestas y medición de desempeño social (SPM)", "Clientes",
     "BUSINESS_APPLICATION", "Encuestas SPM, escalas de puntuación y encuestas basadas en datatables."),
    ("APP-025", "SDK-Cliente", "SDK cliente Fineract (Retrofit/Feign)", "Integración",
     "LIBRARY", "Clientes Java generados/derivados de OpenAPI para consumir la API de Fineract."),
    ("APP-026", "Extension-Personalizada-Ejemplo", "Extensiones personalizadas de ejemplo (custom/acme)", "Plataforma tecnológica",
     "SAMPLE_EXTENSION", "Módulos de ejemplo que demuestran la sustitución de servicios y pasos COB mediante Spring."),
    ("APP-027", "Construccion-Entrega-Calidad", "Cadena de construcción, pruebas y entrega", "DevSecOps",
     "BUILD_TOOLING", "Gradle/buildSrc, pipelines GitHub Actions, pruebas de integración/E2E/Cucumber, documentación Asciidoc y publicación Docker."),
]
APP_BY_ID = {a[0]: a for a in APPS}


def app_folder(app_id):
    a = APP_BY_ID[app_id]
    return f"{a[0]}-{a[1]}"


# Package (after org/apache/fineract/) prefix -> app. Longest prefix wins.
PKG_RULES = {
    "accounting": "APP-011", "organisation/provisioning": "APP-011",
    "adhocquery": "APP-018", "infrastructure/dataqueries": "APP-018", "infrastructure/report": "APP-018",
    "infrastructure/reportmailingjob": "APP-018",
    "batch": "APP-003", "commands": "APP-003", "command": "APP-003",
    "client": "APP-025",
    "cob/loan": "APP-006", "cob/savings": "APP-009", "cob/workingcapitalloan": "APP-008", "cob": "APP-014",
    "infrastructure/jobs": "APP-014", "infrastructure/springbatch": "APP-014",
    "core/exceptionmapper": "APP-001", "infrastructure": "APP-001", "ServerApplication.java": "APP-001",
    "infrastructure/core": "APP-001", "infrastructure/cache": "APP-001", "infrastructure/businessdate": "APP-001",
    "infrastructure/configuration": "APP-001", "infrastructure/codes": "APP-001", "infrastructure/accountnumberformat": "APP-001",
    "infrastructure/entityaccess": "APP-001", "infrastructure/instancemode": "APP-001", "infrastructure/openapi": "APP-001",
    "infrastructure/s3": "APP-019", "template": "APP-001", "util": "APP-001", "validation": "APP-001", "querydsl": "APP-001",
    "avro": "APP-015", "test": "APP-027",
    "infrastructure/bulkimport": "APP-020", "infrastructure/campaigns": "APP-017", "infrastructure/sms": "APP-017",
    "infrastructure/gcm": "APP-017", "notification": "APP-017",
    "infrastructure/contentstore": "APP-019", "infrastructure/documentmanagement": "APP-019",
    "infrastructure/creditbureau": "APP-022", "infrastructure/event": "APP-015", "infrastructure/hooks": "APP-016",
    "infrastructure/security": "APP-002", "useradministration": "APP-002", "infrastructure/survey": "APP-024", "spm": "APP-024",
    "interoperation": "APP-023", "investor": "APP-021",
    "organisation": "APP-004",
    "portfolio": "APP-005", "portfolio/client": "APP-005", "portfolio/group": "APP-005", "portfolio/address": "APP-005",
    "portfolio/note": "APP-005", "portfolio/search": "APP-005", "portfolio/collectionsheet": "APP-005", "portfolio/meeting": "APP-005",
    "portfolio/calendar": "APP-005", "portfolio/common": "APP-005", "portfolio/util": "APP-005", "portfolio/configuration": "APP-005",
    "portfolio/accountdetails": "APP-005",
    "portfolio/loanaccount": "APP-006", "portfolio/loanproduct": "APP-006", "portfolio/repaymentwithpostdatedchecks": "APP-006",
    "portfolio/interestpauses": "APP-006", "portfolio/delinquency": "APP-006", "portfolio/collateral": "APP-006",
    "portfolio/collateralmanagement": "APP-006", "portfolio/floatingrates": "APP-013",
    "portfolio/loanorigination": "APP-007",
    "portfolio/workingcapitalloan": "APP-008", "portfolio/workingcapitalloanbreach": "APP-008",
    "portfolio/workingcapitalloannearbreach": "APP-008", "portfolio/workingcapitalloanproduct": "APP-008",
    "portfolio/savings": "APP-009", "portfolio/interestratechart": "APP-009",
    "portfolio/shareaccounts": "APP-010", "portfolio/shareproducts": "APP-010", "portfolio/accounts": "APP-010",
    "portfolio/account": "APP-012", "portfolio/transfer": "APP-012",
    "portfolio/charge": "APP-013", "portfolio/tax": "APP-013", "portfolio/rate": "APP-013", "portfolio/fund": "APP-013",
    "portfolio/paymenttype": "APP-013", "portfolio/paymentdetail": "APP-013", "portfolio/products": "APP-013",
}

# Top-level directory -> app for non-Java or non-package files.
DIR_RULES = {
    "fineract-provider": "APP-001", "fineract-core": "APP-001", "fineract-war": "APP-001", "fineract-validation": "APP-001",
    "fineract-querydsl": "APP-001", "fineract-querydsl-gradle-plugin": "APP-027", "fineract-db": "APP-001", "kubernetes": "APP-001",
    "fineract-security": "APP-002", "twofactor-tests": "APP-027", "oauth2-tests": "APP-027", "oauth2-twofactor-tests": "APP-027",
    "fineract-command": "APP-003", "fineract-command-jdbc": "APP-003", "fineract-command-audit": "APP-003", "fineract-command-async": "APP-003",
    "fineract-command-disruptor": "APP-003", "fineract-command-idempotency": "APP-003", "fineract-command-test": "APP-003",
    "fineract-branch": "APP-004", "fineract-loan": "APP-006", "fineract-progressive-loan": "APP-006",
    "fineract-progressive-loan-embeddable-schedule-generator": "APP-006", "fineract-loan-origination": "APP-007",
    "fineract-working-capital-loan": "APP-008", "fineract-savings": "APP-009", "fineract-shares": "APP-010",
    "fineract-accounting": "APP-011", "fineract-account-transfer": "APP-012", "fineract-charge": "APP-013", "fineract-tax": "APP-013",
    "fineract-rates": "APP-013", "fineract-fund": "APP-013", "fineract-cob": "APP-014", "fineract-avro-schemas": "APP-015",
    "fineract-report": "APP-018", "fineract-document": "APP-019", "fineract-investor": "APP-021", "fineract-client": "APP-025",
    "fineract-client-feign": "APP-025", "custom": "APP-026", "integration-tests": "APP-027", "fineract-e2e-tests-core": "APP-027",
    "fineract-e2e-tests-runner": "APP-027", "fineract-doc": "APP-027", "buildSrc": "APP-027", ".github": "APP-027", "config": "APP-027",
    "gradle": "APP-027", "scripts": "APP-027", "tools": "APP-027", "fineract-testcontainers-support": "APP-027", ".agents": "APP-027",
    ".claude": "APP-027",
}


def app_for_path(path):
    """Return (app_id, rule) for a repository-relative path."""
    m = re.search(r"org/apache/fineract/(.+)$", path)
    top = path.split("/")[0]
    if m and path.endswith(".java") and top not in ("custom", "integration-tests", "fineract-e2e-tests-core", "fineract-e2e-tests-runner",
                                                   "twofactor-tests", "oauth2-tests", "oauth2-twofactor-tests"):
        rel = m.group(1)
        best = None
        for pre, app in PKG_RULES.items():
            if rel == pre or rel.startswith(pre + "/"):
                if best is None or len(pre) > len(best[0]):
                    best = (pre, app)
        if best:
            if "/src/test/" in path:
                return best[1], "package:" + best[0] + " (test)"
            return best[1], "package:" + best[0]
    if "/db/changelog/" in path:
        mm = re.search(r"/module/([a-z]+)/", path)
        if mm:
            mod = {"loan": "APP-006", "progressiveloan": "APP-006", "loanorigination": "APP-007", "workingcapitalloan": "APP-008",
                   "investor": "APP-021", "branch": "APP-004", "command": "APP-003", "accounting": "APP-011", "rates": "APP-013",
                   "charge": "APP-013"}.get(mm.group(1))
            if mod:
                return mod, "liquibase-module:" + mm.group(1)
    if top in DIR_RULES:
        return DIR_RULES[top], "dir:" + top
    return "APP-027" if top.startswith(".") or "/" not in path else "APP-001", "root-file"


TABLE_RULES = [  # prefix -> app (applied when no JPA entity maps the table)
    ("acc_", "APP-011"), ("m_provision", "APP-011"), ("m_loanproduct_provision", "APP-011"), ("gl_", "APP-011"),
    ("m_loan_origin", "APP-007"), ("m_wc_", "APP-008"), ("m_working_capital", "APP-008"),
    ("m_loan", "APP-006"), ("m_product_loan", "APP-006"), ("m_delinquency", "APP-006"), ("m_collateral", "APP-006"),
    ("m_client_collateral", "APP-006"), ("m_guarantor", "APP-006"), ("m_repayment_with_post_dated", "APP-006"),
    ("m_savings", "APP-009"), ("m_deposit", "APP-009"), ("m_interest_rate", "APP-009"), ("m_mandatory_savings", "APP-009"),
    ("m_share", "APP-010"), ("m_portfolio_account", "APP-012"), ("m_account_transfer", "APP-012"), ("m_client_transfer", "APP-012"),
    ("m_charge", "APP-013"), ("m_tax", "APP-013"), ("m_rate", "APP-013"), ("m_fund", "APP-013"), ("m_payment", "APP-013"),
    ("m_floating_rates", "APP-013"),
    ("m_client", "APP-005"), ("m_group", "APP-005"), ("m_address", "APP-005"), ("m_note", "APP-005"), ("m_calendar", "APP-005"),
    ("m_meeting", "APP-005"), ("m_family", "APP-005"),
    ("m_office", "APP-004"), ("m_staff", "APP-004"), ("m_teller", "APP-004"), ("m_cashier", "APP-004"), ("m_holiday", "APP-004"),
    ("m_working_days", "APP-004"), ("m_currency", "APP-004"), ("m_organisation_currency", "APP-004"),
    ("m_appuser", "APP-002"), ("m_role", "APP-002"), ("m_permission", "APP-002"), ("m_password", "APP-002"), ("twofactor", "APP-002"),
    ("oauth", "APP-002"), ("m_portfolio_command_source", "APP-003"), ("m_batch_", "APP-014"), ("batch_", "APP-014"), ("job", "APP-014"),
    ("scheduled_", "APP-014"), ("m_job", "APP-014"), ("m_external_event", "APP-015"), ("m_business_event", "APP-015"),
    ("m_external_asset", "APP-021"), ("m_hook", "APP-016"), ("sms_", "APP-017"), ("scheduled_email", "APP-017"),
    ("notification", "APP-017"), ("topic", "APP-017"), ("client_device", "APP-017"),
    ("stretchy_", "APP-018"), ("m_adhoc", "APP-018"), ("x_", "APP-018"), ("m_report_mailing", "APP-018"), ("m_entity_datatable", "APP-018"),
    ("m_document", "APP-019"), ("m_image", "APP-019"), ("m_import_document", "APP-020"), ("m_creditbureau", "APP-022"),
    ("m_creditreport", "APP-022"), ("m_survey", "APP-024"), ("ppi_", "APP-024"), ("m_command", "APP-003"), ("command_", "APP-003"),
]


def app_for_table(name):
    n = name.lower()
    best = None
    for pre, app in TABLE_RULES:
        if n.startswith(pre) and (best is None or len(pre) > len(best[0])):
            best = (pre, app)
    return (best[1], "table-prefix:" + best[0]) if best else ("APP-001", "default-platform")


SECRET_KEY_RE = re.compile(r"(password|passwd|secret|token|private[-_.]?key|api[-_.]?key|credential)", re.I)


def redact(key, value):
    if value is not None and str(value).strip().lower() in ("true", "false", "null", "", "0", "1"):
        return value
    if SECRET_KEY_RE.search(key or "") and value and not value.startswith("${"):
        return "***REDACTED***"
    if value and SECRET_KEY_RE.search(key or ""):
        # keep env var name, drop default value
        return re.sub(r":[^}]*}", ":***REDACTED***}", value)
    return value


def wjson(path, obj, indent=1):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)


def rjson(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def wjsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def wcsv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else ["empty"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})


def esc(s):
    return (str(s) if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
