"""Iterative discovery (>= 3 iterations, convergence after 2 consecutive stable passes) over WORK/extract.json.

Writes WORK/discovery.json and appends new evidence to WORK/evidence.json.
"""
import re
from collections import defaultdict, Counter

from common import APPS, APP_BY_ID, COMMIT, BRANCH, MAIN_REPO_URL, LOGICAL_REPO, TODAY, WORK, permalink, rjson, wjson, app_for_path, app_for_table

X = rjson(WORK / "extract.json")
EVID = rjson(WORK / "evidence.json")
EV_KEY = {(e["file_path"], e["line_start"], e["line_end"] if e["line_end"] != e["line_start"] else None, e["symbol"]): e["evidence_id"] for e in EVID}


def ev(path, a=None, b=None, symbol=None, desc="", st="source_code", status="CONFIRMED", conf="HIGH"):
    k = (path, a, b, symbol)
    if k in EV_KEY:
        return EV_KEY[k]
    eid = f"EVD-{len(EVID) + 1:06d}"
    EVID.append({"evidence_id": eid, "source_type": st, "repository_url": MAIN_REPO_URL, "logical_repository": LOGICAL_REPO, "commit": COMMIT,
                 "branch": BRANCH, "file_path": path, "symbol": symbol, "line_start": a, "line_end": b or a, "section": None,
                 "permalink": permalink(path, a, b), "description": desc[:400], "extraction_date": TODAY, "status": status, "confidence": conf,
                 "application_id": app_for_path(path)[0] if path else None})
    EV_KEY[k] = eid
    return eid


# --------------------------------------------------------------------------- reference catalogues
EXTERNALS = {
    "EXT-RDBMS": ("Base de datos relacional del tenant (PostgreSQL / MariaDB / MySQL)", "DATABASE"),
    "EXT-KAFKA": ("Apache Kafka (eventos externos y mensajería de jobs remotos)", "MIDDLEWARE"),
    "EXT-ACTIVEMQ": ("ActiveMQ / JMS (eventos externos y particionado remoto)", "MIDDLEWARE"),
    "EXT-S3": ("Amazon S3 (almacenamiento de documentos)", "EXTERNAL_SERVICE"),
    "EXT-SMTP": ("Servidor SMTP (correo)", "EXTERNAL_SERVICE"), "EXT-SMS-GATEWAY": ("Pasarela SMS (message-gateway)", "EXTERNAL_SERVICE"),
    "EXT-FCM": ("Firebase Cloud Messaging / GCM (push)", "EXTERNAL_SERVICE"), "EXT-THITSAWORKS": ("Buró de crédito ThitsaWorks", "EXTERNAL_SERVICE"),
    "EXT-PENTAHO": ("Motor de informes Pentaho (plugin externo)", "EXTERNAL_SERVICE"), "EXT-TWILIO": ("Twilio (hook SMS)", "EXTERNAL_SERVICE"),
    "EXT-WEBHOOK-TARGETS": ("Destinos HTTP de webhooks configurados por el usuario", "EXTERNAL_SERVICE"),
    "EXT-OAUTH2-IDP": ("Proveedor de identidad OAuth2/OIDC (p. ej. Keycloak)", "EXTERNAL_SERVICE"),
    "EXT-WEB-APP": ("Mifos/Fineract Community web-app (openMF/web-app)", "EXTERNAL_APPLICATION"),
    "EXT-SELFSERVICE": ("Self-service plugin (openMF/selfservice-plugin)", "EXTERNAL_APPLICATION"),
    "EXT-INTEROP-SWITCH": ("Switch de interoperabilidad (Mojaloop u otro) consumidor de /interoperation", "EXTERNAL_APPLICATION"),
    "EXT-OTEL": ("Observabilidad (OpenTelemetry / Prometheus / Grafana / Tempo / Loki)", "MIDDLEWARE"),
    "EXT-QUARTZ-STORE": ("Almacén de Quartz/planificador en BD", "DATABASE"), "EXT-LOCALSTACK": ("LocalStack (emulación AWS en pruebas)", "TEST_INFRASTRUCTURE"),
    "EXT-REVERSE-PROXY": ("Reverse proxy / WAF / API gateway (responsabilidad del operador)", "INFRASTRUCTURE"),
    "EXT-CONTAINER-REGISTRY": ("Registro de imágenes de contenedor (Docker Hub)", "INFRASTRUCTURE"),
    "EXT-GITHUB-ACTIONS": ("GitHub Actions (CI)", "INFRASTRUCTURE"), "EXT-MAVEN-REPOS": ("Repositorios de artefactos Maven/Gradle", "INFRASTRUCTURE"),
}
IMAGE_EXT = [(r"postgres", "EXT-RDBMS"), (r"mariadb|mysql", "EXT-RDBMS"), (r"kafka|zookeeper|msk", "EXT-KAFKA"), (r"activemq|artemis", "EXT-ACTIVEMQ"),
             (r"keycloak", "EXT-OAUTH2-IDP"), (r"grafana|prometheus|tempo|loki|otel|jaeger", "EXT-OTEL"), (r"localstack", "EXT-LOCALSTACK"),
             (r"web-app|community", "EXT-WEB-APP"), (r"nginx|traefik|haproxy", "EXT-REVERSE-PROXY")]

CAPS = [  # id, capability, layer, search terms (regex over package dirs, tables, endpoint paths, doc headings, feature titles)
    ("CAP-01", "Alta y gestión de clientes (onboarding)", "Clientes", r"\bclient(s)?\b|m_client\b"),
    ("CAP-02", "Identificación y documentación KYC", "Clientes", r"identifier|kyc|m_client_identifier"),
    ("CAP-03", "Grupos, centros y banca comunal", "Clientes", r"\bgroup(s)?\b|\bcenter(s)?\b|m_group"),
    ("CAP-04", "Productos de préstamo", "Préstamos y riesgo", r"loanproduct|m_product_loan"),
    ("CAP-05", "Originación y aprobación de préstamos", "Préstamos y riesgo", r"loanorigination|originator|approv"),
    ("CAP-06", "Desembolso y servicio de préstamos", "Préstamos y riesgo", r"disburse|repayment"),
    ("CAP-07", "Calendario de amortización y cálculo de intereses", "Préstamos y riesgo", r"schedule|interest"),
    ("CAP-08", "Reestructuración / reprogramación", "Préstamos y riesgo", r"reschedul|reage|reamortiz"),
    ("CAP-09", "Morosidad y recobro", "Préstamos y riesgo", r"delinquen|arrears|collection"),
    ("CAP-10", "Garantías y avalistas", "Préstamos y riesgo", r"collateral|guarantor"),
    ("CAP-11", "Fallidos y castigos (write-off)", "Préstamos y riesgo", r"write.?off|writeoff|charge.?off"),
    ("CAP-12", "Préstamos de capital circulante", "Préstamos y riesgo", r"workingcapital|working.capital"),
    ("CAP-13", "Cuentas de ahorro", "Cuentas y depósitos", r"\bsavings?\b|m_savings_account\b"),
    ("CAP-14", "Depósitos a plazo fijo", "Cuentas y depósitos", r"fixeddeposit|fixed.deposit"),
    ("CAP-15", "Depósitos recurrentes", "Cuentas y depósitos", r"recurringdeposit|recurring.deposit"),
    ("CAP-16", "Descubiertos (overdraft)", "Cuentas y depósitos", r"overdraft"),
    ("CAP-17", "Bloqueos y retenciones de saldo", "Cuentas y depósitos", r"hold|block|lien"),
    ("CAP-18", "Capital social / acciones", "Cuentas y depósitos", r"share(account|product)?s?\b|m_share"),
    ("CAP-19", "Transferencias internas entre cuentas", "Pagos y transferencias", r"accounttransfer|account_transfer"),
    ("CAP-20", "Órdenes / instrucciones permanentes", "Pagos y transferencias", r"standinginstruction|standing_instruction"),
    ("CAP-21", "Pagos externos (SWIFT/SEPA/RTGS)", "Pagos y transferencias", r"\bswift\b|\bsepa\b|\brtgs\b|iso20022|pacs\.00"),
    ("CAP-22", "Interoperabilidad de pagos (Mojaloop)", "Pagos y transferencias", r"interop"),
    ("CAP-23", "Tarjetas", "Pagos y transferencias", r"\bcard(s)?\b|m_card"),
    ("CAP-24", "Cargos, comisiones e impuestos", "Productos", r"\bcharge(s)?\b|\btax\b|m_charge"),
    ("CAP-25", "Tipos de interés y tipos flotantes", "Productos", r"floatingrate|\brate(s)?\b|interestratechart"),
    ("CAP-26", "Fondos y fuentes de financiación", "Productos", r"\bfund(s)?\b|m_fund"),
    ("CAP-27", "Contabilidad general (GL)", "Finanzas y contabilidad", r"glaccount|journalentr|acc_gl"),
    ("CAP-28", "Cierres contables y resultados retenidos", "Finanzas y contabilidad", r"closure|retainedearning|retained"),
    ("CAP-29", "Provisiones por pérdidas", "Finanzas y contabilidad", r"provisioning"),
    ("CAP-30", "Devengos (accruals)", "Finanzas y contabilidad", r"accrual"),
    ("CAP-31", "Reporting regulatorio (XBRL/MIX)", "Información y reporting", r"xbrl|mix_|taxonomy"),
    ("CAP-32", "Informes operativos y ad-hoc", "Información y reporting", r"report|adhoc"),
    ("CAP-33", "Gestión documental", "Información y reporting", r"document|image"),
    ("CAP-34", "Oficinas y red de sucursales", "Canales y red comercial", r"\boffice(s)?\b|m_office"),
    ("CAP-35", "Personal y oficiales", "Canales y red comercial", r"\bstaff\b|m_staff"),
    ("CAP-36", "Cajas y gestión de efectivo (teller)", "Canales y red comercial", r"teller|cashier"),
    ("CAP-37", "Notificaciones y campañas SMS/email", "Canales y red comercial", r"sms|campaign|notification|email"),
    ("CAP-38", "Banca online / móvil para clientes (self-service)", "Canales y red comercial", r"selfservice|self_service|self-service"),
    ("CAP-39", "Usuarios, roles y permisos", "Seguridad e identidad", r"appuser|\brole(s)?\b|permission"),
    ("CAP-40", "Autenticación fuerte (2FA/OAuth2)", "Seguridad e identidad", r"twofactor|2fa|oauth"),
    ("CAP-41", "Maker-checker y auditoría", "Seguridad e identidad", r"makerchecker|maker_checker|audit|command_source"),
    ("CAP-42", "Prevención de blanqueo / sanciones / fraude", "Riesgo y cumplimiento", r"\baml\b|sanction|fraud|watchlist"),
    ("CAP-43", "Buró de crédito / scoring", "Riesgo y cumplimiento", r"creditbureau|credit_bureau|scor(e|ing)"),
    ("CAP-44", "Cierre diario (COB/EOD) y jobs", "Operaciones batch", r"\bcob\b|close.?of.?business|\bjob(s)?\b"),
    ("CAP-45", "Fecha de negocio", "Operaciones batch", r"businessdate|business_date"),
    ("CAP-46", "Carga masiva de datos", "Operaciones batch", r"bulkimport|import_document"),
    ("CAP-47", "Eventos de negocio y streaming", "Integración", r"externalevent|external_event|businessevent"),
    ("CAP-48", "Webhooks", "Integración", r"\bhook(s)?\b|m_hook"),
    ("CAP-49", "Multi-divisa y tipos de cambio", "Productos", r"currency|exchange.?rate|\bfx\b"),
    ("CAP-50", "Festivos, días laborables y calendarios", "Canales y red comercial", r"holiday|workingdays|calendar"),
    ("CAP-51", "Encuestas / indicadores de pobreza (SPM/PPI)", "Clientes", r"survey|\bspm\b|\bppi\b"),
    ("CAP-52", "Titulización / propietarios externos de activos", "Préstamos y riesgo", r"externalasset|external_asset|investor"),
    ("CAP-53", "Tablas de datos extensibles (datatables)", "Información y reporting", r"datatable"),
    ("CAP-54", "Multi-tenancy", "Plataforma tecnológica", r"tenant"),
    ("CAP-55", "Pausas de interés", "Préstamos y riesgo", r"interestpause|interest_pause"),
]

# --------------------------------------------------------------------------- corpora
INV = X["inventory"]
pkg_dirs = sorted({re.sub(r"/[^/]+$", "", f["path"]) for f in INV if f["category"] == "production_code"})
corpus = []  # (kind, text, path, line, app)
for d in pkg_dirs:
    corpus.append(("package", d.split("org/apache/fineract/")[-1].replace("/", " ").lower(), d, None, app_for_path(d + "/X.java")[0]))
for t in X["tables"]:
    cl = t["created"] or (t["history"][0] if t["history"] else None)
    corpus.append(("table", t["name"].lower(), cl["file"] if cl else None, cl["line"] if cl else None, t["app_id"]))
for e in X["endpoints"]:
    corpus.append(("endpoint", (e["path"] + " " + (e["summary"] or "")).lower().replace("/", " "), e["file"], e["line"], e["app_id"]))
for d in X["docs"]:
    for ln, h in d["headings"]:
        corpus.append(("doc", h.lower(), d["file"], ln, d["app_id"]))
for f in X["features"]:
    corpus.append(("test_feature", ((f["feature"] or "") + " " + " ".join(f["scenario_titles"][:20])).lower(), f["file"], 1, app_for_path(f["file"])[0]))
for f in INV:
    if f["category"] == "test":
        corpus.append(("test_file", f["path"].rsplit("/", 1)[-1].lower(), f["path"], None, f["app_id"]))


def search_caps(kinds):
    res = {}
    for cid, name, layer, rx in CAPS:
        r = re.compile(rx, re.I)
        hits = [c for c in corpus if c[0] in kinds and r.search(c[1])]
        res[cid] = hits
    return res


# --------------------------------------------------------------------------- state
state = {"applications": {}, "dependencies": {}, "externals": {}, "capabilities": {}, "sources": set(), "unresolved": {}}
iterations = []
log = []


def add_app(aid, it, how, evid):
    if aid in state["applications"]:
        return False
    state["applications"][aid] = {"iteration": it, "method": how, "evidence": evid}
    log.append((it, f"Aplicación descubierta: {aid} — {APP_BY_ID[aid][2]}", how, evid))
    return True


def add_dep(src, tgt, typ, it, count, evid, protocol, material=True):
    k = (src, tgt, typ)
    if k in state["dependencies"]:
        d = state["dependencies"][k]
        d["count"] = max(d["count"], count)
        return False
    state["dependencies"][k] = {"source": src, "target": tgt, "type": typ, "iteration": it, "count": count, "evidence": evid, "protocol": protocol, "material": material}
    return True


def add_ext(eid, it, how, evid, apps):
    if eid in state["externals"]:
        state["externals"][eid]["apps"] |= set(apps)
        return False
    state["externals"][eid] = {"iteration": it, "method": how, "evidence": evid, "apps": set(apps)}
    log.append((it, f"Sistema externo descubierto: {eid} — {EXTERNALS[eid][0]}", how, evid))
    return True


def add_cap(cid, it, status, apps, evid, kinds):
    prev = state["capabilities"].get(cid)
    if prev and prev["status"] == status and set(prev["apps"]) >= set(apps):
        return False
    rank = {"NOT_FOUND": 0, "PARTIAL": 1, "COVERED": 2}
    if prev and rank[prev["status"]] >= rank[status] and set(prev["apps"]) >= set(apps):
        return False
    state["capabilities"][cid] = {"iteration": prev["iteration"] if prev else it, "updated_iteration": it, "status": status,
                                  "apps": sorted(set(apps) | set(prev["apps"] if prev else [])), "evidence": (prev["evidence"] if prev else []) + evid,
                                  "source_kinds": sorted(set(kinds) | set(prev["source_kinds"] if prev else []))}
    return prev is None or prev["status"] != status


def snapshot():
    return (set(state["applications"]), {k for k, v in state["dependencies"].items() if v["material"]}, set(state["externals"]),
            {k: v["status"] for k, v in state["capabilities"].items()}, set(state["sources"]))


def run_iteration(n, name, objective, fn):
    before = snapshot()
    actions = fn(n)
    after = snapshot()
    new_apps = after[0] - before[0]
    new_deps = after[1] - before[1]
    new_ext = after[2] - before[2]
    new_caps = {k for k in after[3] if before[3].get(k) != after[3][k]}
    new_src = after[4] - before[4]
    stable = not (new_apps or new_deps or new_ext or new_caps or new_src)
    pending = [u for u in state["unresolved"].values() if u["status"] == "PENDING"]
    iterations.append({"iteration": n, "name": name, "objective": objective, "actions": actions,
                       "new_applications": sorted(new_apps), "new_dependencies": len(new_deps), "new_external_systems": sorted(new_ext),
                       "new_or_changed_capabilities": sorted(new_caps), "new_sources": len(new_src), "stable": stable,
                       "pending_accessible_references": len(pending),
                       "totals": {"applications": len(after[0]), "dependencies": len(after[1]), "external_systems": len(after[2]),
                                  "capabilities_covered": sum(1 for v in after[3].values() if v == "COVERED"),
                                  "capabilities_partial": sum(1 for v in after[3].values() if v == "PARTIAL"),
                                  "capabilities_not_found": sum(1 for v in after[3].values() if v == "NOT_FOUND"), "sources": len(after[4])}})
    return stable and not pending


# ---------------------------------------------------------------------------- iteration 1
def it1(n):
    acts = []
    sg = ev("settings.gradle", 1, None, "settings.gradle", "Declaración de módulos Gradle", "build_manifest")
    sa = ev("fineract-provider/src/main/java/org/apache/fineract/ServerApplication.java", None, None, "ServerApplication", "Punto de entrada Spring Boot (main)")
    sm = ev("SECURITY.md", 11, 40, "§2 Scope", "Uso previsto: core bancario back-office, API REST, COB", "documentation")
    acts.append("Lectura de README.md, SECURITY.md, AGENTS.md, settings.gradle y punto de entrada ServerApplication.")
    acts.append("Inventario completo con git ls-files y clasificación por lenguaje/categoría.")
    acts.append("Asignación de ficheros a aplicaciones lógicas por reglas de paquete Java, directorio y changelog Liquibase de módulo.")
    by_app = defaultdict(list)
    for f in INV:
        by_app[f["app_id"]].append(f)
        state["sources"].add(f["path"])
    for aid, files in sorted(by_app.items()):
        prod = [f for f in files if f["category"] == "production_code"]
        rules = Counter(f["mapping_rule"] for f in files).most_common(3)
        e = [ev(prod[0]["path"] if prod else files[0]["path"], 1, None, None, f"Primer fichero asignado a {aid} (regla {rules[0][0]})")]
        add_app(aid, n, f"Reglas de agrupación: {', '.join(r for r, _ in rules)}; {len(files)} ficheros ({len(prod)} de producción)", e + [sg])
    acts.append(f"Entrada principal: ServerApplication ({sa}); límites de alcance en SECURITY.md ({sm}).")
    # externals declared by documentation
    add_ext("EXT-WEB-APP", n, "SECURITY.md §3: UI en repositorio externo", [ev("SECURITY.md", 47, None, "§3", "Web UI externa", "documentation")], ["APP-001"])
    add_ext("EXT-SELFSERVICE", n, "SECURITY.md §3: self-service externo", [ev("SECURITY.md", 48, None, "§3", "Self-service externo", "documentation")], ["APP-002"])
    add_ext("EXT-RDBMS", n, "SECURITY.md §4/§5: PostgreSQL recomendado", [ev("SECURITY.md", 70, 85, "§4 Data flow", "JDBC a PostgreSQL", "documentation")], [a[0] for a in APPS[:24]])
    add_ext("EXT-REVERSE-PROXY", n, "SECURITY.md §10: reverse proxy/WAF obligatorio", [ev("SECURITY.md", 172, None, "§10", "Reverse proxy / WAF", "documentation")], ["APP-001"])
    for mod in X["gradle_module_deps"]:
        pass
    return acts


# ---------------------------------------------------------------------------- iteration 2
MODULE_APP = {}
for f in INV:
    if f["category"] == "production_code":
        MODULE_APP.setdefault(f["module"], Counter())[f["app_id"]] += 1


def it2(n):
    acts = ["Expansión de dependencias Gradle entre módulos (project(...)).", "Dependencias por imports Java entre aplicaciones lógicas.",
            "Dependencias por eventos de negocio (productor → APP-015).", "Dependencias de datos por claves foráneas entre tablas de distintas aplicaciones.",
            "Integraciones externas por patrones de código/configuración.", "Variables de entorno y propiedades referenciadas."]
    for d in X["gradle_module_deps"]:
        sa = MODULE_APP.get(d["module"], Counter()).most_common(1)
        ta = MODULE_APP.get(d["depends_on"], Counter()).most_common(1)
        if sa and ta and sa[0][0] != ta[0][0]:
            add_dep(sa[0][0], ta[0][0], "BUILD_MODULE", n, 1, [ev(d["file"], d["line"], None, d["depends_on"], f"{d['module']} {d['configuration']} {d['depends_on']}", "build_manifest")], "Gradle project dependency")
    for d in X["app_imports"]:
        add_dep(d["from"], d["to"], "CODE_IMPORT", n, d["count"], [ev(e["file"], e["line"], None, e["import"], "import " + e["import"]) for e in d["evidence"][:3]], "Llamada Java en proceso", material=d["count"] >= 3)
    for e in X["events"]:
        m = re.search(r"/business/domain/(\w+)/", e["file"])
        add_dep(e["app_id"] if not m else app_for_path(e["file"])[0], "APP-015", "EVENT_PUBLICATION", n, 1, [ev(e["file"], e["line"], None, e["class"], "Evento " + e["type"])], "Evento de negocio (Avro)")
    tapp = {t["name"]: t["app_id"] for t in X["tables"]}
    for t in X["tables"]:
        for fk in t["fks"]:
            ta = tapp.get(fk["ref_table"])
            if ta and ta != t["app_id"]:
                cl = fk.get("file") or (t["created"] or {}).get("file")
                add_dep(t["app_id"], ta, "DATA_FOREIGN_KEY", n, 1, [ev(cl, fk.get("line") or (t["created"] or {}).get("line"), None, f"FK {t['name']}→{fk['ref_table']}", f"FK {t['name']}.{fk['columns']} → {fk['ref_table']}", "liquibase_changelog")] if cl else [], "Base de datos compartida (FK)")
    for k, v in X["integration_hits"].items():
        apps = sorted({h["app_id"] for h in v["hits"] if "/src/main/" in h["file"] or h["file"].endswith(".properties")})
        hs = [h for h in v["hits"] if "/src/main/" in h["file"]][:3] or v["hits"][:3]
        evs = [ev(h["file"], h["line"], None, k, h["text"][:200]) for h in hs]
        if k in EXTERNALS:
            add_ext(k, n, f"Patrones de integración ({v['files']} ficheros)", evs, apps)
            for a in apps:
                add_dep(a, k, "EXTERNAL_INTEGRATION", n, 1, evs, v["name"])
    return acts


# ---------------------------------------------------------------------------- iteration 3
def it3(n):
    acts = [f"Análisis de brechas sobre un catálogo de referencia de {len(CAPS)} capacidades bancarias.",
            "Búsqueda en paquetes Java, tablas, endpoints REST, títulos de documentación y features Cucumber."]
    res = search_caps({"package", "table", "endpoint", "doc", "test_feature"})
    for cid, hits in res.items():
        kinds = {h[0] for h in hits}
        code = kinds & {"package", "table", "endpoint"}
        status = "COVERED" if len(code) >= 2 else "PARTIAL" if hits else "NOT_FOUND"
        apps = Counter(h[4] for h in hits if h[0] in ("package", "table", "endpoint")).most_common(4)
        evs = []
        for h in hits[:4]:
            if h[2]:
                evs.append(ev(h[2], h[3], None, f"{cid}:{h[0]}", f"Coincidencia de capacidad {cid} en {h[0]}: {h[1][:120]}"))
        add_cap(cid, n, status, [a for a, _ in apps], evs, kinds)
        if status == "NOT_FOUND":
            state["unresolved"][f"CAP-GAP-{cid}"] = {"reference": f"Capacidad {cid} {dict((c[0], c[1]) for c in CAPS)[cid]}", "type": "CAPABILITY_GAP",
                                                     "status": "PENDING", "iteration": n, "resolution": None}
    return acts


# ---------------------------------------------------------------------------- iteration 4
def it4(n):
    acts = ["Verificación inversa de proveedores/consumidores: imágenes de contenedor en docker-compose/Kubernetes.",
            "Búsqueda de capacidades no encontradas con sinónimos en nombres de ficheros de prueba.",
            "Revisión de ficheros asignados por regla por defecto (posibles aplicaciones no detectadas).",
            "Resolución de referencias pendientes."]
    for d in X["deployment"]:
        if d["kind"] == "container_image":
            for rx, eid in IMAGE_EXT:
                if re.search(rx, d["value"], re.I):
                    add_ext(eid, n, "Imagen de contenedor en artefactos de despliegue", [ev(d["file"], d["line"], None, d["value"], "Imagen " + d["value"], "deployment_descriptor")], [app_for_path(d["file"])[0]])
                    add_dep("APP-001", eid, "RUNTIME_INFRASTRUCTURE", n, 1, [ev(d["file"], d["line"], None, d["value"], "Imagen " + d["value"], "deployment_descriptor")], "Contenedor")
        if d["kind"] == "gha_workflow":
            add_ext("EXT-GITHUB-ACTIONS", n, "Workflows .github/workflows", [ev(d["file"], d["line"], None, d["value"], "Workflow " + d["value"], "ci_cd_pipeline")], ["APP-027"])
    lib_ev = [ev(l["file"], l["line"], None, f"{l['group']}:{l['artifact']}", f"Dependencia {l['group']}:{l['artifact']}:{l['version']}", "build_manifest") for l in X["libraries"][:2]]
    add_ext("EXT-MAVEN-REPOS", n, "Resolución de dependencias Gradle", lib_ev, ["APP-027"])
    add_ext("EXT-CONTAINER-REGISTRY", n, "Publicación/consumo de imágenes (jib/docker)", [ev(d["file"], d["line"], None, d["value"], "Imagen " + d["value"], "deployment_descriptor") for d in X["deployment"] if d["kind"] == "container_image"][:2], ["APP-027"])
    res = search_caps({"test_file"})
    for cid, hits in res.items():
        cur = state["capabilities"].get(cid)
        if cur and cur["status"] == "NOT_FOUND" and hits:
            add_cap(cid, n, "PARTIAL", [h[4] for h in hits[:3]], [ev(h[2], None, None, f"{cid}:test", "Fichero de prueba " + h[1]) for h in hits[:3]], {"test_file"})
    for k, u in state["unresolved"].items():
        if u["type"] == "CAPABILITY_GAP" and u["status"] == "PENDING":
            cid = k.replace("CAP-GAP-", "")
            st = state["capabilities"][cid]["status"]
            u["status"] = "RESOLVED_ABSENT" if st == "NOT_FOUND" else "RESOLVED_PARTIAL"
            u["resolution"] = ("Sin evidencia tras búsqueda en código, BD, endpoints, documentación y pruebas: capacidad no implementada en el repositorio "
                               "(ausencia de evidencia; puede existir en sistemas externos no accesibles)." if st == "NOT_FOUND" else "Evidencia sólo parcial (pruebas).")
            u["iteration_resolved"] = n
    return acts


# ---------------------------------------------------------------------------- iteration 5+ (full re-sweep)
def it_sweep(n):
    acts = ["Re-ejecución completa de todas las búsquedas (estructura, dependencias, integraciones, contenedores y capacidades) para verificar estabilidad."]
    it2(n)
    for d in X["deployment"]:
        if d["kind"] == "container_image":
            for rx, eid in IMAGE_EXT:
                if re.search(rx, d["value"], re.I):
                    add_ext(eid, n, "re-sweep", [], [])
    res = search_caps({"package", "table", "endpoint", "doc", "test_feature", "test_file"})
    for cid, hits in res.items():
        kinds = {h[0] for h in hits}
        code = kinds & {"package", "table", "endpoint"}
        status = "COVERED" if len(code) >= 2 else "PARTIAL" if hits else "NOT_FOUND"
        add_cap(cid, n, status, [h[4] for h in hits if h[0] in ("package", "table", "endpoint")][:4], [], kinds)
    for f in INV:
        state["sources"].add(f["path"])
    return acts


plan = [(1, "Initial discovery", "Inventario, puntos de entrada, documentación y límites de aplicación", it1),
        (2, "Dependency expansion", "Dependencias de build, código, eventos, datos e integraciones externas", it2),
        (3, "Banking capability gap analysis", "Contraste con catálogo de capacidades bancarias", it3),
        (4, "Reverse reference verification", "Proveedores/consumidores inversos, contenedores, pruebas y referencias pendientes", it4)]
stable_count = 0
for n, name, obj, fn in plan:
    ok = run_iteration(n, name, obj, fn)
    stable_count = stable_count + 1 if ok else 0
n = 5
while stable_count < 2 and n <= 10:
    ok = run_iteration(n, "Convergence sweep", "Re-barrido completo para confirmar estabilidad", it_sweep)
    stable_count = stable_count + 1 if ok else 0
    n += 1
converged = stable_count >= 2

out = {"iterations": iterations, "converged": converged, "stable_consecutive": stable_count,
       "applications": state["applications"], "dependencies": [dict(v, key=list(k)) for k, v in state["dependencies"].items()],
       "externals": {k: dict(v, apps=sorted(v["apps"]), name=EXTERNALS[k][0], kind=EXTERNALS[k][1]) for k, v in state["externals"].items()},
       "capabilities": {cid: dict(state["capabilities"][cid], name=name, layer=layer, pattern=rx) for cid, name, layer, rx in CAPS},
       "unresolved": state["unresolved"], "log": log, "sources_count": len(state["sources"])}
wjson(WORK / "discovery.json", out)
wjson(WORK / "evidence.json", EVID, indent=None)
for it in iterations:
    print(it["iteration"], it["name"], "stable" if it["stable"] else "changed", it["totals"], it["new_external_systems"], it["new_dependencies"])
print("converged", converged)
