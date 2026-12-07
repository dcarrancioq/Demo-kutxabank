"""Modelo funcional en lenguaje de negocio derivado de los requisitos AS-IS atómicos.

Cada requisito funcional (FR) se reescribe como «El <actor> puede <operación>» y se enriquece con
los datos de entrada (VAL/FLD), reglas (BR/ERR), permisos (AUTH), atomicidad (TRX), contrato (INT),
eventos y transiciones de estado observadas. Los IDs AS-IS se conservan sin cambios.
"""
import collections
import re

import glossary_es as G
import publish_asis as P
from extract import JavaFile
from functional_catalog import CONCEPT, CONFIG_HINT, NARRATIVE

CLASS_PATH, IMPLS = {}, collections.defaultdict(list)
for _c in P.X["classes"]:
    CLASS_PATH.setdefault(_c["name"], _c["path"])
    for _i in re.split(r"[,\s]+", re.sub(r"<[^>]*>", "", _c.get("implements") or "")):
        if _i:
            IMPLS[_i].append(_c["path"])
ENDP_FILE = {(e["class"], e["java_method"]): e["file"] for e in P.X["endpoints"]}
EP_BY_CMD = collections.defaultdict(list)
for _e in P.X["endpoints"]:
    for _b in _e.get("builders") or []:
        _cb = P.X["command_builder"].get(_b)
        if _cb:
            EP_BY_CMD[(_cb["entity"], _cb["action"])].append((_e["method"], "/api" + _e["path"]))
CMD_HREF = {}
for _b, _cb in P.X["command_builder"].items():
    _h = re.sub(r'"\s*\+\s*(\w+)\s*(?:\+\s*")?', lambda m: "{" + m.group(1) + "}", (_cb.get("href") or "").strip()).strip('"').split("?")[0]
    if _h.startswith("/"):
        CMD_HREF.setdefault((_cb["entity"], _cb["action"]), f"/api/v1{_h.rstrip('/')} (comando {_cb['action']}, CommandWrapperBuilder.{_b})")
_JF, _FT = {}, {}
SKIP_T = ("Repository", "PlatformSecurityContext", "FromJsonHelper", "BusinessEventNotifier", "ConfigurationDomainService", "JdbcTemplate", "Logger",
          "ExternalIdFactory", "CodeValueReadPlatformService", "ToApiJsonSerializer", "ApiRequestParameterHelper", "Context", "Mapper", "Serializer")


def _jf(path):
    if path not in _JF:
        try:
            _JF[path] = JavaFile(path)
        except Exception:  # noqa: BLE001
            _JF[path] = None
    return _JF[path]


def _ft(jf):
    if jf.path not in _FT:
        res = {}
        for ln in jf.lines:
            m = re.match(r"\s*(?:private|protected|public)?\s*(?:final\s+)?([A-Z]\w*)(?:<[^>]*>)?\s+(\w+)\s*;", ln)
            if m:
                res[m.group(2)] = m.group(1)
        _FT[jf.path] = res
    return _FT[jf.path]


def call_chain(starts, depth=3, limit=70):
    """Static call-graph walk (field calls resolved to implementations + same-class calls). Returns visited 'Class.method'."""
    seen, out, queue = set(), [], [(p, m, 0) for p, m in starts if p]
    while queue and len(out) < limit:
        path, meth, d = queue.pop(0)
        if (path, meth) in seen:
            continue
        seen.add((path, meth))
        jf = _jf(path)
        if not jf or not jf.classes:
            continue
        bodies = [jf.method_body(ln) for ln, n in jf.methods if meth == "*" or n == meth][:12]
        cname = jf.classes[0]["name"]
        names = {n for _, n in jf.methods}
        for b in bodies:
            if not b:
                continue
            a, e, body = b
            c = f"{cname}.{meth}" if meth != "*" else cname
            if c not in out:
                out.append(c)
            if d >= depth:
                continue
            ft = _ft(jf)
            for m in re.finditer(r"(?:this\.)?(\w+)\.(\w+)\(", body):
                t = ft.get(m.group(1))
                if not t or any(k in t for k in SKIP_T):
                    continue
                for ip in (IMPLS.get(t) or ([CLASS_PATH[t]] if t in CLASS_PATH else []))[:1]:
                    queue.append((ip, m.group(2), d + 1))
            for m in re.finditer(r"(?<![\w.])(\w+)\(", body):
                if m.group(1) in names and m.group(1) != meth:
                    queue.append((path, m.group(1), d + 1))
    return out

RBI = {r["requirement_id"]: r for r in P.R}
BY_COMP = collections.defaultdict(list)
for _r in P.R:
    BY_COMP[_r.get("component") or ""].append(_r)
AUTH_BY_PERM, AUTH_BY_APP_PERM = {}, {}
for _r in P.R:
    if _r["type"] == "AUTH" and _r.get("permission"):
        AUTH_BY_PERM.setdefault(_r["permission"], _r)
        AUTH_BY_APP_PERM.setdefault((_r["application_id"], _r["permission"]), _r)
INT_BY_SIG = {}
for _r in P.R:
    if _r["type"] == "INT" and _r["title"].startswith("API "):
        INT_BY_SIG.setdefault(_r["title"][4:].strip(), _r)
HAND_BY_CLASS = {h["class"]: h for h in P.X["command_handlers"]}
SM = collections.defaultdict(list)
for _t in P.X["loan_state_machine"]:
    SM[_t["event"]].append(_t)
ACTION_EVENT = {"APPROVE": ["LOAN_APPROVED"], "REJECT": ["LOAN_REJECTED"], "WITHDRAW": ["LOAN_WITHDRAWN"], "DISBURSE": ["LOAN_DISBURSED"],
                "DISBURSETOSAVINGS": ["LOAN_DISBURSED"], "DISBURSEWITHOUTAUTODOWNPAYMENT": ["LOAN_DISBURSED"], "APPROVALUNDO": ["LOAN_APPROVAL_UNDO"],
                "UNDOAPPROVAL": ["LOAN_APPROVAL_UNDO"], "DISBURSALUNDO": ["LOAN_DISBURSAL_UNDO"], "UNDODISBURSAL": ["LOAN_DISBURSAL_UNDO"],
                "WRITEOFF": ["WRITE_OFF_OUTSTANDING"], "UNDOWRITEOFF": ["WRITE_OFF_OUTSTANDING_UNDO"], "CREDITBALANCEREFUND": ["LOAN_CREDIT_BALANCE_REFUND"],
                "REPAYMENT": ["REPAID_IN_FULL", "LOAN_OVERPAYMENT"], "CHARGEBACK": ["LOAN_CHARGE_PAYMENT, LOAN_REPAYMENT_OR_WAIVER, LOAN_CHARGEBACK"],
                "PROPOSETRANSFER": ["LOAN_INITIATE_TRANSFER"], "REJECTTRANSFER": ["LOAN_REJECT_TRANSFER"], "WITHDRAWTRANSFER": ["LOAN_WITHDRAW_TRANSFER"],
                "ACCEPTTRANSFER": ["LOAN_COMPLETE_TRANSFER"], "CLOSEASRESCHEDULED": ["LOAN_RESCHEDULE"]}
PARAM_ES = {"offset": "desplazamiento de paginación", "limit": "número máximo de resultados", "orderBy": "campo de ordenación", "sortOrder": "sentido de ordenación",
            "sqlSearch": "criterio de búsqueda", "officeId": "oficina", "externalId": "identificador externo", "status": "estado", "fields": "campos a devolver",
            "associations": "información asociada a incluir", "exclude": "información a excluir", "template": "incluir datos de plantilla", "clientId": "cliente",
            "loanId": "préstamo", "groupId": "grupo", "staffId": "empleado", "savingsId": "cuenta de ahorro", "accountNo": "número de cuenta",
            "displayName": "nombre", "firstName": "nombre", "lastName": "apellidos", "legalForm": "forma jurídica", "fromDate": "fecha desde", "toDate": "fecha hasta",
            "dateFormat": "formato de fecha", "locale": "idioma/región", "glAccountId": "cuenta contable", "transactionId": "transacción", "entityId": "entidad",
            "productId": "producto", "paged": "paginación", "searchText": "texto de búsqueda", "underHierarchy": "jerarquía de oficinas", "type": "tipo",
            "resourceType": "tipo de recurso", "isTemplate": "plantilla", "command": "acción", "orphansOnly": "solo sin asignar", "loanOfficerId": "oficial de préstamos",
            "fromAccountId": "cuenta de origen", "toAccountId": "cuenta de destino", "currencyCode": "moneda", "manualEntriesOnly": "solo asientos manuales",
            "runningBalance": "saldo acumulado", "transactionDetails": "detalle de transacción", "parentId": "elemento padre", "usage": "uso", "disabled": "deshabilitados"}
GENERIC_VAL = "Si algún dato de entrada incumple sus validaciones, el sistema rechaza la petición y devuelve la lista completa de errores detectados (no se guarda ningún cambio)."
ENDP_RE = re.compile(r"\b(GET|POST|PUT|DELETE|PATCH) (/api/\S+)")


def ucfirst(s):
    return s[:1].upper() + s[1:] if s else s


def actor_for(a, hint=""):
    acts = NARRATIVE.get(a, {}).get("actors") or [("Usuario back-office", "")]
    h = (hint or "").lower().replace("_", "")
    operational = ("loancharge", "savingsaccountcharge", "clientcharge", "loanscharge", "loantransaction", "waivecharge", "loanapiresource", "loansapiresource",
                   "savingsaccountsapiresource", "commandhandler")
    if any(k in h for k in CONFIG_HINT) and not any(k in h for k in operational):
        adm = next((x[0] for x in acts if x[0].lower().startswith("administrador")), None)
        if adm:
            return adm
    return acts[0][0]


def lc(s):
    return s[:1].lower() + s[1:] if s and not s[:2].isupper() else s


def ident_es(name):
    """camelCase identifier → 'fecha de transacción (transactionDate)' when translatable."""
    t = G.toks(name)
    np, g, pl, unk = G.compound(t)
    if " ".join(t) in G.MW:
        return f"{G.MW[' '.join(t)][0]} («{name}»)"
    if any(x in G.PREP for x in t) and len(t) > 2:
        ph, unk = G.phrase(t)
        np = re.sub(r"\b(el|la|los|las) ", "", ph).replace(" del ", " de ").replace(" al ", " a ")
    if unk or not np:
        return f"«{name}»"
    return f"{np} («{name}»)"


COND_IS = {"active": "está activo", "not active": "no está activo", "closed": "está cerrado", "open": "está abierto", "pending": "está pendiente",
           "approved": "está aprobado", "disbursed": "está desembolsado", "charged off": "está dado de baja contable (charge-off)",
           "written off": "está pasado a fallido", "rejected": "está rechazado", "withdrawn": "está retirado", "deleted": "está eliminado",
           "empty": "está vacío", "blank": "está vacío", "submitted and pending approval": "está pendiente de aprobación", "overpaid": "está sobrepagado",
           "not submitted and pending approval": "no está pendiente de aprobación", "enabled": "está habilitado", "disabled": "está deshabilitado",
           "locked": "está bloqueado", "transfer in progress": "tiene una transferencia en curso", "multi disbursement loan": "es un préstamo de varios desembolsos",
           "interest recalculation enabled": "tiene habilitado el recálculo de intereses", "not active or": None}


def cond_es(cond):
    """Humanise simple Java conditions; returns None when not safely translatable."""
    if not cond:
        return None
    c = cond.strip()
    m = re.fullmatch(r"(\w+) == null", c)
    if m:
        return f"no se informa {ident_es(m.group(1))}"
    m = re.fullmatch(r"(\w+) != null", c)
    if m:
        return f"se informa {ident_es(m.group(1))}"
    m = re.fullmatch(r"DateUtils\.is(Before|After)\((\w+(?:\.\w+\(\))?), (\w+(?:\.\w+\(\))?)\)", c)
    if m:
        a, b = (re.sub(r"^get|\(\)$", "", x.split(".")[-1]) for x in (m.group(2), m.group(3)))
        return f"{ident_es(lc(a))} es {'anterior' if m.group(1) == 'Before' else 'posterior'} a {ident_es(lc(b))}"
    m = re.fullmatch(r"DateUtils\.isDateInTheFuture\((\w+)\)", c)
    if m:
        return f"{ident_es(m.group(1))} es una fecha futura"
    m = re.fullmatch(r"(!?)(\w+)\.is(\w+)\(\)", c)
    if m:
        neg, obj, st = m.groups()
        words = " ".join(G.toks(st))
        txt = COND_IS.get(words)
        if not txt:
            return None
        if neg:
            txt = txt.replace("está", "no está", 1) if not txt.startswith("no ") else txt[3:]
        np, g, pl, unk = G.compound(G.toks(obj))
        if unk or not np:
            return None
        if g == "f":
            txt = re.sub(r"o\b", "a", txt, count=1) if txt.split()[-1].endswith("o") else txt
        return f"{G.with_art(np, g, False)} {txt}"
    return None


def parse_rule(r):
    d = r.get("functional_description") or ""
    code = (re.search(r"código «(.*?)»", d) or [None, ""])[1]
    msg = (re.search(r"mensaje «(.*?)»", d) or [None, ""])[1]
    exc = (re.search(r"lanzando (\w+)", d) or [None, ""])[1]
    cat = (re.search(r"Categoría (\w+)", r.get("error_handling") or "") or [None, ""])[1]
    cond = (r.get("decision_rules") or [None])[0]
    return code, msg, exc, cat, cond


def ctx_of(comp):
    if not comp or "." not in comp:
        return ""
    meth = comp.split(".")[-1]
    txt, unk = G.method_phrase(meth)
    return "" if unk or txt.startswith("gestionar") else txt


def rule_text(r, with_ctx=True):
    """BR/ERR → regla en lenguaje de negocio."""
    code, msg, exc, cat, cond = parse_rule(r)
    if code == "validation.msg.validation.errors.exist" or (exc == "PlatformApiDataValidationException" and not msg):
        return GENERIC_VAL
    ctx = ctx_of(r.get("component")) if with_ctx else ""
    pre = f"Al {ctx}, " if ctx else ""
    ce = cond_es(cond)
    if cat == "NOT_FOUND" or exc.endswith("NotFoundException"):
        ent = G.entity_from_exception(exc) or "el elemento indicado"
        return ucfirst(f"{pre}si no se encuentra {ent} indicado/a, el sistema rechaza la operación indicando que no existe.")
    m2 = msg.strip(" :.")
    c2 = re.sub(r"^(error|validation)\.msg\.", "", code or "").replace(".", " ").replace("_", " ").strip()
    c2 = " ".join(" ".join(G.toks(w)) if re.search(r"[a-z][A-Z]", w) else w for w in c2.split())
    hm = m2 if len(m2) >= 20 and "%s" not in m2 and not m2.lower().endswith(" with id") else (c2 if len(c2) > len(m2) or "%s" in m2 else m2)
    hm = hm.replace("%s", "…")
    if cat in ("TECHNICAL", "EXTERNAL_OR_UNRESOLVED", "SERVICE_UNAVAILABLE", "DATA_INTEGRITY") and (len(hm) < 15 or " " not in hm):
        return None
    if ce:
        txt = f"{pre}si {ce}, el sistema rechaza la operación" + (f" con el aviso «{hm}»" if hm else "") + "."
    elif hm:
        txt = f"{pre}el sistema rechaza la operación cuando se da la situación «{hm}»."
    else:
        hx = " ".join(G.toks(re.sub(r"Exception$", "", exc))) if exc else "regla de dominio"
        txt = f"{pre}el sistema rechaza la operación por la regla «{hx}» ({exc})." if exc else f"{pre}el sistema rechaza la operación (regla de dominio)."
    if cat == "SECURITY":
        txt = txt.replace("rechaza la operación", "deniega el acceso")
    return ucfirst(txt)


def _pn(x):
    x = re.sub(r"^paramNameFor(\w)", lambda k: k.group(1).lower(), x)
    m = re.search(r"(\w+)\.getValue\(\)$", x)
    if m and m.group(1).isupper():
        return re.sub(r"_(\w)", lambda k: k.group(1).upper(), m.group(1).lower())
    x = x.split(".")[-1].replace("ParamName", "").replace("this.", "")
    x = re.sub(r"\.getValue\(\)$", "", x)
    return x


_SUBS = [
    (r'mustBeBlankWhenParameterProvided\(\s*([\w.]+)\s*,[^)]*\)', lambda m: f"debe quedar vacío si se informa «{_pn(m.group(1))}»"),
    (r'cantBeBlankWhenParameterProvidedIs\(\s*([\w.]+)\s*,\s*([^)]*)\)', lambda m: f"obligatorio cuando «{_pn(m.group(1))}» está informado" if _pn(m.group(1)) == _pn(m.group(2)).strip() else f"obligatorio cuando «{_pn(m.group(1))}» = {_pn(m.group(2)).strip()}"),
    (r'failWithCode(?:NoParameterAddedToErrorCode|AndMessage)?\(\s*"?([\w.]+)"?(?:\s*,\s*"([^"]*)"?)?[^)]*\)?', lambda m: f"regla «{m.group(2) or m.group(1)}»"),
    (r'notSameAsParameter\(\s*([\w.]+)[^)]*\)', lambda m: f"distinto de «{_pn(m.group(1))}»"),
    (r'jsonArrayNotEmpty\(\)', lambda m: "lista no vacía"),
    (r'validateCronExpression\(\)', lambda m: "expresión cron válida"),
    (r'(?:long|integer)GreaterThanNumber\(\s*([^)]*)\)', lambda m: f"> {m.group(1)}"),
    (r'inMinAndMaxAmountRange\([^)]*\)', lambda m: "importe dentro del mínimo y máximo"),
    (r'\{?([A-Z]\w+)\.integerValues\(\)\}?', lambda m: f"valores del catálogo {m.group(1)}"),
    (r'(\w+)\.class', lambda m: m.group(1)),
    (r'\b[A-Z]\w+\.([A-Z][A-Z0-9_]+)\.getValue\(\)', lambda m: m.group(1)),
    (r'DateUtils\.getBusinessLocalDate\(\)', lambda m: "la fecha de negocio"),
    (r'([A-Z]\w+)\.getMinValue\(\)', lambda m: "mínimo"), (r'([A-Z]\w+)\.getMaxValue\(\)', lambda m: "máximo"),
    (r'(\w+Type)\.(\w+)\.getValue\(\)', lambda m: m.group(2)),
]


def _clean_rule(x):
    for pat, rep in _SUBS:
        x = re.sub(pat, rep, x)
    return x


def _cond_val(r):
    d = r.get("functional_description") or ""
    m = re.search(r"con el código «(.*?)»(?: para el parámetro «(.*?)»)? cuando `(?:if \()?(.*?)\)? ?\{?`", d)
    if not m:
        return None
    code, par, cond = m.groups()
    ce = cond_es(cond.strip().rstrip(") {")) if cond else None
    txt = f"se rechaza con «{code}»" + (f" si {ce}" if ce else "")
    return par, txt


def val_text(r):
    """VAL/FLD → «campo»: restricción."""
    f, t = _val_text(r)
    if not f:
        cv = _cond_val(r)
        if cv:
            return cv
    if f:
        f = _pn(f) if ("." in f or f.endswith("ParamName") or f.startswith("paramNameFor")) else f
    return f, _clean_rule(t) if t else t


def _val_text(r):
    t = r["title"]
    m = re.match(r"Validar «(.+?)»: (.+)", t)
    if m:
        return m.group(1), m.group(2)
    m = re.match(r"Campo «(.+?)»", t)
    if m:
        rest = (re.search(r"debe cumplir: (.+?)\.?$", r.get("functional_description") or "") or [None, ""])[1]
        return m.group(1), rest
    return None, r.get("functional_description") or t


def auth_text(r):
    perm = r.get("permission") or ""
    rc = r.get("related_command") or ""
    op = ""
    if rc and " " in rc:
        act, ent = rc.split(" ", 1)
        op, unk = G.action_phrase(act, ent.upper())
        op = "" if unk else op
    mc = "habilitable=true" in (r.get("functional_description") or "")
    txt = f"Solo los usuarios cuyo rol incluye el permiso «{perm}» (o ALL_FUNCTIONS) pueden {op or 'ejecutar la operación asociada'}."
    if mc:
        txt += " La operación admite aprobación por un segundo usuario (maker-checker) si se activa para este permiso."
    return txt if perm else (r.get("functional_description") or r["title"])


def trx_text(r):
    h = HAND_BY_CLASS.get(r.get("component") or "")
    op = ""
    if h and h.get("action"):
        op, unk = G.action_phrase(h["action"], h.get("entity") or "")
    elif h and h.get("request"):
        op, unk = G.typed_phrase(h["request"])
    if op:
        return f"La operación «{op}» es atómica: o se aplican todos sus cambios o, ante cualquier error, no se guarda ninguno."
    return r.get("functional_description") or r["title"]


def data_text(r):
    m = re.match(r"Tabla (\S+) \(entidad (\w+)\)", r["title"])
    if m:
        tab, ent = m.groups()
        np, g, pl, unk = G.compound(G.toks(ent))
        name = ent if unk else ucfirst(np)
        return name, f"El sistema conserva la información de «{name}» ({CONCEPT.get(ent, 'objeto de negocio de la aplicación')}) en la tabla {tab}."
    return r["title"], r.get("functional_description") or ""


def op_of_fr(r):
    """FR → (kind, operación en español, handler, endpoints)."""
    t = r["title"]
    eps = ENDP_RE.findall(r.get("trigger") or "")
    comp = r.get("component") or ""
    if t.startswith("Consultar:"):
        cls, _, meth = comp.partition(".")
        path = eps[0][1] if eps else ""
        mode = "template" if path.rstrip("/").endswith("template") and "download" not in path else ("detail" if path.rstrip("/").endswith("}") else "list")
        if "downloadtemplate" in path:
            obj, unk = G.phrase(G.toks(cls))
            return "query", f"descargar la plantilla Excel de carga masiva para {obj}", None, eps
        op, unk = G.method_phrase(meth, cls, mode)
        if unk:
            op2, unk2 = G.method_phrase("retrieve", cls, mode)
            op = op2 if not unk2 else op
        if "external-id" in path or "external_id" in path:
            op += " por identificador externo"
        return "query", op, None, eps
    if t.startswith("Procesar "):
        req = t.split(" ", 1)[1].strip()
        op, unk = G.typed_phrase(req)
        return "typed", op, HAND_BY_CLASS.get(comp), eps
    if t.startswith("Informe «"):
        return "report", f"obtener el informe {t[8:]}", None, eps
    h = HAND_BY_CLASS.get(comp)
    if h and h.get("action"):
        op, unk = G.action_phrase(h["action"], h.get("entity") or "")
        eps = eps or list(dict.fromkeys(EP_BY_CMD.get((h.get("entity"), h["action"]), [])))
        if not eps and (h.get("entity"), h["action"]) in CMD_HREF:
            eps = [("Comando", CMD_HREF[(h.get("entity"), h["action"])])]
        return "command", op, h, eps
    m = re.match(r"^([A-Z_]+) (\w+)", t)
    if m:
        op, unk = G.action_phrase(m.group(1), m.group(2).upper())
        return "command", op, h, eps
    return "other", lc(t), h, eps


def parse_logic(r):
    svc, vals = None, []
    for s in r.get("processing_logic") or []:
        m = re.search(r"invoca ([\w?]+\.\w+)", s)
        if m and "?" not in m.group(1):
            svc = m.group(1)
        m = re.search(r"Validaciones: (.+?)\.?$", s)
        if m and "ver requisitos" not in m.group(1):
            vals = [x.strip() for x in m.group(1).split(",") if "." in x]
    return svc, vals


def perms_of(r):
    out = []
    for s in (r.get("preconditions") or []) + (r.get("security_rules") or []):
        out += re.findall(r"permiso ([A-Z][A-Z0-9_]+)\b", s)
        m = re.search(r"Permiso\(s\): (.+)", s)
        if m:
            out += [x.strip() for x in m.group(1).split(",") if re.fullmatch(r"[A-Z][A-Z0-9_]+", x.strip())]
    return list(dict.fromkeys(out))


def result_of(kind, op, h, r):
    act = (h or {}).get("action") or ""
    req = (h or {}).get("request") or ""
    if kind in ("query", "report"):
        return "El sistema devuelve la información solicitada; la consulta no modifica ningún dato."
    if act == "CREATE" or re.search(r"(Create|Creation)Request$", req):
        return "El elemento queda registrado y el sistema devuelve su identificador (y el identificador externo, si se informó)."
    if act == "UPDATE" or req.endswith("UpdateRequest"):
        return "Se guardan los cambios y el sistema devuelve únicamente los datos que han cambiado."
    if act == "DELETE" or req.endswith("DeleteRequest"):
        return "El elemento se elimina y deja de estar disponible para nuevas operaciones."
    return "La operación queda registrada y el sistema devuelve el identificador del elemento afectado y los cambios aplicados."


def states_of(h):
    if not h or (h.get("entity") or "") != "LOAN":
        return []
    out = []
    for ev in ACTION_EVENT.get(h.get("action") or "", []):
        for t in SM.get(ev, []):
            fr = "» o «".join(G.status_es(x) for x in t.get("from") or []) or "(estado calculado)"
            to = G.status_es(t["to"]) if t.get("to") else "(estado calculado)"
            out.append(f"El préstamo pasa de «{fr}» a «{to}» (DefaultLoanLifecycleStateMachine, línea {t.get('line')}).")
    return out


def build_fr(r, a):
    kind, op, h, eps = op_of_fr(r)
    hint = ((h or {}).get("entity") or "") + ((h or {}).get("request") or "") + (r.get("component") or "").split(".")[0]
    actor = actor_for(a, hint)
    svc, vals = parse_logic(r)
    starts = []
    if svc and svc.split(".")[0] in CLASS_PATH:
        starts.append((CLASS_PATH[svc.split(".")[0]], svc.split(".")[1]))
    for vc in vals:
        if vc.split(".")[0] in CLASS_PATH:
            starts.append((CLASS_PATH[vc.split(".")[0]], vc.split(".")[1]))
    if kind == "typed" and h:
        starts.append((h["path"], "*"))
    if kind == "command" and h and not starts:
        starts.append((h["path"], "*"))
    if kind == "query":
        cls, _, meth = (r.get("component") or "").partition(".")
        if (cls, meth) in ENDP_FILE:
            starts.append((ENDP_FILE[(cls, meth)], meth))
    chain = call_chain(starts, depth=2 if kind == "query" else 3)
    vals = list(dict.fromkeys(vals + [c for c in chain if BY_COMP.get(c) and any(x["type"] == "VAL" for x in BY_COMP[c])]))
    linked = collections.OrderedDict()
    inputs = collections.OrderedDict()
    for vc in vals:
        vreqs = [x for x in BY_COMP.get(vc, []) if x["type"] == "VAL"]
        if not vreqs:
            vreqs = [x for x in BY_COMP.get(vc.split(".")[0], []) if x["type"] == "FLD"]
        for x in vreqs:
            f, rule = val_text(x)
            if f:
                inputs.setdefault(f, [])
                if rule and rule not in inputs[f]:
                    inputs[f].append(rule)
                linked[x["requirement_id"]] = "dato"
    rules = []
    seen = set()
    extra = [RBI[i] for i in (r.get("business_rules") if isinstance(r.get("business_rules"), list) else []) if i in RBI]
    for comp in list(dict.fromkeys(([svc] if svc else []) + vals + chain)) + ["__extra__"]:
        for x in (BY_COMP.get(comp, []) if comp != "__extra__" else extra):
            if x["type"] in ("BR", "ERR"):
                txt = rule_text(x, with_ctx=False)
                linked[x["requirement_id"]] = "regla" if txt else "error técnico"
                if not txt or txt in seen:
                    continue
                seen.add(txt)
                rules.append((x["requirement_id"], txt))
    if kind in ("query", "report"):
        params = [p.strip() for p in re.sub(r"^.*?:", "", r.get("inputs") or "").split(",") if p.strip() and "sólo ruta" not in p]
        for p in params:
            inputs.setdefault(p, [f"criterio opcional de consulta ({PARAM_ES[p]})" if p in PARAM_ES else "criterio opcional de consulta"])
    elif not inputs:
        m = re.search(r"campos validados: (.+)", r.get("inputs") or "")
        if m:
            for p in m.group(1).split(","):
                inputs.setdefault(p.strip(), ["validado por el sistema"])
    perms = perms_of(r)
    auth = []
    for p in perms:
        x = AUTH_BY_APP_PERM.get((a, p)) or AUTH_BY_PERM.get(p)
        if x:
            linked[x["requirement_id"]] = "permiso"
            auth.append((x["requirement_id"], auth_text(x)))
        else:
            auth.append(("", f"Requiere el permiso «{p}» (o ALL_FUNCTIONS)."))
    if not perms:
        auth.append(("", "Requiere un usuario autenticado de la institución; el permiso concreto no se resuelve estáticamente (UNKNOWN)."))
    mc = any("habilitable" in s for s in (r.get("security_rules") or []))
    if kind in ("command", "typed"):
        auth.append(("", "Cada envío queda registrado en el registro de comandos (autor, fecha y datos) para auditoría."
                         + (" Si la institución activa maker-checker para este permiso, la operación queda pendiente y solo se aplica cuando otro usuario la aprueba." if mc else "")))
    trx = []
    if h:
        for x in BY_COMP.get(h["class"], []):
            if x["type"] == "TRX":
                linked[x["requirement_id"]] = "atomicidad"
                trx.append((x["requirement_id"], "La operación es atómica: o se aplican todos sus cambios o, ante cualquier error, no se guarda ninguno."))
    ints = []
    for m, p in eps:
        x = INT_BY_SIG.get(f"{m} {p}")
        if x:
            linked[x["requirement_id"]] = "contrato"
            ints.append(x["requirement_id"])
    events = sorted(set(re.findall(r"(\w+BusinessEvent)", " ".join(r.get("side_effects") or []) if isinstance(r.get("side_effects"), list) else "")))
    result = [result_of(kind, op, h, r)] + states_of(h) + [f"Publica el evento de negocio {G.event_es(e)} para los sistemas suscritos." for e in events]
    if kind in ("query", "report"):
        stmt = f"El {lc(actor)} puede {op}."
    else:
        stmt = f"El {lc(actor)} puede {op}."
    exc = []
    if inputs and kind in ("command", "typed"):
        exc.append("Datos obligatorios ausentes o con formato no válido → la petición se rechaza por validación indicando cada campo erróneo.")
    if rules:
        exc.append("Incumplimiento de una regla de negocio → la operación se rechaza con el motivo y no se guarda ningún cambio.")
    if kind == "query" and eps and eps[0][1].rstrip("/").endswith("}"):
        exc.append("El elemento consultado no existe → el sistema indica que no se encuentra.")
    exc.append("Usuario sin el permiso requerido → acceso denegado sin modificar datos.")
    ac = []
    given = f"un {lc(actor)} autenticado" + (f" con el permiso {perms[0]}" if perms else "")
    if kind in ("query", "report"):
        ac.append(("Consulta correcta", f"{given} y datos existentes", f"solicita {op}", "el sistema devuelve la información y no modifica ningún dato", r["requirement_id"]))
        if eps and eps[0][1].rstrip("/").endswith("}"):
            ac.append(("Elemento inexistente", f"{given} y un identificador que no existe", f"solicita {op}", "el sistema responde que el elemento no se encuentra", r["requirement_id"]))
    else:
        ok = result[0][0].lower() + result[0][1:]
        ac.append(("Operación correcta", f"{given} y datos de entrada válidos", f"solicita {op}", ok.rstrip(".") + ("; " + lc(result[1]).rstrip(".") if len(result) > 1 else ""), r["requirement_id"]))
        mand = [f for f, rs_ in inputs.items() if any("obligatorio" in x for x in rs_)]
        if mand:
            ac.append(("Dato obligatorio ausente", f"{given} que no informa {', '.join('«' + x + '»' for x in mand[:6])}", f"solicita {op}",
                       "el sistema rechaza la petición indicando los campos obligatorios y no guarda cambios", next((k for k, v in linked.items() if v == "dato"), r["requirement_id"])))
        for rid, txt in rules[:12]:
            if txt == GENERIC_VAL:
                continue
            ac.append(("Regla de negocio", f"{given} y la situación descrita en la regla {rid}", f"solicita {op}", lc(txt).rstrip(".") + "; no se guarda ningún cambio", rid))
        if mc:
            ac.append(("Maker-checker activo", f"maker-checker activado para el permiso {perms[0] if perms else ''}", f"un usuario solicita {op}",
                       "la operación queda pendiente de aprobación y no se aplica hasta que otro usuario la aprueba", r["requirement_id"]))
    ac.append(("Sin permiso", f"un usuario autenticado sin el permiso requerido", f"solicita {op}", "el sistema deniega el acceso y no modifica datos",
               next((k for k, v in linked.items() if v == "permiso"), r["requirement_id"])))
    return {"requirement_id": r["requirement_id"], "application_id": a, "capability": r.get("capability"), "kind": kind, "actor": actor, "operation": op,
            "statement": stmt, "inputs": [(f, "; ".join(v)) for f, v in inputs.items()], "rules": rules, "result": result, "access": auth, "atomicity": trx,
            "exceptions": exc, "acceptance": ac, "endpoints": [f"{m} {p}" for m, p in eps], "component": r.get("component"), "service": svc,
            "validators": vals, "call_chain": chain, "events": events, "linked": dict(linked), "contract_ids": ints, "evidence_ids": r.get("evidence_ids") or []}


def build_app(a):
    frs = [build_fr(r, a) for r in P.REQ[a] if r["type"] == "FR"]
    covered = {k for f in frs for k in f["linked"]} | {f["requirement_id"] for f in frs}
    return frs, covered


def concepts(a):
    out = []
    enums = {e["name"]: e for e in P.ENUMS[a]}
    for e in sorted(P.ENTS[a], key=lambda x: x["class"]):
        np, g, pl, unk = G.compound(G.toks(e["class"]))
        name = e["class"] if unk or not np else ucfirst(np)
        st = next((v for k, v in enums.items() if k.startswith(e["class"]) and any(s in k for s in ("Status", "State"))), None)
        attrs = [f["name"] for f in (e.get("fields") or []) if f.get("name") not in ("id", "createdBy", "lastModifiedBy", "createdDate", "lastModifiedDate")]
        out.append({"concept": name, "class": e["class"], "definition": CONCEPT.get(e["class"], f"Información de negocio «{name}» gestionada por la aplicación."),
                    "attributes": attrs, "table": e.get("table"), "states": [G.status_es(v["name"]) for v in st["values"] if v["name"] != "INVALID"] if st else []})
    return out


def state_models(a):
    out = []
    for e in P.ENUMS[a]:
        if any(k in e["name"] for k in ("Status", "State", "Stage")):
            out.append((e["name"], [(v["name"], G.status_es(v["name"])) for v in e["values"]], f"{e['path'].split('/')[-1]}:{e['line']}"))
    return out


def processes(a, frs):
    """Resuelve los pasos de proceso de la narrativa contra las operaciones reales (entidad, acción)."""
    idx = {}
    for f in frs:
        h = HAND_BY_CLASS.get(f["component"] or "")
        if h and h.get("action"):
            idx.setdefault((h.get("entity"), h["action"]), f["requirement_id"])
    out = []
    for name, steps in NARRATIVE.get(a, {}).get("processes", []):
        rs = [(s, idx.get((e, ac))) for s, e, ac in steps]
        rs = [(s, rid) for s, rid in rs if rid]
        if rs:
            out.append((name, rs))
    return out


def seed(a):
    out = []
    for tab, ops in P.X["seed_data"].items():
        if P.TABLE_APP.get(tab.lower()) != a:
            continue
        ins = [o for o in ops if o.get("op") == "insert"]
        if ins:
            sample = []
            for o in ins[:8]:
                v = o.get("values") or {}
                k = next((x for x in ("code_value", "name", "code", "display_name", "report_name", "value", "grouping", "step_name") if x in v), None)
                sample.append(str(v.get(k)) if k else ", ".join(f"{x}={y}" for x, y in list(v.items())[:2]))
            out.append((tab, len(ins), "; ".join(sample)))
    return out
