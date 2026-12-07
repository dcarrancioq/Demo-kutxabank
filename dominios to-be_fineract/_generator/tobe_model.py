"""TO-BE domain model (BIAN-inspired) and atomic AS-IS → TO-BE mapping.

Domains group capabilities; they are NOT one-per-BIAN-Service-Domain nor one-per-application,
and do not imply a microservice, repository or deployment unit (master prompt §14).
All BIAN names below are checked against the official BIAN Service Landscape 12.0.0 export (bian_matrix.json).
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "findings as-is_fineract" / "_generator"))
from common import APPS, APP_BY_ID, TOBE, WORK, app_folder, rjson  # noqa: E402
import publish_asis as P  # noqa: E402

BIAN_VERSION = "BIAN Service Landscape 12.0.0"
BIAN_URL = "https://bian.org/servicelandscape-12-0-0/"
BIAN = {x["name"]: x for x in rjson(WORK / "bian_matrix.json")}

# id, slug, name, kind, purpose, primary apps, [(service domain, alignment, note)]
DOMAINS = [
    ("DOM-F01", "Parte-Cliente", "Gestión de Parte y Cliente", "BUSINESS",
     "Ciclo de vida de clientes, grupos y centros, direcciones, notas, identificadores, reuniones/asistencia y relaciones de familia.", ["APP-005"],
     [("Party Lifecycle Management", "FULL", "Alta, activación, cierre, rechazo, retirada y transferencia de clientes"),
      ("Customer Relationship Management", "PARTIAL", "Grupos, centros, staff asignado y notas; sin CRM comercial"),
      ("Party Reference Data Directory", "PARTIAL", "Datos de referencia de parte (direcciones, identificadores, familia)")]),
    ("DOM-F02", "Originacion-Riesgo-Credito", "Originación y Evaluación de Crédito", "BUSINESS",
     "Solicitudes y originadores de préstamo, consulta y registro de buró de crédito.", ["APP-007", "APP-022"],
     [("Customer Offer", "PARTIAL", "Originación de préstamos/originadores"), ("Underwriting", "PARTIAL", "Sin motor de scoring observado; aprobación manual"),
      ("Customer Credit Rating", "PARTIAL", "Informes de buró integrados (ThitsaWorks)"), ("Information Provider Operation", "PARTIAL", "Conectores a burós externos")]),
    ("DOM-F03", "Prestamos", "Cumplimiento de Préstamos", "BUSINESS",
     "Cuentas de préstamo y working capital: desembolso, amortización, reembolsos, reestructuración, garantías, morosidad, cobro y cierre.", ["APP-006", "APP-008"],
     [("Loan", "FULL", "Ciclo de vida completo de la cuenta de préstamo"), ("Consumer Loan", "PARTIAL", "Préstamos individuales/JLG"),
      ("Corporate Loan", "PARTIAL", "Working Capital Loan"), ("Collateral Allocation Management", "PARTIAL", "Garantías de préstamo"),
      ("Delinquent Account Handling", "FULL", "Buckets, rangos y acciones de morosidad"), ("Collections", "PARTIAL", "Hojas de cobro y cobros")]),
    ("DOM-F04", "Depositos-Ahorro", "Depósitos y Ahorro", "BUSINESS",
     "Cuentas de ahorro, depósitos a plazo fijo y recurrentes, intereses, retenciones, bloqueos, sobregiros.", ["APP-009"],
     [("Savings Account", "FULL", "Cuentas de ahorro"), ("Current Account", "PARTIAL", "Sobregiro sobre ahorro"),
      ("Term Deposit", "FULL", "Depósitos fijos y recurrentes"), ("Position Keeping", "PARTIAL", "Saldos y movimientos por cuenta")]),
    ("DOM-F05", "Capital-Social", "Capital Social de Socios", "BUSINESS",
     "Productos y cuentas de acciones (share accounts) de cooperativas.", ["APP-010"],
     [("Investment Account", "NO_DIRECT_EQUIVALENT", "Candidato más próximo; BIAN no define un Service Domain de capital social cooperativo")]),
    ("DOM-F06", "Pagos-Transferencias", "Pagos y Transferencias", "BUSINESS",
     "Transferencias entre cuentas, instrucciones permanentes, tipos y detalles de pago e interoperabilidad con switch de pagos.", ["APP-012", "APP-023"],
     [("Payment Order", "PARTIAL", "Transferencias internas"), ("Payment Execution", "PARTIAL", "Ejecución contable interna, sin rails SEPA/SWIFT"),
      ("Standing Order", "FULL", "Instrucciones permanentes"), ("Payment Initiation", "PARTIAL", "Interoperabilidad (Mojaloop-like)"),
      ("Financial Gateway", "PARTIAL", "Switch de interoperabilidad externo")]),
    ("DOM-F07", "Contabilidad", "Contabilidad Financiera", "BUSINESS",
     "Plan de cuentas, asientos, reglas, mapeos producto-cuenta, cierres, provisiones, devengos y resultados retenidos.", ["APP-011"],
     [("Financial Accounting", "FULL", "Contabilidad general y asientos"), ("Business Unit Accounting", "PARTIAL", "Contabilidad por oficina"),
      ("Financial Statements", "PARTIAL", "Balance de comprobación")]),
    ("DOM-F08", "Producto-Precios", "Catálogo de Productos y Precios", "BUSINESS",
     "Definición de productos (préstamo, ahorro, acciones, working capital), cargos, impuestos, tipos, tipos flotantes, fondos y formatos de cuenta.", ["APP-013"],
     [("Product Design", "PARTIAL", "Parámetros de producto"), ("Product Directory", "PARTIAL", "Catálogo consultable"),
      ("Product Deployment", "PARTIAL", "Activación de productos por fecha")]),
    ("DOM-F09", "Activos-Inversores", "Transferencia de Activos a Inversores", "BUSINESS",
     "Venta/recompra de préstamos a propietarios externos (external asset owners).", ["APP-021"],
     [("Asset Securitization", "PARTIAL", "Transferencia de propiedad de préstamos")]),
    ("DOM-F10", "Organizacion-Oficinas", "Estructura Organizativa y Oficinas", "BUSINESS",
     "Oficinas, personal, cajas/tellers y cajeros, festivos, días laborables y monedas de la organización.", ["APP-004"],
     [("Business Unit Management", "PARTIAL", "Jerarquía de oficinas"), ("Branch Location Management", "PARTIAL", "Oficinas"),
      ("Branch Currency Management", "PARTIAL", "Cajas y movimientos de efectivo"), ("Employee Assignment", "PARTIAL", "Personal y asignaciones")]),
    ("DOM-F11", "Comunicaciones", "Comunicaciones y Compromiso de Cliente", "BUSINESS",
     "Campañas SMS/email, notificaciones, push y encuestas/SPM.", ["APP-017", "APP-024"],
     [("Correspondence", "PARTIAL", "SMS/email/push"), ("Customer Campaign Management", "PARTIAL", "Campañas"),
      ("Customer Campaign Execution", "PARTIAL", "Envío programado"), ("Customer Surveys", "FULL", "Encuestas y SPM")]),
    ("DOM-F12", "Documental", "Gestión Documental", "BUSINESS",
     "Documentos e imágenes de entidades, almacenamiento (fichero/S3) y plantillas.", ["APP-019"],
     [("Document Services", "FULL", "Alta/consulta/borrado de documentos"), ("Document Directory", "PARTIAL", "Catálogo por entidad"),
      ("Archive Services", "PARTIAL", "Repositorio de contenido")]),
    ("DOM-F13", "Informes-Analitica", "Informes y Analítica", "BUSINESS",
     "Informes SQL/Pentaho, datatables, consultas ad-hoc, envío programado de informes.", ["APP-018"],
     [("Regulatory Reporting", "PARTIAL", "Informes configurables (sin reporting regulatorio específico)"),
      ("Product Portfolio", "PARTIAL", "Informes de cartera"), ("Branch Portfolio", "PARTIAL", "Informes por oficina")]),
    ("DOM-T01", "Identidad-Acceso", "Identidad y Control de Acceso", "CROSS_CUTTING",
     "Usuarios, roles, permisos, autenticación básica/OAuth2/2FA, alcance por oficina y políticas de contraseña.", ["APP-002"],
     [("Party Authentication", "PARTIAL", "Autenticación de usuarios internos"), ("Employee Access", "FULL", "Usuarios, roles y permisos"),
      ("Security Assurance", "PARTIAL", "Políticas de contraseña y 2FA")]),
    ("DOM-T02", "Integracion-Eventos", "Integración y Eventos", "CROSS_CUTTING",
     "Eventos de negocio y externos (outbox Avro → Kafka/JMS), webhooks, Batch API, carga masiva y SDK cliente.", ["APP-015", "APP-016", "APP-020", "APP-025"],
     [("Operational Gateway", "PARTIAL", "Pasarela técnica de integración"), ("Servicing Event History", "PARTIAL", "Histórico de eventos publicados")]),
    ("DOM-T03", "Operaciones-COB", "Orquestación de Operaciones y COB", "CROSS_CUTTING",
     "Close-of-Business, planificador de jobs, particionado Spring Batch y fecha de negocio.", ["APP-014"],
     [("Systems Operations", "PARTIAL", "Operación batch y planificación")]),
    ("DOM-T04", "Plataforma", "Plataforma Núcleo e Ingeniería", "CROSS_CUTTING",
     "Multi-tenancy, configuración, códigos, comandos/maker-checker/auditoría, extensiones, build, pruebas y entrega.", ["APP-001", "APP-003", "APP-026", "APP-027"],
     [("Systems Administration", "PARTIAL", "Configuración y tenants"), ("System Development", "PARTIAL", "Build y pruebas"),
      ("System Deployment", "PARTIAL", "Imágenes y despliegue"), ("Production Release", "PARTIAL", "Release y CI")]),
]
DOM = {d[0]: d for d in DOMAINS}
SHORT = {"F01": "PTY", "F02": "ORG", "F03": "LND", "F04": "DEP", "F05": "SHR", "F06": "PAY", "F07": "ACC", "F08": "PRD", "F09": "INV", "F10": "ENT",
         "F11": "COM", "F12": "DOC", "F13": "RPT", "T01": "SEC", "T02": "INT", "T03": "OPS", "T04": "PLT"}
S2D = {v: "DOM-" + k for k, v in SHORT.items()}
APP_DOM = {a: d[0] for d in DOMAINS for a in d[5]}
assert set(APP_DOM) == {a[0] for a in APPS}, "every AS-IS application needs a primary TO-BE domain"

# capability overrides: (app or "*", capability) -> (owner short, [(short, role)], mapping type or None)
CAP = {
    ("APP-001", "Usuarios, roles y permisos"): ("SEC", [("PLT", "CONSUMER")], None),
    ("APP-001", "Acceso a entidades por oficina"): ("SEC", [("ENT", "CONSUMER")], None),
    ("APP-001", "Plantillas de documentos"): ("DOC", [("COM", "CONSUMER")], None),
    ("APP-001", "Formato de número de cuenta"): ("PRD", [("DEP", "CONSUMER"), ("LND", "CONSUMER")], None),
    ("APP-001", "Fecha de negocio"): ("PLT", [("OPS", "CONSUMER")], None),
    ("*", "Autenticación y seguridad"): ("SEC", [], None),
    ("APP-003", "Procesamiento de comandos"): ("PLT", [], "TECHNICAL_REPLACEMENT_PROPOSED"),
    ("APP-003", "API Batch"): ("INT", [("PLT", "CONSUMER")], None),
    ("APP-005", "Hojas de cobro"): ("LND", [("PTY", "CONSUMER"), ("DEP", "CONSUMER")], None),
    ("APP-005", "Búsqueda de entidades"): ("PTY", [("RPT", "CONSUMER")], None),
    ("APP-006", "Definición de productos de préstamo"): ("PRD", [("LND", "CONSUMER")], "SPLIT"),
    ("APP-006", "Reembolsos con cheques posfechados"): ("LND", [("PAY", "CONSUMER")], None),
    ("APP-008", "Productos de capital circulante"): ("PRD", [("LND", "CONSUMER")], "SPLIT"),
    ("APP-009", "Tablas de tipos de interés de depósitos"): ("PRD", [("DEP", "CONSUMER")], "SPLIT"),
    ("APP-010", "Productos de acciones"): ("PRD", [("SHR", "CONSUMER")], "SPLIT"),
    ("APP-011", "Provisiones por pérdidas"): ("ACC", [("LND", "CONSUMER")], None),
    ("APP-012", "Transferencia de clientes entre oficinas"): ("PTY", [("ENT", "CONSUMER")], None),
    ("APP-013", "Tipos de pago"): ("PAY", [("LND", "CONSUMER"), ("DEP", "CONSUMER")], None),
    ("APP-013", "Detalles de pago"): ("PAY", [("LND", "CONSUMER"), ("DEP", "CONSUMER")], None),
    ("APP-013", "Impuestos"): ("PRD", [("ACC", "CONSUMER")], None),
    ("APP-018", "Informes y datatables"): ("RPT", [("PLT", "CONSUMER")], None),
    ("APP-020", "Importación masiva"): ("INT", [(s, "CONSUMER") for s in ("PTY", "LND", "DEP", "ENT", "ACC", "SHR")], None),
}
CROSS = {"Usuarios, roles y permisos": ("SEC", "PARTICIPANT"), "Eventos de negocio": ("INT", "PARTICIPANT"), "Close-of-Business": ("OPS", "ORCHESTRATOR"),
         "Configuración global y servicios externos": ("PLT", "CONSUMER"), "Configuración de plataforma": ("PLT", "CONSUMER"),
         "Integración externa": ("INT", "PARTICIPANT")}
CONSOLIDATED_DOMS = {d[0] for d in DOMAINS if len(d[5]) > 1}


def sd_of(dom):
    return DOM[dom][6]


def table_owner():
    """Owning domain of each table = owner of its DATA requirement (capability-aware)."""
    own = {}
    for r in P.R:
        if r["type"] == "DATA" and r["title"].startswith("Tabla "):
            own[r["title"].split()[1]] = None
    return own


def map_req(r):
    app = r["application_id"]
    cap = r.get("capability") or ""
    primary = APP_DOM[app]
    ov = CAP.get((app, cap)) or CAP.get(("*", cap))
    sec = []
    mtype = None
    if ov:
        owner = S2D[ov[0]]
        sec = [(S2D[s], role) for s, role in ov[1]]
        mtype = ov[2]
    else:
        owner = primary
    if cap in CROSS and not ov:
        s, role = CROSS[cap]
        if S2D[s] != owner:
            sec.append((S2D[s], role))
            mtype = mtype or "CROSS_CUTTING"
    if r["type"] == "AUTH" and owner != "DOM-T01" and not any(d == "DOM-T01" for d, _ in sec):
        sec.append(("DOM-T01", "PARTICIPANT"))
        mtype = mtype or "CROSS_CUTTING"
    if r["type"] == "BAT" and owner != "DOM-T03" and not any(d == "DOM-T03" for d, _ in sec):
        sec.append(("DOM-T03", "ORCHESTRATOR"))
        mtype = mtype or "CROSS_CUTTING"
    if app == "APP-026":
        mtype = "RETIREMENT_CANDIDATE"
    if not mtype:
        if owner != primary:
            mtype = "RELOCATED"
        elif owner in CONSOLIDATED_DOMS:
            mtype = "CONSOLIDATED"
        else:
            mtype = "PRESERVED"
    if not owner:
        mtype = "PENDING_MAPPING"
    return owner, sec, mtype


def justification(r, owner, sec, mtype):
    cap = r.get("capability") or "—"
    base = {"PRESERVED": f"La capacidad «{cap}» se mantiene en el dominio que la absorbe íntegramente ({DOM[owner][2]}).",
            "CONSOLIDATED": f"{DOM[owner][2]} consolida varias aplicaciones AS-IS ({', '.join(DOM[owner][5])}); «{cap}» se conserva sin cambios funcionales.",
            "RELOCATED": f"«{cap}» se reubica de {r['application_id']} a {DOM[owner][2]} por afinidad funcional y propiedad de datos.",
            "SPLIT": f"«{cap}» se divide: la definición de producto pasa a {DOM[owner][2]} y el cumplimiento la consume.",
            "CROSS_CUTTING": f"«{cap}» queda en {DOM[owner][2]} y requiere un servicio transversal ({', '.join(DOM[d][2] for d, _ in sec)}).",
            "TECHNICAL_REPLACEMENT_PROPOSED": "Pipeline legacy de comandos (CommandWrapper/@CommandType/JsonCommand); se propone el pipeline tipado FSIP-5 (CommandDispatcher) ya presente en fineract-command, conservando el comportamiento.",
            "RETIREMENT_CANDIDATE": "Extensión de ejemplo (custom/acme). Candidata a retirada sólo con aprobación explícita; el mecanismo de extensión se preserva en Plataforma.",
            "PENDING_MAPPING": "Sin correspondencia determinable."}[mtype]
    return base


def build_mapping():
    rows = []
    for r in P.R:
        owner, sec, mtype = map_req(r)
        sds = [s for s, al, _ in sd_of(owner) if al != "NO_DIRECT_EQUIVALENT"]
        al = "NO_DIRECT_EQUIVALENT" if not sds else ("FULL" if any(x[1] == "FULL" for x in sd_of(owner)) else "PARTIAL")
        base = {"requirement_id": r["requirement_id"], "as_is_application": r["application_id"], "requirement_type": r["type"],
                "capability": r.get("capability") or "", "title": r["title"], "mapping_type": mtype,
                "approval_required": "YES" if mtype in ("RETIREMENT_CANDIDATE", "TECHNICAL_REPLACEMENT_PROPOSED", "SPLIT") else "NO",
                "approval_status": "PENDING_APPROVAL" if mtype in ("RETIREMENT_CANDIDATE", "TECHNICAL_REPLACEMENT_PROPOSED", "SPLIT") else "NOT_REQUIRED",
                "applicability": "NOT_APPLICABLE" if r["status"] == "NOT_APPLICABLE" else "APPLICABLE",
                "as_is_status": r["status"], "evidence_ids": ";".join(r["evidence_ids"][:5]), "status": "PROPOSED"}
        rows.append({**base, "target_domain": owner, "role": "OWNER", "bian_service_domains": "; ".join(sds) or "(sin equivalente directo)",
                     "bian_alignment": al, "justification": justification(r, owner, sec, mtype)})
        for d, role in sec:
            rows.append({**base, "target_domain": d, "role": role, "bian_service_domains": "; ".join(s for s, a, _ in sd_of(d) if a != "NO_DIRECT_EQUIVALENT"),
                         "bian_alignment": "CROSS_CUTTING_SUPPORT", "justification": f"{DOM[d][2]} actúa como {role} del requisito propiedad de {DOM[owner][2]}."})
    return rows


def domain_folder(d):
    return f"{d}-{DOM[d][1]}"
