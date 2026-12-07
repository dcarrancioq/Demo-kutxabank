"""Builds atomic, evidence-backed AS-IS SDD requirements and the evidence registry from WORK/extract.json."""
import re
import subprocess
from collections import defaultdict, Counter

from common import (APP_BY_ID, APPS, COMMIT, BRANCH, MAIN_REPO_URL, LOGICAL_REPO, TODAY, WORK, SRC, permalink, rjson, wjson,
                    app_for_path)
from extract import JavaFile

X = rjson(WORK / "extract.json")
LIT = rjson(WORK / "test_literals.json")


# --------------------------------------------------------------------------- evidence
class Evidence:
    def __init__(self):
        self.items = {}
        self.order = []

    def add(self, path, a=None, b=None, symbol=None, desc="", source_type="source_code", status="CONFIRMED", confidence="HIGH", section=None):
        key = (path, a, b, symbol)
        if key in self.items:
            return self.items[key]["evidence_id"]
        eid = f"EVD-{len(self.order) + 1:06d}"
        ext = path.rsplit(".", 1)[-1] if "." in path else ""
        st = source_type
        if st == "source_code":
            st = {"xml": "liquibase_changelog" if "/db/changelog/" in path else "xml_configuration", "properties": "configuration",
                  "yml": "configuration", "yaml": "configuration", "avsc": "interface_contract", "md": "documentation",
                  "adoc": "documentation", "gradle": "build_manifest", "feature": "test_specification"}.get(ext, "source_code")
        rec = {"evidence_id": eid, "source_type": st, "repository_url": MAIN_REPO_URL, "logical_repository": LOGICAL_REPO, "commit": COMMIT,
               "branch": BRANCH, "file_path": path, "symbol": symbol, "line_start": a, "line_end": b or a, "section": section,
               "permalink": permalink(path, a, b), "description": desc[:400], "extraction_date": TODAY, "status": status,
               "confidence": confidence, "application_id": app_for_path(path)[0]}
        self.items[key] = rec
        self.order.append(rec)
        return eid


EV = Evidence()


def cref(path, a, b=None, symbol=None):
    return {"file": path, "symbol": symbol, "lines": f"{a}-{b or a}" if a else None, "url": permalink(path, a, b)}


def module_of(path):
    return path.split("/")[0]


# --------------------------------------------------------------------------- capabilities
CAP = {
    "portfolio/loanaccount": "Gestión de cuentas de préstamo", "portfolio/loanproduct": "Definición de productos de préstamo",
    "portfolio/delinquency": "Gestión de morosidad", "portfolio/collateral": "Gestión de garantías", "portfolio/collateralmanagement": "Gestión de garantías",
    "portfolio/interestpauses": "Pausas de interés", "portfolio/repaymentwithpostdatedchecks": "Reembolsos con cheques posfechados",
    "portfolio/floatingrates": "Tipos de interés flotantes", "portfolio/savings": "Gestión de cuentas de ahorro y depósito",
    "portfolio/interestratechart": "Tablas de tipos de interés de depósitos", "portfolio/client": "Gestión de clientes",
    "portfolio/group": "Gestión de grupos y centros", "portfolio/address": "Direcciones de clientes", "portfolio/note": "Notas",
    "portfolio/calendar": "Calendarios y reuniones", "portfolio/meeting": "Reuniones y asistencia", "portfolio/collectionsheet": "Hojas de cobro",
    "portfolio/search": "Búsqueda de entidades", "portfolio/charge": "Cargos y comisiones", "portfolio/tax": "Impuestos",
    "portfolio/rate": "Tipos (rates)", "portfolio/fund": "Fondos", "portfolio/paymenttype": "Tipos de pago", "portfolio/paymentdetail": "Detalles de pago",
    "portfolio/account": "Transferencias entre cuentas e instrucciones permanentes", "portfolio/transfer": "Transferencia de clientes entre oficinas",
    "portfolio/shareaccounts": "Cuentas de acciones", "portfolio/shareproducts": "Productos de acciones", "portfolio/accounts": "Cuentas de acciones",
    "portfolio/workingcapitalloan": "Préstamos de capital circulante", "portfolio/workingcapitalloanproduct": "Productos de capital circulante",
    "portfolio/workingcapitalloanbreach": "Incumplimientos de capital circulante", "portfolio/workingcapitalloannearbreach": "Pre-incumplimientos de capital circulante",
    "portfolio/loanorigination": "Originación de préstamos", "portfolio/accountdetails": "Resumen de cuentas de cliente",
    "accounting/glaccount": "Plan de cuentas contable", "accounting/journalentry": "Asientos contables", "accounting/rule": "Reglas contables",
    "accounting/closure": "Cierres contables", "accounting/accrual": "Devengos", "accounting/provisioning": "Provisiones por pérdidas",
    "accounting/financialactivityaccount": "Cuentas de actividad financiera", "accounting/producttoaccountmapping": "Mapeo producto-cuenta contable",
    "accounting/trialbalance": "Balance de comprobación", "accounting/retainedearning": "Resultados retenidos", "organisation/provisioning": "Provisiones por pérdidas",
    "organisation/office": "Gestión de oficinas", "organisation/staff": "Gestión de personal", "organisation/teller": "Gestión de cajas (tellers)",
    "organisation/holiday": "Festivos", "organisation/workingdays": "Días laborables", "organisation/monetary": "Monedas",
    "infrastructure/security": "Autenticación y seguridad", "useradministration": "Usuarios, roles y permisos", "infrastructure/codes": "Códigos y valores",
    "infrastructure/configuration": "Configuración global y servicios externos", "infrastructure/businessdate": "Fecha de negocio",
    "infrastructure/accountnumberformat": "Formato de número de cuenta", "infrastructure/entityaccess": "Acceso a entidades por oficina",
    "infrastructure/dataqueries": "Informes y datatables", "infrastructure/report": "Informes", "infrastructure/reportmailingjob": "Envío programado de informes",
    "adhocquery": "Consultas ad-hoc", "infrastructure/campaigns": "Campañas SMS/email", "infrastructure/sms": "Mensajería SMS",
    "infrastructure/gcm": "Notificaciones push", "notification": "Notificaciones", "infrastructure/documentmanagement": "Gestión documental",
    "infrastructure/contentstore": "Almacenamiento de contenidos", "infrastructure/bulkimport": "Importación masiva",
    "infrastructure/creditbureau": "Buró de crédito", "infrastructure/hooks": "Webhooks", "infrastructure/event": "Eventos de negocio",
    "infrastructure/jobs": "Planificación de jobs", "infrastructure/springbatch": "Particionado Spring Batch", "cob": "Close-of-Business",
    "infrastructure/survey": "Encuestas", "spm": "Encuestas SPM", "interoperation": "Interoperabilidad de pagos", "investor": "Propietarios externos de activos",
    "batch": "API Batch", "commands": "Procesamiento de comandos", "command": "Procesamiento de comandos tipado", "template": "Plantillas de documentos",
    "infrastructure/core": "Infraestructura común", "infrastructure/cache": "Caché",
}


def capability(path, app_id):
    m = re.search(r"org/apache/fineract/(.+)/[^/]+$", path or "")
    if m:
        rel = m.group(1)
        best = None
        for k in CAP:
            if rel == k or rel.startswith(k + "/"):
                if best is None or len(k) > len(best):
                    best = k
        if best:
            return CAP[best]
    return APP_BY_ID[app_id][2]


# --------------------------------------------------------------------------- java linking
_jf = {}


def jfile(p):
    if p not in _jf:
        _jf[p] = JavaFile(p)
    return _jf[p]


IMPLS = defaultdict(list)
CLASS_PATH = {}
for c in X["classes"]:
    CLASS_PATH.setdefault(c["name"], c["path"])
    for i in re.split(r"[,\s]+", re.sub(r"<[^>]*>", "", c["implements"] or "")):
        if i:
            IMPLS[i].append(c["path"])

REPO_ENTITY = {}
for c in X["classes"]:
    if "Repository" in (c["extends"] or "") + (c["implements"] or ""):
        try:
            m = re.search(r"(?:Jpa|Crud)Repository<\s*(\w+)", (SRC / c["path"]).read_text(errors="ignore"))
        except OSError:
            m = None
        if m:
            REPO_ENTITY[c["name"]] = m.group(1)
for c in X["classes"]:
    if c["name"].endswith("RepositoryWrapper"):
        REPO_ENTITY.setdefault(c["name"], c["name"].replace("RepositoryWrapper", ""))
ENTITY_TABLE = {e["class"]: e["table"] for e in X["entities"] if e["table"]}


def field_types(jf):
    res = {}
    for l in jf.lines:
        m = re.match(r"\s*(?:private|protected|public)?\s*(?:final\s+)?([A-Z]\w*)(?:<[^>]*>)?\s+(\w+)\s*;", l)
        if m:
            res[m.group(2)] = m.group(1)
    return res


THROWS_BY_FILE = defaultdict(list)
for t in X["throws"]:
    THROWS_BY_FILE[t["file"]].append(t)


def analyse_service(path, call):
    """Resolve 'field.method' from class at path into service impl body facts."""
    if not call or "." not in call:
        return None
    fld, meth = call.split(".", 1)
    jf = jfile(path)
    typ = field_types(jf).get(fld)
    if not typ:
        return None
    impls = IMPLS.get(typ) or ([CLASS_PATH[typ]] if typ in CLASS_PATH else [])
    if not impls:
        return {"service_type": typ, "method": meth}
    ip = impls[0]
    ij = jfile(ip)
    b = ij.method_body(meth)
    if not b:
        return {"service_type": typ, "impl": ip, "method": meth}
    a, e, body = b
    ft = field_types(ij)
    validators, repos, others = [], [], []
    for m in re.finditer(r"(?:this\.)?(\w+)\.(\w+)\(", body):
        t = ft.get(m.group(1))
        if not t:
            continue
        if t.endswith(("Validator", "Deserializer", "DataValidator")):
            validators.append((t, m.group(2)))
        elif "Repository" in t:
            repos.append((t, m.group(2)))
        elif t.endswith(("Service", "ServiceImpl", "Helper", "Assembler", "Processor", "Calculator")):
            others.append((t, m.group(2)))
    events = sorted(set(re.findall(r"new (\w+BusinessEvent)\(", body)))
    throws = [t for t in THROWS_BY_FILE.get(ip, []) if a <= t["line"] <= e]
    trx = None
    for k in range(a - 2, max(0, a - 6), -1):
        if "@Transactional" in ij.lines[k]:
            trx = ij.lines[k].strip()
    if not trx and "@Transactional" in "\n".join(ij.lines[:max(0, ij.classes[0]["line"] if ij.classes else 0)]):
        trx = "@Transactional (nivel de clase)"
    return {"service_type": typ, "impl": ip, "impl_class": ij.classes[0]["name"] if ij.classes else typ, "method": meth, "lines": [a, e],
            "validators": sorted(set(validators)), "repositories": sorted(set(repos)), "collaborators": sorted(set(others))[:15],
            "events": events, "throws": throws, "transactional": trx}


# --------------------------------------------------------------------------- requirement factory
REQS = []
FIELDS = ["functional_description", "module", "component", "capability", "actors", "trigger", "preconditions", "inputs", "constraints",
          "processing_logic", "decision_rules", "business_rules", "data_operations", "integrations", "outputs", "state_transitions",
          "postconditions", "side_effects", "alternative_flows", "exception_flows", "error_handling", "security_rules",
          "transaction_boundary", "dependencies", "acceptance_criteria", "test_scenarios", "existing_test_evidence", "evidence_ids",
          "code_references", "status", "confidence", "knowledge_gaps"]

BACKOFFICE = "Usuario back-office autenticado del tenant (p. ej. oficial de préstamos, cajero o administrador; SECURITY.md §2) mediante un cliente de la API REST"


def R(app, rtype, title, sort_key, **kw):
    r = {"requirement_id": None, "application_id": app, "application_name": APP_BY_ID[app][2], "type": rtype, "title": title[:240],
         "_sort": sort_key}
    for f in FIELDS:
        r[f] = kw.pop(f, None)
    r.update(kw)
    r.setdefault("status", "CONFIRMED")
    if r["status"] is None:
        r["status"] = "CONFIRMED"
    if r["confidence"] is None:
        r["confidence"] = "HIGH" if r["status"] == "CONFIRMED" else "MEDIUM"
    for f in ("alternative_flows", "side_effects", "state_transitions", "integrations"):
        if r[f] in (None, [], ""):
            r[f] = "NOT_IDENTIFIED: no se observa en la evidencia vinculada (la ausencia de evidencia no implica ausencia)."
    if r["knowledge_gaps"] in (None, []):
        r["knowledge_gaps"] = ["Comportamiento en producción, volumetría y SLA: NOT_ACCESSIBLE (sin acceso a entornos)."]
    if not r["existing_test_evidence"]:
        r["existing_test_evidence"] = "NOT_IDENTIFIED: no se localizó un literal coincidente en pruebas; las pruebas descritas son especificación, no ejecución."
    REQS.append(r)
    return r


def test_ref(*lits):
    for l in lits:
        if l and l in LIT:
            p, ln = LIT[l].split("#L")
            return f"CONFIRMED (no ejecutado): literal «{l}» presente en {p}:{ln}"
    return None


def fmt_checks(checks):
    return "; ".join(c["check"] + (f"({c['args']})" if c["args"] else "") for c in checks)


CHECK_TXT = {"notNull": "obligatorio (no nulo)", "notBlank": "obligatorio y no vacío", "ignoreIfNull": "opcional (se valida sólo si se informa)",
             "notExceedingLengthOf": "longitud máxima {0}", "integerGreaterThanZero": "entero > 0", "longGreaterThanZero": "entero largo > 0",
             "positiveAmount": "importe positivo", "zeroOrPositiveAmount": "importe ≥ 0", "integerZeroOrGreater": "entero ≥ 0",
             "inMinMaxRange": "rango [{0}]", "isOneOfTheseValues": "valor en {{{0}}}", "isOneOfTheseStringValues": "valor en {{{0}}}",
             "isOneOfEnumValues": "valor del enumerado {0}", "validateDateAfter": "fecha posterior a {0}", "validateDateBefore": "fecha anterior a {0}",
             "validateDateAfterOrEqual": "fecha ≥ {0}", "validateDateBeforeOrEqual": "fecha ≤ {0}", "notGreaterThanMax": "≤ {0}",
             "notLessThanMin": "≥ {0}", "isValidRecurringRule": "regla de recurrencia válida", "arrayNotEmpty": "lista no vacía",
             "matchesRegularExpression": "cumple expresión regular {0}", "longZeroOrGreater": "entero largo ≥ 0", "trueOrFalseRequired": "booleano obligatorio",
             "validateForBooleanValue": "booleano válido", "scaleNotGreaterThan": "escala decimal ≤ {0}", "integerSameAsNumber": "entero",
             "integerInMultiplesOfNumber": "múltiplo de {0}", "notExceedingLengthOfDecimal": "longitud decimal ≤ {0}", "value": ""}


def human_checks(checks):
    out = []
    for c in checks:
        t = CHECK_TXT.get(c["check"])
        out.append(t.format(c["args"]) if t else f"{c['check']}({c['args']})")
    return ", ".join(x for x in out if x)


# --------------------------------------------------------------------------- 1. commands (FR)
perm_seed = {}
for s in X["seed_data"].get("m_permission", []):
    v = s["values"]
    if s["op"] == "insert" and v.get("code"):
        perm_seed.setdefault(v["code"], s)
builders_by_cmd = defaultdict(list)
for name, b in X["command_builder"].items():
    builders_by_cmd[(b["entity"], b["action"])].append((name, b))
ep_by_builder = defaultdict(list)
for e in X["endpoints"]:
    for b in e["builders"]:
        ep_by_builder[b].append(e)

VAL_INDEX = defaultdict(list)  # (class, method) -> validation records
for v in X["validations"]:
    VAL_INDEX[(v["class"], v["method"])].append(v)

cmd_req_index = {}
for h in sorted(X["command_handlers"], key=lambda h: (h["app_id"], h["path"])):
    app = h["app_id"]
    ent, act = h["entity"], h["action"]
    svc = analyse_service(h["path"], h["service_call"])
    evid = [EV.add(h["path"], h["line"], (h["body"] or [h["line"]])[-1] if h["body"] else None, h["class"],
                   f"Handler de comando {h['style']} {ent or ''}/{act or ''}")]
    refs = [cref(h["path"], h["line"], h["body"][1] if h["body"] else None, h["class"])]
    endpoints, bnames = [], []
    if h["style"] == "legacy":
        for bn, b in builders_by_cmd.get((ent, act), []):
            bnames.append(bn)
            evid.append(EV.add(b["path"], b["line"], b["end"], f"CommandWrapperBuilder.{bn}", f"Construcción de comando {ent}/{act}, href {b['href']}"))
            for e in ep_by_builder.get(bn, []):
                endpoints.append(e)
    else:
        req = h.get("request")
        for e in X["endpoints"]:
            if e["typed_dispatch"] and e["app_id"] == app and req and req.replace("Request", "").lower()[:12] in (e["java_method"] + e["path"]).lower():
                endpoints.append(e)
    for e in endpoints[:6]:
        evid.append(EV.add(e["file"], e["line"], e["end"], f"{e['class']}.{e['java_method']}", f"Endpoint {e['method']} {e['path']}"))
    perm_code = f"{act}_{ent}" if ent and act else None
    ps = perm_seed.get(perm_code)
    if ps:
        evid.append(EV.add(ps["file"], ps["line"], None, "m_permission:" + perm_code, f"Permiso {perm_code} sembrado (maker-checker={ps['values'].get('can_maker_checker')})"))
    rules, valids, events, repos, trx = [], [], [], [], None
    if svc and svc.get("lines"):
        evid.append(EV.add(svc["impl"], svc["lines"][0], svc["lines"][1], f"{svc['impl_class']}.{svc['method']}", "Lógica de servicio de escritura"))
        refs.append(cref(svc["impl"], svc["lines"][0], svc["lines"][1], f"{svc['impl_class']}.{svc['method']}"))
        for t in svc["throws"]:
            rules.append(t)
        for vc, vm in svc["validators"]:
            valids += VAL_INDEX.get((vc, vm), [])
        events, repos, trx = svc["events"], svc["repositories"], svc["transactional"]
    title_ent = (ent or (h.get("request") or h["class"]).replace("Request", "")).replace("_", " ").title()
    desc = (f"El sistema debe ejecutar la acción «{act}» sobre la entidad «{ent}» mediante el comando procesado por {h['class']}"
            if h["style"] == "legacy" else
            f"El sistema debe procesar la petición tipada {h.get('request')} (respuesta {h.get('response')}) mediante {h['class']} despachado por CommandDispatcher")
    if svc and svc.get("method"):
        desc += f", delegando en {svc.get('impl_class', svc['service_type'])}.{svc['method']}"
    desc += "."
    eps_txt = [f"{e['method']} /api{e['path']}" + (f" (command={','.join(e['command_values'][:6])})" if e["command_values"] else "") for e in endpoints[:6]]
    r = R(app, "FR", f"{act or 'Procesar'} {title_ent}" if h["style"] == "legacy" else f"Procesar {h.get('request') or h['class']}",
          (h["path"], h["line"]),
          functional_description=desc, module=module_of(h["path"]), component=h["class"], capability=capability(h["path"], app),
          actors=[BACKOFFICE, "Aprobador maker-checker cuando el permiso lo requiere" if ps and ps["values"].get("can_maker_checker") == "true" else None],
          trigger=("Petición HTTP: " + "; ".join(eps_txt)) if eps_txt else ("Comando enviado al pipeline (endpoint no resuelto estáticamente)" if h["style"] == "legacy" else "Petición tipada vía CommandDispatcher"),
          preconditions=["Tenant resuelto por la cabecera Fineract-Platform-TenantId (SECURITY.md §5)", "Usuario autenticado",
                         f"Usuario con permiso {perm_code} (o ALL_FUNCTIONS)" if perm_code else "Permiso según configuración del handler tipado"],
          inputs=("Cuerpo JSON del comando; campos validados: " + ", ".join(sorted({v['parameter'] for v in valids})[:60])) if valids else "Cuerpo JSON del comando (campos no resueltos estáticamente en el servicio)",
          constraints=[f"{v['parameter']}: {human_checks(v['checks'])}" for v in valids[:40]] or None,
          processing_logic=[f"1. El recurso REST construye el comando ({', '.join(bnames) or 'typed'}).",
                            "2. El pipeline de comandos registra el comando (m_portfolio_command_source) y evalúa maker-checker.",
                            f"3. {h['class']} invoca {svc.get('impl_class', '?')}.{svc.get('method', '?')}." if svc else f"3. {h['class']} procesa el comando.",
                            f"4. Validaciones: {', '.join(f'{a}.{b}' for a, b in svc['validators'])}." if svc and svc.get("validators") else "4. Validaciones: ver requisitos FLD/VAL del componente.",
                            f"5. Persistencia mediante {', '.join(f'{a}.{b}' for a, b in repos)}." if repos else "5. Persistencia: no resuelta estáticamente en el método principal."],
          decision_rules=[f"Si {t['condition']} → {t['exception']} ({t['code']})" for t in rules if t["condition"]][:25] or None,
          business_rules=None,
          data_operations=[f"{a}.{b} → entidad {REPO_ENTITY.get(a, '?')} / tabla {ENTITY_TABLE.get(REPO_ENTITY.get(a, ''), 'UNKNOWN')}" for a, b in repos] or None,
          integrations=[f"Evento de negocio {ev}" for ev in events] or None,
          outputs="CommandProcessingResult (JSON con resourceId, entityId, changes) en la respuesta HTTP" if h["style"] == "legacy" else f"Respuesta tipada {h.get('response')}",
          side_effects=[f"Publicación del evento {ev} (outbox de eventos externos si está habilitado)" for ev in events] or None,
          exception_flows=[f"{t['exception']} → HTTP {t['http_status'] or 'según mapper'}: {t['code']}" for t in rules][:25] or None,
          error_handling="Excepciones de dominio → 403, no encontrado → 404, validación → 400 (exception mappers de fineract-core).",
          security_rules=[f"Permiso {perm_code}" + (f"; maker-checker habilitable (can_maker_checker={ps['values'].get('can_maker_checker')})" if ps else " (no localizado en semillas Liquibase)")] if perm_code else None,
          transaction_boundary=trx or ("Transacción gestionada por el pipeline de comandos (SynchronousCommandProcessingService)" if h["style"] == "legacy" else "UNKNOWN"),
          dependencies=[f"{a}.{b}" for a, b in ((svc or {}).get("collaborators") or [])][:12] or None,
          acceptance_criteria=[f"Given un usuario autenticado con permiso {perm_code or 'requerido'} y datos válidos, When envía {eps_txt[0] if eps_txt else 'el comando'}, Then el sistema ejecuta {act or h['class']} y devuelve un resultado de comando con el identificador del recurso.",
                               f"Given un usuario sin el permiso {perm_code or 'requerido'}, When envía la petición, Then el sistema responde 403 sin modificar datos."]
          + [f"Given {t['condition']}, When se ejecuta la acción, Then se rechaza con {t['exception']} ({t['code']})." for t in rules if t["condition"]][:6],
          test_scenarios=["Camino feliz con datos válidos", "Permiso ausente", "Validación de campos obligatorios"] + [f"Regla: {t['code']}" for t in rules if t["code"]][:6],
          existing_test_evidence=test_ref(perm_code, *(t["code"] for t in rules)),
          evidence_ids=evid, code_references=refs,
          endpoints=[f"{e['method']} {e['path']}" for e in endpoints], permission=perm_code, command_entity=ent, command_action=act,
          command_style=h["style"], linked_rule_lines=[f"{t['file']}:{t['line']}" for t in rules], linked_validation_lines=[f"{v['file']}:{v['line']}" for v in valids],
          events=events)
    cmd_req_index[(ent, act)] = r

# --------------------------------------------------------------------------- 2. endpoints (INT + FR consulta)
for e in sorted(X["endpoints"], key=lambda e: (e["app_id"], e["path"], e["method"])):
    app = e["app_id"]
    ev = EV.add(e["file"], e["line"], e["end"], f"{e['class']}.{e['java_method']}", f"Endpoint {e['method']} {e['path']} ({e['summary'] or ''})")
    cmds = [X["command_builder"][b] for b in e["builders"]]
    perm = e["permissions"] or [f"{c['action']}_{c['entity']}" for c in cmds]
    sec = (f"Permiso(s): {', '.join(perm)}" if perm else
           "Permiso no localizado en el recurso; posible verificación en servicio de lectura (UNKNOWN)" if e["method"] == "GET" else
           "Despacho tipado; autorización en handler/servicio" if e["typed_dispatch"] else "UNKNOWN")
    common_kw = dict(module=module_of(e["file"]), component=f"{e['class']}.{e['java_method']}", capability=capability(e["file"], app),
                     actors=[BACKOFFICE], evidence_ids=[ev], code_references=[cref(e["file"], e["line"], e["end"], f"{e['class']}.{e['java_method']}")],
                     security_rules=[sec, "Autenticación Basic u OAuth2 según fineract.security.*", "Cabecera Fineract-Platform-TenantId obligatoria"],
                     status="CONFIRMED" if perm or e["method"] != "GET" else "CONFIRMED", confidence="HIGH")
    R(app, "INT", f"API {e['method']} /api{e['path']}", (e["path"], e["method"]),
      functional_description=f"Contrato REST expuesto: {e['method']} /api{e['path']} — {e['summary'] or 'sin resumen OpenAPI'} (operationId {e['operation_id'] or 'N/D'}).",
      trigger="Petición HTTP del consumidor", inputs=(f"Query params: {', '.join(e['query_params'])}" if e["query_params"] else "Sin query params declarados") +
      ("; cuerpo JSON" if e["method"] in ("POST", "PUT", "PATCH") else ""),
      outputs="JSON (application/json) serializado por ToApiJsonSerializer / respuesta del comando",
      processing_logic=[f"Resuelve {len(cmds)} comando(s): " + ", ".join(f"{c['entity']}/{c['action']}" for c in cmds)] if cmds else
      (["Despacho tipado mediante CommandDispatcher"] if e["typed_dispatch"] else ["Lectura mediante servicio de consulta"]),
      decision_rules=[f"Parámetro command ∈ {{{', '.join(e['command_values'])}}} determina la transición/acción"] if e["command_values"] else None,
      error_handling="400 validación/JSON inválido, 401 no autenticado, 403 sin permiso o regla de dominio, 404 recurso inexistente, 409 bloqueo/concurrencia.",
      acceptance_criteria=[f"Given un consumidor autenticado del tenant con {sec}, When invoca {e['method']} /api{e['path']}, Then obtiene HTTP 200 con JSON conforme al contrato OpenAPI.",
                           "Given credenciales inválidas, When invoca el endpoint, Then obtiene HTTP 401."],
      test_scenarios=["Invocación válida", "Sin autenticación", "Sin permiso", "Recurso inexistente"],
      existing_test_evidence=test_ref(e["operation_id"]), interface={"protocol": "HTTPS/REST", "method": e["method"], "path": "/api" + e["path"],
                                                                     "operation_id": e["operation_id"], "tag": e["tag"], "permissions": perm,
                                                                     "query_params": e["query_params"], "command_values": e["command_values"],
                                                                     "typed_dispatch": e["typed_dispatch"]}, **common_kw)
    if e["method"] == "GET":
        R(app, "FR", f"Consultar: {e['summary'] or e['path']}", (e["path"], "GET"),
          functional_description=f"El sistema debe permitir {('«' + e['summary'] + '»') if e['summary'] else 'la consulta'} mediante GET /api{e['path']}." +
          (f" {e['description'][:300]}" if e["description"] else ""),
          trigger=f"GET /api{e['path']}", preconditions=["Usuario autenticado del tenant", sec],
          inputs=f"Parámetros de ruta/consulta: {', '.join(e['query_params']) or 'sólo ruta'}", outputs="Representación JSON de la(s) entidad(es) consultadas",
          processing_logic=["Valida permiso de lectura", "Recupera datos mediante servicio de lectura (JdbcTemplate/JPA)", "Serializa con filtros de campos solicitados"],
          data_operations=["Lectura (sin modificación de datos)"], transaction_boundary="Lectura (readOnly cuando el servicio lo declara)",
          acceptance_criteria=[f"Given datos existentes y permiso de lectura, When se invoca GET /api{e['path']}, Then se devuelve la información solicitada sin modificar el estado.",
                               "Given un identificador inexistente, When se consulta, Then se devuelve 404 (si aplica)."],
          test_scenarios=["Consulta con datos", "Consulta sin permiso", "Identificador inexistente"], **common_kw)

# --------------------------------------------------------------------------- 3. validations (FLD + VAL)
fld = defaultdict(list)
for v in X["validations"]:
    fld[(v["app_id"], v["class"], v["parameter"])].append(v)
for (app, cls, param), vs in sorted(fld.items(), key=lambda kv: kv[0]):
    evs = [EV.add(v["file"], v["line"], v["end"], f"{v['class']}.{v['method']}", f"Validación de «{param}»: {fmt_checks(v['checks'])}") for v in vs[:8]]
    allchecks = []
    for v in vs:
        for c in v["checks"]:
            if c not in allchecks:
                allchecks.append(c)
    mandatory = any(c["check"] in ("notNull", "notBlank", "arrayNotEmpty", "trueOrFalseRequired") for c in allchecks)
    R(app, "FLD", f"Campo «{param}» ({cls})", (cls, param),
      functional_description=f"El campo de entrada «{param}» validado por {cls} debe cumplir: {human_checks(allchecks) or 'sin restricciones explícitas'}.",
      module=module_of(vs[0]["file"]), component=cls, capability=capability(vs[0]["file"], app), actors=[BACKOFFICE],
      inputs=f"Expresión de valor: {vs[0]['value_expr']}", constraints=[f"{c['check']}({c['args']})" for c in allchecks],
      field={"name": param, "mandatory": "YES" if mandatory else ("CONDITIONAL" if any(v["condition"] for v in vs) else "NO/UNKNOWN"),
             "constraints": human_checks(allchecks), "validated_in": sorted({f"{v['class']}.{v['method']}" for v in vs}),
             "conditional_on": sorted({v["condition"] for v in vs if v["condition"]})[:5]},
      error_handling="Errores acumulados en DataValidatorBuilder y lanzados como PlatformApiDataValidationException (HTTP 400) con código validation.msg.<recurso>.<campo>.<regla>.",
      acceptance_criteria=[f"Given una petición donde «{param}» incumple «{human_checks([c])}», When se valida, Then se responde 400 con error del parámetro «{param}»." for c in allchecks[:4]]
      + ([f"Given una petición sin «{param}», When se valida, Then se responde 400 (campo obligatorio)."] if mandatory else []),
      test_scenarios=[f"Valor límite para {c['check']}" for c in allchecks[:5]],
      existing_test_evidence=test_ref(param if len(param) > 6 else None), evidence_ids=evs,
      code_references=[cref(v["file"], v["line"], v["end"], f"{v['class']}.{v['method']}") for v in vs[:8]])
for v in sorted(X["validations"], key=lambda v: (v["app_id"], v["file"], v["line"])):
    ev = EV.add(v["file"], v["line"], v["end"], f"{v['class']}.{v['method']}", f"Validación de «{v['parameter']}»: {fmt_checks(v['checks'])}")
    R(v["app_id"], "VAL", f"Validar «{v['parameter']}»: {human_checks(v['checks'])[:120]}", (v["file"], v["line"]),
      functional_description=f"En {v['class']}.{v['method']} el parámetro «{v['parameter']}» debe validarse como: {human_checks(v['checks'])}" +
      (f", sólo cuando se cumple la condición `{v['condition']}`" if v["condition"] else "") + ".",
      module=module_of(v["file"]), component=f"{v['class']}.{v['method']}", capability=capability(v["file"], v["app_id"]), actors=[BACKOFFICE],
      trigger=f"Invocación de {v['class']}.{v['method']} al procesar una petición", inputs=f"{v['parameter']} = {v['value_expr']}",
      constraints=[f"{c['check']}({c['args']})" for c in v["checks"]], decision_rules=[v["condition"]] if v["condition"] else None,
      processing_logic=[f"Sentencia: {v['statement'][:400]}"],
      error_handling="Se añade ApiParameterError a la lista; al final se lanza PlatformApiDataValidationException (400).",
      acceptance_criteria=[f"Given «{v['parameter']}» que incumple {c['check']}{('(' + c['args'] + ')') if c['args'] else ''}, When se ejecuta {v['method']}, Then se registra un error de validación para «{v['parameter']}»." for c in v["checks"][:3]],
      test_scenarios=["Valor válido", "Valor que incumple cada restricción"], evidence_ids=[ev],
      code_references=[cref(v["file"], v["line"], v["end"], f"{v['class']}.{v['method']}")], existing_test_evidence=None)
for f in sorted(X["fail_codes"], key=lambda f: (f["app_id"], f["file"], f["line"])):
    ev = EV.add(f["file"], f["line"], None, f"{f['class']}.{f['method']}", f"Validación con código {f['code']}")
    R(f["app_id"], "VAL", f"Validación con código «{f['code']}»", (f["file"], f["line"]),
      functional_description=f"{f['class']}.{f['method']} debe rechazar la petición con el código «{f['code']}»" + (f" para el parámetro «{f['parameter']}»" if f["parameter"] else "") +
      (f" cuando `{f['condition']}`" if f["condition"] else "") + ".", module=module_of(f["file"]), component=f"{f['class']}.{f['method']}",
      capability=capability(f["file"], f["app_id"]), actors=[BACKOFFICE], decision_rules=[f["condition"]] if f["condition"] else None,
      error_handling=f"Código de error {f['code']} → PlatformApiDataValidationException (400)",
      acceptance_criteria=[f"Given {f['condition'] or 'la condición de error'}, When se valida la petición, Then se devuelve 400 con el código {f['code']}."],
      test_scenarios=[f"Provocar {f['code']}"], existing_test_evidence=test_ref(f["code"]), evidence_ids=[ev],
      code_references=[cref(f["file"], f["line"], None, f"{f['class']}.{f['method']}")])

# --------------------------------------------------------------------------- 4. business rules / errors
for t in sorted(X["throws"], key=lambda t: (t["app_id"], t["file"], t["line"])):
    a = t["condition_line"] or t["line"]
    ev = EV.add(t["file"], a, t["end"], f"{t['class']}.{t['method']}", f"{t['exception']} ({t['code']}) si {t['condition'] or 'N/D'}")
    is_rule = t["category"] in ("DOMAIN_RULE",) or (t["category"] == "VALIDATION" and not t["class"].endswith(("Validator", "Deserializer")))
    rtype = "BR" if is_rule else "ERR"
    cond = t["condition"] or "condición no determinable estáticamente (UNKNOWN)"
    R(t["app_id"], rtype, (f"Regla: {t['code'] or t['exception']}" if is_rule else f"Error {t['exception']}" + (f" ({t['code']})" if t["code"] else ""))[:200],
      (t["file"], t["line"]),
      functional_description=(f"En {t['class']}.{t['method']}, cuando `{cond}`, el sistema debe impedir la operación lanzando {t['exception']}"
                              + (f" con código «{t['code']}»" if t["code"] else "") + (f" y mensaje «{t['message']}»" if t["message"] else "") + "."),
      module=module_of(t["file"]), component=f"{t['class']}.{t['method']}", capability=capability(t["file"], t["app_id"]),
      actors=[BACKOFFICE if not t["class"].endswith(("Tasklet", "Step", "Job")) else "Proceso batch/COB"],
      trigger=f"Ejecución de {t['class']}.{t['method']}", decision_rules=[cond], business_rules=[f"{t['code'] or t['exception']}: {cond}"] if is_rule else None,
      exception_flows=[f"{t['exception']} → HTTP {t['http_status'] or 'determinado por mapper/DefaultExceptionMapper'}"],
      error_handling=f"Categoría {t['category']}; HTTP {t['http_status'] or 'UNKNOWN'}; argumentos: {t['args'][:200]}",
      acceptance_criteria=[f"Given {cond}, When se ejecuta {t['method']}, Then la operación se rechaza con {t['exception']}" + (f" ({t['code']})" if t["code"] else "") +
                           " y no se confirman cambios en la transacción.", f"Given que no se cumple `{cond}`, When se ejecuta, Then esta regla no bloquea la operación."],
      test_scenarios=["Condición verdadera → rechazo", "Condición falsa → continúa"], existing_test_evidence=test_ref(t["code"]),
      status="CONFIRMED" if t["condition"] else "INFERRED", confidence="HIGH" if t["condition"] else "MEDIUM",
      evidence_ids=[ev], code_references=[cref(t["file"], a, t["end"], f"{t['class']}.{t['method']}")],
      rule={"exception": t["exception"], "category": t["category"], "code": t["code"], "condition": t["condition"], "http_status": t["http_status"]})

for name, exc in sorted(X["exceptions"].items(), key=lambda kv: (kv[1]["app_id"], kv[0])):
    ev = EV.add(exc["path"], exc["line"], None, name, f"Excepción {name} ({exc['category']}, HTTP {exc['http_status']})")
    codes = [c["code"] for c in exc["constructors"]]
    R(exc["app_id"], "ERR", f"Catálogo de error {name}", ("~exc", name),
      functional_description=f"El sistema debe señalizar la situación «{name}» como error de categoría {exc['category']} mapeado a HTTP {exc['http_status']} (vía {exc['mapped_via']})"
      + (f", con códigos: {', '.join(sorted(set(codes))[:8])}" if codes else "") + ".",
      module=module_of(exc["path"]), component=name, capability=capability(exc["path"], exc["app_id"]), actors=["Consumidor de la API"],
      outputs="Cuerpo de error JSON (ApiGlobalErrorResponse: developerMessage, httpStatusCode, defaultUserMessage, userMessageGlobalisationCode, errors[])",
      error_handling=f"Jerarquía: {' → '.join([name] + exc['ancestors'][:5])}",
      acceptance_criteria=[f"Given que se lanza {name}, When el mapper la procesa, Then la respuesta tiene HTTP {exc['http_status']} y el código global correspondiente."],
      test_scenarios=["Provocar la excepción y comprobar código HTTP y cuerpo"], existing_test_evidence=test_ref(*codes),
      evidence_ids=[ev] + [EV.add(exc["path"], c["line"], None, name + ".<init>", f"Código {c['code']}") for c in exc["constructors"][:4]],
      code_references=[cref(exc["path"], exc["line"], None, name)], error={"codes": codes, "http_status": exc["http_status"], "category": exc["category"]})

# Loan lifecycle state machine
for t in X["loan_state_machine"]:
    ev = EV.add(t["file"], t["line"], t["line"] + 2, "DefaultLoanLifecycleStateMachine.getNextStatus", f"Transición {t['event']}: {t['from']} → {t['to']}")
    frm = (t["from"] if isinstance(t["from"], list) else [t["from"]]) or ["estado determinado por lógica condicional (ver código)"]
    t = dict(t, to=t["to"] or "estado calculado por lógica condicional (ver código)")
    R("APP-006", "BR", f"Transición de estado de préstamo {t['event']}", ("~sm", t["line"]),
      functional_description=f"Ante el evento {t['event']}, un préstamo en estado {' / '.join(frm)} debe pasar a {t['to']}; desde otros estados el evento no provoca esta transición.",
      module="fineract-loan", component="DefaultLoanLifecycleStateMachine", capability="Ciclo de vida del préstamo", actors=["Motor de dominio de préstamos"],
      state_transitions=[f"{x} --{t['event']}--> {t['to']}" for x in frm], decision_rules=[f"estado actual ∈ {frm}"],
      acceptance_criteria=[f"Given un préstamo en estado {frm[0]}, When ocurre {t['event']}, Then el estado resultante es {t['to']} y se publica LoanStatusChangedBusinessEvent cuando corresponde."],
      test_scenarios=["Transición válida", "Evento desde estado no permitido (sin transición)"],
      existing_test_evidence="CONFIRMED (no ejecutado): fineract-provider/src/test/java/org/apache/fineract/portfolio/loanaccount/domain/DefaultLoanLifecycleStateMachineTest.java",
      evidence_ids=[ev], code_references=[cref(t["file"], t["line"], t["line"] + 2, "DefaultLoanLifecycleStateMachine")])

# --------------------------------------------------------------------------- 5. data (DATA)
def raw_sql_create(name):
    """Tables created by raw <sql> changesets (e.g. Spring Batch DDL) are not parsed as createTable."""
    p = subprocess.run(["git", "-C", str(SRC), "grep", "-n", "-i", "-P", rf"CREATE TABLE\s+{re.escape(name)}\b", "--", "*/db/changelog/*"],
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        f, ln, _ = line.split(":", 2)
        return {"file": f, "line": int(ln), "changeset": "sql"}
    return None


ent_by_table = defaultdict(list)
for e in X["entities"]:
    if e["table"]:
        ent_by_table[e["table"]].append(e)
for t in sorted(X["tables"], key=lambda t: (t["app_id"], t["name"])):
    ents = ent_by_table.get(t["name"], [])
    app = ents[0]["app_id"] if ents else t["app_id"]
    cl = t["created"] or (t["history"][0] if t["history"] else None) or raw_sql_create(t["name"])
    evs = []
    if cl:
        evs.append(EV.add(cl["file"], cl["line"], None, "table:" + t["name"], f"Definición Liquibase de {t['name']} (changeset {cl['changeset']})"))
    for e in ents[:2]:
        evs.append(EV.add(e["path"], e["line"], None, e["class"], f"Entidad JPA {e['class']} → {t['name']}"))
    pk = [c["name"] for c in t["columns"] if c["pk"]]
    R(app, "DATA", f"Tabla {t['name']}" + (f" (entidad {ents[0]['class']})" if ents else ""), ("~tbl", t["name"]),
      functional_description=f"El sistema debe persistir la información de «{t['name']}» con {len(t['columns'])} columnas" +
      (f", clave primaria {', '.join(pk)}" if pk else "") + (f", {len(t['fks'])} claves foráneas" if t["fks"] else "") +
      (f", mapeada por la entidad JPA {', '.join(e['class'] for e in ents)}" if ents else ", sin entidad JPA localizada (acceso JDBC o tabla técnica)") + ".",
      module=module_of(cl["file"]) if cl else None, component=ents[0]["class"] if ents else t["name"], capability=capability(ents[0]["path"], app) if ents else APP_BY_ID[app][2],
      actors=["Servicios de la aplicación (JPA/JDBC)"],
      data_operations=[f"{c['name']} {c['type']}" + (" NOT NULL" if c["nullable"] is False else "") + (" PK" if c["pk"] else "") + (f" DEFAULT {c['default']}" if c["default"] else "") for c in t["columns"]][:200],
      constraints=[f"FK {f['columns']} → {f['ref_table']}({f['ref_columns']})" for f in t["fks"]] + [f"UNIQUE {u['columns']}" for u in t["uniques"]],
      dependencies=sorted({f["ref_table"] for f in t["fks"]}),
      acceptance_criteria=[f"Given el esquema del tenant migrado por Liquibase, When se inspecciona {t['name']}, Then existen las columnas y restricciones descritas."],
      test_scenarios=["Verificación de esquema tras migración Liquibase"], evidence_ids=evs,
      code_references=([cref(cl["file"], cl["line"], None, "table:" + t["name"])] if cl else []) + [cref(e["path"], e["line"], None, e["class"]) for e in ents[:2]],
      table={"name": t["name"], "schema": t["schema"], "columns": t["columns"], "fks": t["fks"], "uniques": t["uniques"], "indexes": t["indexes"],
             "entities": [e["class"] for e in ents], "changes": len(t["history"])},
      status="CONFIRMED", confidence="HIGH" if ents else "MEDIUM")
for e in sorted(X["entities"], key=lambda e: (e["app_id"], e["class"])):
    if e["table"] and any(t["name"] == e["table"] for t in X["tables"]):
        continue
    ev = EV.add(e["path"], e["line"], None, e["class"], f"{e['kind']} {e['class']} (tabla {e['table']})")
    R(e["app_id"], "DATA", f"Estructura {e['kind']} {e['class']}", ("~ent", e["class"]),
      functional_description=f"El sistema define la estructura de datos {e['class']} ({e['kind']})" + (f" sobre la tabla {e['table']}, no localizada en los changelogs procesados" if e["table"] else "") +
      f", con {len(e['fields'])} atributos persistentes.", module=module_of(e["path"]), component=e["class"], capability=capability(e["path"], e["app_id"]),
      actors=["Servicios JPA"], data_operations=[f"{f['name']}: {f['java_type']}" + (f" → {f['column']}" if f["column"] else "") for f in e["fields"]][:120],
      acceptance_criteria=[f"Given la entidad {e['class']}, When se persiste, Then sus atributos se almacenan según el mapeo JPA."],
      evidence_ids=[ev], code_references=[cref(e["path"], e["line"], None, e["class"])], status="CONFIRMED" if e["kind"] != "entity" else "CONFLICTING" if e["table"] else "CONFIRMED",
      knowledge_gaps=["Tabla declarada en @Table no encontrada entre los changelogs Liquibase procesados (posible creación en otro changelog, vista o nombre dinámico)."] if e["table"] else None)

# --------------------------------------------------------------------------- 6. batch (BAT)
job_seed = {}
for s in X["seed_data"].get("job", []):
    if s["op"] == "insert":
        job_seed.setdefault(s["values"].get("name"), s)
for j in X["jobs"]:
    evs = [EV.add(j["file"], j["line"], None, "JobName." + j["enum"], f"Job {j['display_name']}")]
    for p, ln in j["references"][:4]:
        evs.append(EV.add(p, ln, None, "JobName." + j["enum"], "Configuración/uso del job"))
    s = job_seed.get(j["display_name"])
    if s:
        evs.append(EV.add(s["file"], s["line"], None, "job:" + j["display_name"], f"Alta del job con cron {s['values'].get('cron_expression')}"))
    R(j["app_id"], "BAT", f"Job «{j['display_name']}» ({j['enum']})", ("~job", j["enum"]),
      functional_description=f"El sistema debe ejecutar el job «{j['display_name']}» ({j['enum']})" +
      (f", planificado por defecto con cron «{s['values'].get('cron_expression')}» y activo={s['values'].get('is_active')}" if s else ", sin semilla Liquibase localizada para su planificación por defecto") + ".",
      module=module_of(j["references"][0][0]) if j["references"] else "fineract-core", component=j["enum"],
      capability=capability(j["references"][0][0], j["app_id"]) if j["references"] else "Planificación de jobs",
      actors=["Planificador (Quartz/Spring Batch)", "Administrador vía /v1/jobs (ejecución manual)"],
      trigger=f"Cron {s['values'].get('cron_expression')}" if s else "Planificador o ejecución manual",
      processing_logic=[f"Configuración Spring Batch en {p}:{ln}" for p, ln in j["references"][:3]],
      transaction_boundary="Por step/chunk de Spring Batch", error_handling="Errores registrados en job_run_history / tablas BATCH_*; reintento según configuración",
      acceptance_criteria=[f"Given el job {j['enum']} habilitado, When se alcanza su planificación o se ejecuta manualmente, Then se procesa y se registra la ejecución en el historial."],
      test_scenarios=["Ejecución manual vía API de jobs", "Ejecución planificada"], existing_test_evidence=test_ref(j["display_name"], j["enum"]),
      evidence_ids=evs, code_references=[cref(j["file"], j["line"], None, "JobName." + j["enum"])], job=j["enum"],
      operations={"cron": s["values"].get("cron_expression") if s else None, "active_by_default": s["values"].get("is_active") if s else None})
step_seed = defaultdict(list)
for s in X["seed_data"].get("m_batch_business_steps", []):
    if s["op"] == "insert":
        step_seed[s["values"].get("step_name")].append(s)
for st in sorted(X["cob_steps"], key=lambda s: (s["app_id"], s["enum"])):
    evs = [EV.add(st["file"], st["line"], None, st["class"], f"Paso COB {st['enum']}")]
    if st["execute"]:
        evs.append(EV.add(st["file"], st["execute"][0], st["execute"][1], st["class"] + ".execute", "Lógica del paso"))
    for s in step_seed.get(st["enum"], [])[:2]:
        evs.append(EV.add(s["file"], s["line"], None, "m_batch_business_steps:" + st["enum"], f"Orden {s['values'].get('step_order')} en {s['values'].get('job_name')}"))
    R(st["app_id"], "BAT", f"Paso COB {st['enum']}", ("~cob", st["enum"]),
      functional_description=f"Durante el Close-of-Business el sistema debe ejecutar el paso «{st['name']}» ({st['enum']}) implementado por {st['class']} ({st['interface']})" +
      (f"; configuración por defecto: " + ", ".join(f"{s['values'].get('job_name')} orden {s['values'].get('step_order')}" for s in step_seed.get(st['enum'], [])) if step_seed.get(st["enum"]) else "; no se localizó orden por defecto en semillas (configurable en m_batch_business_steps)") + ".",
      module=module_of(st["file"]), component=st["class"], capability="Close-of-Business", actors=["Job COB (Spring Batch, particionado)"],
      trigger="Ejecución del job COB para cada cuenta del lote", processing_logic=[f"{st['class']}.execute (líneas {st['execute']})"] if st["execute"] else None,
      transaction_boundary="Chunk del step COB; bloqueo de cuenta durante el procesamiento (m_loan_account_locks / equivalentes)",
      acceptance_criteria=[f"Given una cuenta elegible y el paso {st['enum']} configurado, When se ejecuta el COB, Then se aplica la lógica del paso y la cuenta se libera al finalizar."],
      test_scenarios=["Cuenta elegible", "Error en paso → cuenta bloqueada con error registrado"], existing_test_evidence=test_ref(st["enum"]),
      evidence_ids=evs, code_references=[cref(st["file"], st["line"], None, st["class"])])

# --------------------------------------------------------------------------- 7. events / avro (INT)
EVENT_DOMAIN = {"loan": "APP-006", "savings": "APP-009", "client": "APP-005", "group": "APP-005", "centers": "APP-005", "deposit": "APP-009",
                "fixeddeposit": "APP-009", "recurringdeposit": "APP-009", "share": "APP-010", "workingcapitalloan": "APP-008", "journalentry": "APP-011",
                "office": "APP-004", "staff": "APP-004", "document": "APP-019", "investor": "APP-021", "loanproduct": "APP-006", "batch": "APP-014",
                "accounting": "APP-011", "dataqueries": "APP-018", "charge": "APP-013", "account": "APP-012"}
for ev_ in sorted(X["events"], key=lambda e: e["type"]):
    m = re.search(r"/business/domain/(\w+)/", ev_["file"])
    app = EVENT_DOMAIN.get(m.group(1), ev_["app_id"]) if m else ev_["app_id"]
    eid = EV.add(ev_["file"], ev_["line"], None, ev_["class"], f"Evento de negocio {ev_['type']}")
    R(app, "INT", f"Evento de negocio {ev_['type']}", ("~evt", ev_["type"]),
      functional_description=f"El sistema debe emitir el evento de negocio «{ev_['type']}» ({ev_['class']}, extiende {ev_['extends']}) para notificar a suscriptores internos y, si está habilitado, a consumidores externos vía outbox (m_external_event) y Kafka/JMS.",
      module=module_of(ev_["file"]), component=ev_["class"], capability="Eventos de negocio", actors=["Sistemas consumidores downstream", "Listeners internos"],
      trigger="Operación de negocio que invoca BusinessEventNotifierService", outputs="Mensaje Avro MessageV1 con payload serializado del dato de negocio",
      integrations=["APP-015 Eventos de negocio externos (transporte)", "EXT-KAFKA / EXT-ACTIVEMQ (si están habilitados)"],
      security_rules=["Publicación configurable por tipo (m_external_event_configuration)"],
      acceptance_criteria=[f"Given eventos externos habilitados y el tipo {ev_['type']} activo, When ocurre la operación, Then se persiste en m_external_event y se publica al broker configurado."],
      test_scenarios=["Evento habilitado", "Evento deshabilitado"], existing_test_evidence=test_ref(ev_["type"]), evidence_ids=[eid],
      code_references=[cref(ev_["file"], ev_["line"], None, ev_["class"])], interface={"protocol": "Evento Avro (Kafka/JMS)", "event_type": ev_["type"]})
for a in sorted(X["avro"], key=lambda a: (a["namespace"] or "", a["name"] or "")):
    eid = EV.add(a["file"], 1, None, f"{a['namespace']}.{a['name']}", f"Esquema Avro {a['name']}")
    R("APP-015", "INT", f"Contrato Avro {a['namespace']}.{a['name']}", ("~avro", a["file"]),
      functional_description=f"El sistema define el contrato Avro «{a['namespace']}.{a['name']}» ({a['type']}) con {len(a['fields'])} campos" + (f" / {len(a['symbols'] or [])} símbolos" if a.get("symbols") else "") + " para la serialización de eventos externos.",
      module="fineract-avro-schemas", component=a["name"], capability="Eventos de negocio", actors=["Consumidores de eventos"],
      outputs=[f"{f['name']}: {f['type']}" for f in a["fields"]][:80], acceptance_criteria=["Given un evento serializado, When el consumidor usa este esquema, Then puede deserializar todos los campos."],
      evidence_ids=[eid], code_references=[cref(a["file"], 1, None, a["name"])], interface={"protocol": "Avro schema", "schema": f"{a['namespace']}.{a['name']}"})

# --------------------------------------------------------------------------- 8. external integrations (INT)
EXT_APPS = defaultdict(set)
for k, v in X["integration_hits"].items():
    by_app = defaultdict(list)
    for h in v["hits"]:
        if "/src/main/" in h["file"] or h["file"].startswith(("docker", "kubernetes")) or h["file"].endswith(".properties"):
            by_app[h["app_id"]].append(h)
    for app, hs in by_app.items():
        EXT_APPS[k].add(app)
        evs = [EV.add(h["file"], h["line"], None, k, h["text"][:200]) for h in hs[:6]]
        R(app, "INT", f"Integración con {v['name']}", ("~ext", k),
          functional_description=f"La aplicación interactúa con «{v['name']}» ({k}); evidencias en {len(hs)} fichero(s): " + ", ".join(sorted({h['file'].split('/')[-1] for h in hs})[:8]) + ".",
          module=module_of(hs[0]["file"]), component=hs[0]["file"].split("/")[-1], capability="Integración externa", actors=["Sistema externo " + k],
          integrations=[k], status="CONFIRMED" if any(h["file"].endswith(".java") for h in hs) else "INFERRED",
          acceptance_criteria=[f"Given la integración {k} configurada, When se ejecuta el flujo asociado, Then el intercambio se realiza con el sistema externo y los errores se registran."],
          knowledge_gaps=["Endpoints reales, credenciales y SLA del sistema externo: NOT_ACCESSIBLE."], evidence_ids=evs,
          code_references=[cref(h["file"], h["line"], None, k) for h in hs[:6]], interface={"protocol": "externo", "system": k})

# --------------------------------------------------------------------------- 9. permissions (AUTH)
ENT_APP = {}
for h in X["command_handlers"]:
    if h["entity"]:
        ENT_APP.setdefault(h["entity"], h["app_id"])
GROUP_APP = {"portfolio": "APP-005", "transaction_loan": "APP-006", "transaction_savings": "APP-009", "accounting": "APP-011", "authorisation": "APP-002",
             "configuration": "APP-001", "organisation": "APP-004", "report": "APP-018", "datatable": "APP-018", "jobs": "APP-014", "special": "APP-001",
             "SURVEY": "APP-024", "externalservices": "APP-001", "transaction_share": "APP-010", "collection_sheet": "APP-005", "xbrlmapping": "APP-018"}
seen_perm = set()
for s in X["seed_data"].get("m_permission", []):
    v = s["values"]
    code = v.get("code")
    if s["op"] != "insert" or not code or code in seen_perm:
        continue
    seen_perm.add(code)
    app = ENT_APP.get(v.get("entity_name")) or GROUP_APP.get(v.get("grouping"), "APP-002")
    eid = EV.add(s["file"], s["line"], None, "m_permission:" + code, f"Permiso {code} ({v.get('grouping')})")
    R(app, "AUTH", f"Permiso {code}", ("~perm", code),
      functional_description=f"El sistema debe exigir el permiso «{code}» (agrupación {v.get('grouping')}, entidad {v.get('entity_name')}, acción {v.get('action_name')}) para la operación correspondiente; maker-checker habilitable={v.get('can_maker_checker')}.",
      module="fineract-provider", component="m_permission", capability="Usuarios, roles y permisos", actors=["Administrador de seguridad (asignación a roles)", BACKOFFICE],
      security_rules=[f"Código {code}", "Los roles con ALL_FUNCTIONS / ALL_FUNCTIONS_READ heredan el permiso (convención de la plataforma)"],
      related_command=cmd_req_index.get((v.get("entity_name"), v.get("action_name")), {}).get("title") if cmd_req_index.get((v.get("entity_name"), v.get("action_name"))) else None,
      acceptance_criteria=[f"Given un usuario cuyo rol no incluye {code}, When intenta la operación {v.get('action_name')} sobre {v.get('entity_name')}, Then recibe 403.",
                           f"Given un usuario con {code}, When realiza la operación, Then se autoriza" + (" (sujeta a aprobación si maker-checker está activo)." if v.get("can_maker_checker") == "true" else ".")],
      test_scenarios=["Rol con permiso", "Rol sin permiso"], existing_test_evidence=test_ref(code), evidence_ids=[eid],
      code_references=[cref(s["file"], s["line"], None, "m_permission:" + code)], permission=code)

# --------------------------------------------------------------------------- 10. security mechanisms (SEC)
SEC_DESC = {
    "basic_auth": ("APP-002", "Autenticación HTTP Basic por tenant", "El sistema debe autenticar peticiones mediante HTTP Basic asociado al tenant cuando fineract.security.basicauth.enabled=true (valor por defecto)."),
    "oauth2_resource_server": ("APP-002", "Autenticación OAuth2/JWT", "El sistema debe validar tokens JWT de un IdP externo cuando fineract.security.oauth2.enabled=true."),
    "two_factor": ("APP-002", "Segundo factor de autenticación", "El sistema debe soportar 2FA (entrega de OTP por SMS/email) cuando fineract.security.2fa.enabled=true."),
    "csrf": ("APP-002", "Configuración CSRF", "La cadena de seguridad declara explícitamente la política CSRF de la API."),
    "password_encoder": ("APP-002", "Cifrado de contraseñas", "El sistema debe almacenar contraseñas de usuario mediante un PasswordEncoder."),
    "password_policy": ("APP-002", "Política de contraseñas", "El sistema debe validar contraseñas conforme a la política activa (m_password_validation_policy)."),
    "cors": ("APP-002", "Política CORS", "El sistema debe aplicar la configuración CORS fineract.security.cors.* (por defecto orígenes, métodos y cabeceras «*» con credenciales)."),
    "tenant_header": ("APP-001", "Resolución de tenant", "El sistema debe resolver el tenant de cada petición mediante la cabecera Fineract-Platform-TenantId y enrutar a su esquema/BD."),
    "sql_validation": ("APP-018", "Validación SQL de informes/datatables", "El sistema debe validar fragmentos SQL suministrados (informes, filtros de datatables) mediante el validador SQL."),
    "data_access_by_office": ("APP-002", "Acceso a datos por jerarquía de oficina", "El sistema debe restringir el acceso a datos según la jerarquía de oficina del usuario."),
    "maker_checker": ("APP-003", "Maker-checker", "El sistema debe retener comandos sujetos a maker-checker hasta su aprobación por un usuario distinto con permiso CHECKER."),
    "audit_log": ("APP-003", "Auditoría de comandos", "El sistema debe registrar cada comando de escritura (usuario, fecha, JSON, resultado) en m_portfolio_command_source."),
    "login_lockout": ("APP-002", "Bloqueo de cuenta de usuario", "El sistema debe considerar el estado de bloqueo/no expiración de la cuenta de usuario en la autenticación."),
    "password_expiry": ("APP-002", "Caducidad de contraseña", "El sistema debe forzar el cambio de contraseña cuando la política de expiración lo exige (salvo usuarios con password_never_expires)."),
    "instance_mode": ("APP-001", "Modo de instancia (read/write/batch)", "El sistema debe restringir operaciones según el modo de instancia configurado (lectura, escritura, batch manager/worker)."),
    "actuator": ("APP-001", "Exposición de endpoints de gestión", "El sistema expone endpoints Actuator según management.endpoints.*."),
    "rate_limit": ("APP-001", "Limitación de tasa", "Se localizan referencias a limitación de tasa en el código."),
}
markers = defaultdict(list)
for m in X["security_markers"]:
    markers[m["marker"]].append(m)
for k, (app, title, desc) in SEC_DESC.items():
    ms = markers.get(k, [])
    if not ms:
        R(app, "SEC", title, ("~sec", k), functional_description=desc + " No se localizó evidencia en el código con el patrón de búsqueda aplicado.",
          status="UNKNOWN", confidence="LOW", capability="Autenticación y seguridad", actors=["Plataforma"],
          knowledge_gaps=["Patrón sin coincidencias; verificar manualmente. SECURITY.md §9 declara que la limitación de tasa no la provee Fineract." if k == "rate_limit" else "Sin coincidencias en el patrón de búsqueda."],
          acceptance_criteria=["Pendiente de validación"], evidence_ids=[], code_references=[])
        continue
    evs = [EV.add(m["file"], m["line"], None, k, m["text"]) for m in ms[:6]]
    R(app, "SEC", title, ("~sec", k), functional_description=desc + f" Evidencias en {len(ms)} fichero(s).", module=module_of(ms[0]["file"]),
      component=ms[0]["file"].split("/")[-1], capability="Autenticación y seguridad", actors=["Plataforma de seguridad", BACKOFFICE],
      security_rules=[m["text"] for m in ms[:5]], acceptance_criteria=[f"Given la configuración por defecto, When se invoca la API, Then el mecanismo «{title}» se aplica según lo descrito."],
      test_scenarios=["Configuración por defecto", "Configuración alternativa (flags)"], evidence_ids=evs, code_references=[cref(m["file"], m["line"], None, k) for m in ms[:6]])

# --------------------------------------------------------------------------- 11. transactions (TRX)
for t in sorted(X["transactional"], key=lambda t: (t["app_id"], t["file"])):
    write = [m for m in t["methods"] if "readOnly = true" not in m["annotation"] and "readOnly=true" not in m["annotation"]]
    if not write:
        continue
    evs = [EV.add(t["file"], m["line"], None, f"{t['class']}.{m['method']}", m["annotation"]) for m in write[:8]]
    R(t["app_id"], "TRX", f"Límite transaccional de {t['class']}", ("~trx", t["file"]),
      functional_description=f"Las operaciones {', '.join(m['method'] for m in write[:12])}{'…' if len(write) > 12 else ''} de {t['class']} deben ejecutarse atómicamente dentro de una transacción Spring (@Transactional), revirtiendo todos los cambios ante excepción no controlada.",
      module=module_of(t["file"]), component=t["class"], capability=capability(t["file"], t["app_id"]), actors=["Servicio de aplicación"],
      transaction_boundary="; ".join(f"{m['method']}: {m['annotation']}" for m in write[:10]),
      acceptance_criteria=[f"Given un fallo durante {write[0]['method']}, When se lanza una excepción runtime, Then no persiste ningún cambio parcial."],
      test_scenarios=["Fallo intermedio con rollback"], evidence_ids=evs, code_references=[cref(t["file"], m["line"], None, f"{t['class']}.{m['method']}") for m in write[:8]])

# --------------------------------------------------------------------------- 12. configuration (CFG / NFR)
PROP_APP = [("fineract.security", "APP-002"), ("fineract.events", "APP-015"), ("fineract.content", "APP-019"), ("fineract.partitioned-job", "APP-014"),
            ("fineract.remote-job-message-handler", "APP-014"), ("fineract.job", "APP-014"), ("fineract.loan", "APP-006"), ("fineract.savings", "APP-009"),
            ("fineract.report", "APP-018"), ("fineract.notification", "APP-017"), ("fineract.sms", "APP-017"), ("fineract.idempotency", "APP-003"),
            ("fineract.command", "APP-003"), ("fineract.cob", "APP-014"), ("fineract.query", "APP-018"), ("fineract.api", "APP-001"),
            ("fineract.investor", "APP-021"), ("fineract.module.investor", "APP-021"), ("fineract.sampling", "APP-001"), ("fineract.module", "APP-001"),
            ("fineract.workingcapital", "APP-008"), ("fineract.bulk", "APP-020"), ("resilience4j", "APP-001"), ("spring.kafka", "APP-015")]
NFR_PAT = re.compile(r"pool|timeout|retry|thread|chunk|partition-size|poll-interval|cache|limit|max|min|leak|queue-capacity|buffer|batch-size|wait|interval|backoff|attempt", re.I)
seen_keys = set()
r4j = defaultdict(list)
for p in sorted(X["properties"], key=lambda p: (p["file"], p["line"])):
    if p["key"] in seen_keys:
        continue
    seen_keys.add(p["key"])
    if p["key"].startswith("resilience4j.retry.instances."):
        r4j[p["key"].split(".")[3]].append(p)
        continue
    app = next((a for pre, a in PROP_APP if p["key"].startswith(pre)), p["app_id"])
    rtype = "NFR" if NFR_PAT.search(p["key"]) else "CFG"
    eid = EV.add(p["file"], p["line"], None, p["key"], f"{p['key']}={p['value'][:150]}")
    R(app, rtype, f"Propiedad {p['key']}", ("~prop", p["key"]),
      functional_description=f"El comportamiento asociado a «{p['key']}» debe ser configurable; valor por defecto declarado: «{p['value'][:200]}»" +
      (f"; sobrescribible mediante la variable de entorno {', '.join(p['env_vars'])}" if p["env_vars"] else "") + ".",
      module=module_of(p["file"]), component=p["file"].split("/")[-1], capability="Configuración de plataforma", actors=["Operador/DevOps"],
      inputs=", ".join(p["env_vars"]) or None, acceptance_criteria=[f"Given la variable {p['env_vars'][0] if p['env_vars'] else p['key']} definida, When arranca la aplicación, Then se aplica el valor configurado."],
      evidence_ids=[eid], code_references=[cref(p["file"], p["line"], None, p["key"])], configuration={"key": p["key"], "default": p["value"], "env_vars": p["env_vars"]})
for inst, ps in sorted(r4j.items()):
    evs = [EV.add(p["file"], p["line"], None, p["key"], f"{p['key']}={p['value'][:100]}") for p in ps[:10]]
    R("APP-001", "NFR", f"Política de reintentos resilience4j «{inst}»", ("~r4j", inst),
      functional_description=f"La operación protegida por la instancia de reintento «{inst}» debe reintentarse según: " + "; ".join(f"{p['key'].split('.', 4)[-1]}={p['value'][:80]}" for p in ps[:12]) + ".",
      module="fineract-provider", component="application.properties", capability="Resiliencia", actors=["Plataforma"],
      acceptance_criteria=[f"Given un fallo transitorio en la operación «{inst}», When se produce, Then se reintenta conforme a la política y, agotados los intentos, se propaga el error."],
      evidence_ids=evs, code_references=[cref(p["file"], p["line"], None, p["key"]) for p in ps[:10]])
cfg_seen = set()
for s in X["seed_data"].get("c_configuration", []):
    v = s["values"]
    nm = v.get("name")
    if s["op"] != "insert" or not nm or nm in cfg_seen:
        continue
    cfg_seen.add(nm)
    app = "APP-006" if "loan" in nm or "repayment" in nm or "delinquen" in nm else "APP-009" if "saving" in nm or "deposit" in nm else \
        "APP-011" if "account" in nm and "number" not in nm else "APP-015" if "event" in nm else "APP-002" if "password" in nm or "maker" in nm else "APP-001"
    eid = EV.add(s["file"], s["line"], None, "c_configuration:" + nm, f"Configuración global {nm}")
    R(app, "CFG", f"Configuración global «{nm}»", ("~gcfg", nm),
      functional_description=f"El sistema debe disponer del parámetro global «{nm}» ({v.get('description') or 'sin descripción'}); valor inicial={v.get('value')}, habilitado={v.get('enabled')}, trap-door={v.get('is_trap_door')}.",
      module="fineract-provider", component="c_configuration", capability="Configuración global y servicios externos", actors=["Administrador funcional"],
      acceptance_criteria=[f"Given el parámetro «{nm}» habilitado con un valor, When se ejecuta la funcionalidad dependiente, Then se aplica dicho valor; deshabilitado, se aplica el comportamiento por defecto."],
      evidence_ids=[eid], code_references=[cref(s["file"], s["line"], None, "c_configuration:" + nm)], existing_test_evidence=test_ref(nm),
      configuration={"key": nm, "default": v.get("value"), "enabled": v.get("enabled"), "trap_door": v.get("is_trap_door")})

# reports catalogue (FR in APP-018)
rep_seen = set()
for s in X["seed_data"].get("stretchy_report", []):
    v = s["values"]
    nm = v.get("report_name")
    if s["op"] != "insert" or not nm or nm in rep_seen:
        continue
    rep_seen.add(nm)
    eid = EV.add(s["file"], s["line"], None, "stretchy_report:" + nm, f"Informe {nm} ({v.get('report_type')})")
    R("APP-018", "FR", f"Informe «{nm}»", ("~rep", nm),
      functional_description=f"El sistema debe ofrecer el informe «{nm}» de tipo {v.get('report_type')} (categoría {v.get('report_category')}, subtipo {v.get('report_subtype')}); informe core={v.get('core_report')}, utilizable={v.get('use_report')}."
      + (f" Descripción: {v.get('description')}." if v.get("description") else ""),
      module="fineract-provider", component="stretchy_report", capability="Informes", actors=[BACKOFFICE],
      trigger="GET /api/v1/runreports/{reportName}", processing_logic=["Ejecución de SQL parametrizado (report_sql) o plugin Pentaho según report_type"],
      security_rules=["Permiso READ_<reportName> generado por informe (convención)", "SQL de informes es capacidad administrativa (SECURITY.md §9)"],
      acceptance_criteria=[f"Given un usuario con permiso de lectura del informe, When ejecuta «{nm}» con parámetros válidos, Then obtiene el resultado en el formato solicitado."],
      evidence_ids=[eid], code_references=[cref(s["file"], s["line"], None, "stretchy_report:" + nm)])

# --------------------------------------------------------------------------- 13. operations (OPS)
dep = defaultdict(list)
for d in X["deployment"]:
    dep[(d["kind"], d["file"])].append(d)
for (kind, f), ds in sorted(dep.items()):
    if kind in ("gha_action",):
        continue
    app = app_for_path(f)[0]
    evs = [EV.add(d["file"], d["line"], None, kind, d["value"]) for d in ds[:6]]
    R(app, "OPS", f"{kind.replace('_', ' ')}: {f}", ("~ops", f, kind),
      functional_description=f"El artefacto operativo {f} declara: " + "; ".join(d["value"] for d in ds[:8]) + ".",
      module=module_of(f), component=f.split("/")[-1], capability="Operación y despliegue", actors=["DevOps"],
      acceptance_criteria=[f"Given el artefacto {f.split('/')[-1]}, When se utiliza en el proceso de despliegue/CI, Then produce el resultado declarado."],
      evidence_ids=evs, code_references=[cref(d["file"], d["line"], None, kind) for d in ds[:6]])
gha = defaultdict(list)
for d in X["deployment"]:
    if d["kind"] == "gha_action":
        gha[d["file"]].append(d)
for f, ds in sorted(gha.items()):
    evs = [EV.add(d["file"], d["line"], None, d["value"], f"{d['value']}@{d['ref']}") for d in ds[:8]]
    R("APP-027", "OPS", f"Pipeline CI {f.split('/')[-1]}", ("~gha", f),
      functional_description=f"El pipeline {f} debe ejecutar las acciones: " + ", ".join(sorted({d['value'] for d in ds})) +
      f"; {sum(1 for d in ds if d['pinned_sha'])}/{len(ds)} referencias fijadas por SHA.", module=".github", component=f.split("/")[-1],
      capability="Integración y entrega continua", actors=["GitHub Actions"], acceptance_criteria=["Given un push/PR que dispara el workflow, When se ejecuta, Then completa todos los jobs declarados."],
      evidence_ids=evs, code_references=[cref(d["file"], d["line"], None, d["value"]) for d in ds[:8]])

# --------------------------------------------------------------------------- 14. UI (NOT_APPLICABLE)
sec_md_ev = EV.add("SECURITY.md", 47, 48, "§3 Out of scope", "Web UI y self-service son repositorios externos", source_type="documentation")
for a in APPS:
    R(a[0], "UI", "Pantallas de usuario", ("~ui",),
      functional_description="NOT_APPLICABLE: Fineract sólo expone API; la UI (openMF/web-app) y el self-service (openMF/selfservice-plugin) son repositorios externos no incluidos (SECURITY.md §3). No se especifican pantallas para evitar inventarlas.",
      status="NOT_APPLICABLE", confidence="HIGH", capability="Interfaz de usuario", actors=["N/A"], evidence_ids=[sec_md_ev],
      code_references=[cref("SECURITY.md", 47, 48, "§3")], acceptance_criteria=["NOT_APPLICABLE"],
      knowledge_gaps=["Pantallas, campos de UI y navegación pertenecen a repositorios externos NOT_ACCESSIBLE en este alcance."])

# --------------------------------------------------------------------------- numbering
order = Counter()
REQS.sort(key=lambda r: (r["application_id"], r["type"], str(r["_sort"])))
for r in REQS:
    k = (r["application_id"], r["type"])
    order[k] += 1
    r["requirement_id"] = f"{r['application_id']}-{r['type']}-{order[k]:04d}"
    del r["_sort"]
    r["actors"] = [a for a in (r["actors"] or []) if a]
    r["extraction_date"] = TODAY
    r["source_commit"] = COMMIT

# link BR/VAL ids into FR
line_to_id = {}
for r in REQS:
    if r["type"] in ("BR", "ERR", "VAL") and r["code_references"]:
        cr = r["code_references"][0]
        line_to_id[f"{cr['file']}:{cr['lines'].split('-')[0]}"] = r["requirement_id"]
        if r.get("rule"):
            pass
throw_line_ids = {}
for r in REQS:
    if r["type"] in ("BR", "ERR") and r.get("rule"):
        for cr in r["code_references"][:1]:
            throw_line_ids.setdefault(cr["file"], []).append((int(cr["lines"].split("-")[0]), int(cr["lines"].split("-")[1]), r["requirement_id"]))
for r in REQS:
    if r["type"] == "FR" and r.get("linked_rule_lines"):
        ids = []
        for fl in r["linked_rule_lines"]:
            f, ln = fl.rsplit(":", 1)
            for a, b, rid in throw_line_ids.get(f, []):
                if a <= int(ln) <= b:
                    ids.append(rid)
        r["business_rules"] = sorted(set(ids)) or None
    if r["type"] == "FR" and r.get("linked_validation_lines"):
        r["related_validations"] = sorted({line_to_id.get(x) for x in r["linked_validation_lines"] if line_to_id.get(x)})

wjson(WORK / "requirements.json", REQS, indent=None)
wjson(WORK / "evidence.json", EV.order, indent=None)
print(len(REQS), "requirements", len(EV.order), "evidence")
print(Counter(r["type"] for r in REQS))
print(Counter(r["application_id"] for r in REQS))
