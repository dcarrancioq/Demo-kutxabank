"""Diagramas comunes de los SDD con formato profesional (AS-IS por aplicación y TO-BE por dominio).

Todo diagrama se deriva de los datos del documento (fichas funcionales, cadenas de llamadas, tablas, eventos y enumerados).
Lo que no es evidencia directa (colaboraciones inferidas desde la cadena de llamadas, eventos asignados por nombre) se indica en el texto.
"""
import collections
import re
import textwrap

import functional_model as FM
import glossary_es as G
import publish_asis as P
import docx_premium as PR
from common import APP_BY_ID
from docx_premium import NAVY, TEAL, BLUE, VIOLET, AMBER, CORAL, GREEN, GREY, LIGHT, LINE, GV_HEAD, esc, dot, tint, trunc

TYPE_ES = {"VAL": "Validaciones", "FLD": "Campos", "BR": "Reglas de negocio", "ERR": "Errores", "AUTH": "Autorización", "FR": "Funcionales",
           "INT": "Integración", "TRX": "Transaccionalidad", "DATA": "Datos", "BAT": "Batch", "CFG": "Configuración", "UI": "Interfaz",
           "NFR": "No funcionales", "OPS": "Operación", "SEC": "Seguridad"}
VERBS = ["Alta", "Consulta", "Modificación", "Cambio de estado", "Movimiento", "Baja"]
NOISE_APPS = {"APP-001", "APP-002", "APP-003"}
F04 = ("DOM-F04", "APP-009")
REQ = {r["requirement_id"]: r for r in P.R}
CLASS_APP = {}
for _a, _l in P.CLASSES.items():
    for _c in _l:
        CLASS_APP.setdefault(_c["name"], _a)
TDEF = {}
for _a, _l in P.TABLES.items():
    for _t in _l:
        TDEF.setdefault(_t["name"], _t)
TABLE_ENT = {(e.get("table") or "").lower(): e["class"] for e in P.X["entities"] if e.get("table")}


def n(v):
    return f"{v:,}".replace(",", ".")


def short_name(s, k=26):
    return trunc(re.split(r",| y | e | \(|:", s)[0].strip(), k)


def app_label(a):
    return f"{a} {short_name(APP_BY_ID[a][2])}" if a in APP_BY_ID else a


# ---------------------------------------------------------------- piloto aprobado DOM-F04 / APP-009
def family_f04(op):
    o = op.lower()
    for k, v in (("producto", "Productos"), ("gsim", "Cuentas de grupo (GSIM)"), ("cargo", "Cargos y comisiones"), ("comisión", "Cargos y comisiones"),
                 ("plazo fijo", "Depósito a plazo fijo"), ("periódico", "Depósito periódico"), ("transacci", "Movimientos"), ("depósito", "Depósitos (genérico)")):
        if k in o:
            return v
    return "Cuenta de ahorro"


KEY_OPS_F04 = ["dar de alta la cuenta de ahorro", "aprobar la cuenta de ahorro", "activar la cuenta de ahorro", "registrar un depósito en la cuenta de ahorro",
               "registrar una retirada de efectivo en la cuenta de ahorro", "abonar los intereses de la cuenta de ahorro", "cerrar anticipadamente la cuenta de depósito a plazo fijo"]
EVENT_BY_OP_F04 = [("dar de alta la cuenta de depósito a plazo fijo", "FixedDepositAccountCreateBusinessEvent"), ("dar de alta la cuenta de depósito periódico", "RecurringDepositAccountCreateBusinessEvent"),
                   ("forzar una retirada", "SavingsAccountForceWithdrawalBusinessEvent"), ("activar la cuenta de ahorro", "SavingsActivateBusinessEvent"),
                   ("aprobar la cuenta de ahorro", "SavingsApproveBusinessEvent"), ("cerrar la cuenta de ahorro", "SavingsCloseBusinessEvent"),
                   ("dar de alta la cuenta de ahorro", "SavingsCreateBusinessEvent"), ("registrar un depósito en la cuenta de ahorro", "SavingsDepositBusinessEvent"),
                   ("abonar los intereses de la cuenta de ahorro", "SavingsPostInterestBusinessEvent"), ("rechazar la cuenta de ahorro", "SavingsRejectBusinessEvent"),
                   ("registrar una retirada de efectivo en la cuenta de ahorro", "SavingsWithdrawalBusinessEvent")]
RESULT_F04 = [("deshacer la aprobación", "Presentada (pendiente)"), ("dar de alta", "Presentada, pendiente de aprobación"), ("solicitar", "Presentada, pendiente de aprobación"),
              ("aprobar", "Aprobada"), ("rechazar", "Rechazada"), ("activar", "Activa"), ("cerrar anticipadamente", "Cierre anticipado"), ("cerrar", "Cerrada"),
              ("desbloquear", "Activa sin bloqueo"), ("bloquear", "Bloqueada"), ("liberar", "Importe liberado"), ("retener", "Importe retenido"),
              ("depósito", "Saldo incrementado"), ("retirada", "Saldo reducido"), ("abonar los intereses", "Intereses abonados al saldo")]
RESULT_GENERIC = [("deshacer", "Operación anterior revertida"), ("dar de alta", "Registro creado"), ("aprobar", "Aprobada"), ("rechazar", "Rechazada"),
                  ("reactivar", "Reactivada"), ("desactivar", "Desactivada"), ("inactivar", "Inactiva"), ("activar", "Activa"), ("cerrar", "Cerrada"),
                  ("desbloquear", "Desbloqueada"), ("bloquear", "Bloqueada"), ("desembolsar", "Importe desembolsado"), ("eliminar", "Registro eliminado"),
                  ("modificar", "Datos modificados"), ("asignar", "Asignación registrada"), ("liberar", "Importe liberado"), ("retener", "Importe retenido"),
                  ("reembolso", "Reembolso aplicado"), ("cancelar", "Cancelada"), ("ejecutar", "Ejecución registrada"), ("enviar", "Envío registrado")]
ENT_ES_F04 = {"m_savings_product": ("Producto de ahorro / depósito", "P"), "m_deposit_product_term_and_preclosure": ("Condiciones de plazo del producto", "P"),
              "m_deposit_product_recurring_detail": ("Condiciones de depósito periódico del producto", "P"), "m_deposit_product_interest_rate_chart": ("Tabla de tipos del producto", "P"),
              "m_savings_product_charge": ("Cargo asociado al producto", "P"), "m_savings_account": ("Cuenta de ahorro / depósito", "C"), "gsim_accounts": ("Cuenta de grupo (GSIM)", "C"),
              "m_deposit_account_term_and_preclosure": ("Condiciones de plazo de la cuenta", "C"), "m_deposit_account_recurring_detail": ("Condiciones de depósito periódico", "C"),
              "m_mandatory_savings_schedule": ("Calendario de depósitos obligatorios", "C"), "m_savings_account_interest_rate_chart": ("Tabla de tipos de la cuenta", "C"),
              "m_savings_account_interest_rate_slab": ("Tramo de tipo de interés", "C"), "m_savings_interest_incentives": ("Incentivo sobre el tipo", "C"),
              "m_savings_officer_assignment_history": ("Historial de gestores", "C"), "m_savings_account_locks": ("Bloqueo de cuenta (proceso)", "C"),
              "m_savings_account_transaction": ("Movimiento de la cuenta", "M"), "m_savings_account_transaction_tax_details": ("Retención fiscal del movimiento", "M"),
              "m_savings_account_charge": ("Cargo de la cuenta", "M"), "m_savings_account_charge_paid_by": ("Pago de cargo por movimiento", "M"),
              "m_deposit_account_on_hold_transaction": ("Retención de importe", "M"), "m_client": ("Cliente", "X"), "m_group": ("Grupo", "X"), "m_office": ("Oficina", "X"),
              "m_staff": ("Empleado / gestor", "X"), "m_charge": ("Definición de cargo", "X"), "m_tax_group": ("Grupo fiscal", "X"), "m_tax_component": ("Componente fiscal", "X"),
              "m_interest_rate_chart": ("Tabla de tipos de interés (catálogo)", "X"), "m_payment_detail": ("Detalle de pago", "X")}
# Colaboraciones reconocidas por nombre de clase/método en la cadena de llamadas AS-IS (dominio TO-BE, aplicación AS-IS, texto).
COLLAB = [("checkClientOrGroupActive", "DOM-F01", "APP-005", "¿Cliente o grupo activo?"), ("PaymentDetail", "DOM-F06", "APP-013", "Registra el detalle de pago"),
          ("AccountNumberGenerator", "DOM-F08", "APP-001", "Genera el número de cuenta"), ("Journal", "DOM-F07", "APP-011", "Contabiliza el movimiento"),
          ("Accounting", "DOM-F07", "APP-011", "Contabiliza el movimiento"), ("EntityDatatableChecks", "DOM-T04", "APP-018", "Datos adicionales obligatorios"),
          ("StandingInstruction", "DOM-F06", "APP-012", "Revisa instrucciones permanentes")]
GROUPS_F04 = [("Productos", lambda t: "product" in t), ("Movimientos, cargos y retenciones", lambda t: any(k in t for k in ("transaction", "charge", "hold", "incentive"))),
              ("Cuentas y condiciones", lambda t: True)]
PROD_K = ("product", "config", "type", "code", "template", "chart", "rate", "setting", "param", "definition", "rule")
MOV_K = ("transaction", "charge", "repayment", "schedule", "history", "journal", "entry", "payment", "disbursement", "hold", "incentive", "txn", "allocation", "event", "audit", "log")
GROUPS_GENERIC = [("Configuración y catálogos", lambda t: any(k in t for k in PROD_K)), ("Movimientos, historial y registros", lambda t: any(k in t for k in MOV_K)),
                  ("Entidades principales", lambda t: True)]
VERB_STATE = [("desbloquear", ["UNBLOCKED", "UNLOCKED"]), ("bloquear", ["BLOCKED", "LOCKED", "BLOCK"]), ("reactivar", ["ACTIVE", "REACTIVATED"]),
              ("desactivar", ["INACTIVE", "DISABLED", "DEACTIVATED"]), ("inactivar", ["INACTIVE"]), ("activar", ["ACTIVE", "ACTIVATED", "ENABLED"]),
              ("aprobar", ["APPROVED"]), ("rechazar", ["REJECTED"]), ("cerrar", ["CLOSED"]), ("retirar", ["WITHDRAWN"]), ("cancelar", ["CANCELLED", "CANCELED"]),
              ("dar de alta", ["PENDING", "SUBMITTED", "CREATED", "NEW", "INITIATED"]), ("desembolsar", ["DISBURSED"]), ("suspender", ["SUSPENDED"]),
              ("completar", ["COMPLETED"]), ("ejecutar", ["EXECUTED", "PROCESSED"])]


def state_color(code):
    t = set(code.split("_"))
    if t & {"ACTIVE", "APPROVED", "ENABLED", "COMPLETED", "PAID", "SUCCESS", "DISBURSED", "PROCESSED"}:
        return GREEN
    if t & {"REJECTED", "WITHDRAWN", "BLOCKED", "BLOCK", "FAILED", "ERROR", "CANCELLED", "CANCELED", "WRITTEN", "LOCKED"}:
        return CORAL
    if t & {"CLOSED", "INACTIVE", "DISABLED", "DELETED", "INVALID", "EXPIRED"}:
        return GREY
    if t & {"PENDING", "SUBMITTED", "NEW", "CREATED", "INITIATED", "INITIAL"}:
        return BLUE
    return AMBER


class Subject:
    """Datos de un documento (aplicación AS-IS o dominio TO-BE) que alimentan los diagramas."""

    def __init__(self, *, code, name, mode, work, frs, apps, owned, events, accent, party, owner_of, identity, bus, dom_of=None):
        self.code, self.name, self.mode, self.w, self.frs, self.apps = code, name, mode, work, frs, list(apps)
        self.owned, self.events, self.accent = set(owned), list(events), accent
        self.party, self.owner_of = party, owner_of
        self.identity, self.bus = identity, bus
        self.dom_of = dom_of
        self.self_apps = set(apps) if mode == "tobe" else {code}
        self.lane = f"{code} {short_name(name, 30)}"
        self.others = "Otros dominios y eventos" if mode == "tobe" else "Otras aplicaciones y eventos"
        self.unit = "dominio" if mode == "tobe" else "aplicación"
        self.fmap = {f["requirement_id"]: f for f in frs}
        self.group, self.group_kind = make_grouper(code, frs)


def resource(f):
    eps = f.get("endpoints") or []
    m = re.search(r"/api/v\d+/([A-Za-z0-9_-]+)", eps[0]) if eps else None
    return m.group(1) if m else f["capability"]


def object_label(fs):
    best = None
    for f in sorted(fs, key=lambda x: len(x["operation"])):
        m = re.match(r"^.*?\b(el|la|un|una|los|las)\s+(.+)$", f["operation"].lower())
        if m:
            if m.group(1) in ("el", "la", "un", "una"):
                return FM.ucfirst(trunc(m.group(2), 34))
            best = best or FM.ucfirst(trunc(m.group(2), 34))
    return best or FM.ucfirst(trunc(fs[0]["capability"], 34))


def make_grouper(code, frs):
    if code in F04:
        return (lambda f: family_f04(f["operation"])), "familia de producto"
    caps = collections.Counter(f["capability"] for f in frs)
    if len(caps) >= 3:
        top = {k for k, _ in caps.most_common(9)}
        return (lambda f: f["capability"] if f["capability"] in top else "Otras capacidades"), "capacidad"
    seg = {f["requirement_id"]: resource(f) for f in frs}
    cnt = collections.Counter(seg.values())
    labels = {k: object_label([f for f in frs if seg[f["requirement_id"]] == k]) for k, _ in cnt.most_common(9)}
    return (lambda f: labels.get(seg.get(f["requirement_id"]), "Otras funcionalidades")), "objeto de negocio"


def verb(op):
    o = op.lower()
    if o.startswith(("consultar", "obtener", "buscar", "descargar", "listar", "exportar")):
        return "Consulta"
    if o.startswith(("dar de alta", "crear", "registrar el alta")):
        return "Alta"
    if o.startswith("eliminar"):
        return "Baja"
    if o.startswith(("modificar", "asignar", "retirar el oficial", "actualizar", "configurar", "establecer")):
        return "Modificación"
    if o.startswith(("aprobar", "rechazar", "activar", "reactivar", "cerrar", "deshacer", "bloquear", "desbloquear", "registrar la retirada por", "inactivar", "desactivar", "cancelar", "suspender")):
        return "Cambio de estado"
    return "Movimiento"


def event_of(f, S):
    if f.get("events"):
        return f["events"][0]
    if S.code in F04:
        return next((e for k, e in EVENT_BY_OP_F04 if f["operation"].startswith(k) and e in S.events), None)
    return None


def result_of(f, S):
    o = f["operation"].lower()
    if f["kind"] in ("query", "report"):
        return "Consulta sin cambios"
    return next((r for k, r in (RESULT_F04 if S.code in F04 else RESULT_GENERIC) if k in o), "Cambios registrados")


def perms(rid):
    r = REQ.get(rid)
    return FM.perms_of(r) if r else []


def collaborators(f, S):
    """[(clave, etiqueta, texto)] de otras aplicaciones/dominios presentes en la cadena de llamadas AS-IS."""
    out, seen = [], set()
    chain = f.get("call_chain") or []
    joined = " ".join(chain)
    for k, dom, app, txt in COLLAB:
        if k not in joined:
            continue
        p = S.party(dom=dom) if S.mode == "tobe" else S.party(app=CLASS_APP.get(next(c for c in chain if k in c).split(".")[0], app))
        if p and p[0] not in seen:
            seen.add(p[0])
            out.append((p[0], p[1], txt))
    for c in chain:
        cls, _, m = c.partition(".")
        app = CLASS_APP.get(cls)
        if not m or not app or app in S.self_apps or app in NOISE_APPS:
            continue
        p = S.party(app=app)
        if not p or p[0] in seen:
            continue
        try:
            phrase, unk = G.method_phrase(m, cls)
        except Exception:
            phrase, unk = "", [1]
        seen.add(p[0])
        out.append((p[0], p[1], FM.ucfirst(trunc(phrase, 44)) if phrase and not unk else "Consulta datos de la colaboración"))
    return out


def key_ops(S):
    if S.code in F04:
        out = []
        for op in KEY_OPS_F04:
            f = next((x for x in S.frs if x["operation"] == op), None)
            if f:
                out.append(f)
        return out
    cmds = [f for f in S.frs if f["kind"] not in ("query", "report")]

    def score(f):
        return ((3 if event_of(f, S) else 0) + (2 if verb(f["operation"]) in ("Alta", "Cambio de estado", "Movimiento") else 0)
                + (1.5 if collaborators(f, S) else 0) + min(len(f["rules"]), 12) / 12 + min(len(f["inputs"]), 12) / 24)
    ranked = sorted(cmds, key=lambda f: (-score(f), f["requirement_id"]))
    pick, gs = [], set()
    for f in ranked:
        if S.group(f) not in gs:
            pick.append(f)
            gs.add(S.group(f))
        if len(pick) == 6:
            break
    for f in ranked:
        if len(pick) >= min(6, len(cmds)):
            break
        if f not in pick:
            pick.append(f)
    if len(pick) < 2:
        qs = sorted([f for f in S.frs if f["kind"] in ("query", "report")], key=lambda f: (-len(f["inputs"]), f["requirement_id"]))
        pick += qs[:3 - len(pick)]
    return pick


def seq_of(f, S):
    cols = collaborators(f, S)[:3]
    idn = S.code in ("DOM-T01", "APP-002")
    bus = S.code in ("DOM-T02", "APP-015")
    parts = [("U", f["actor"], NAVY)]
    if not idn:
        parts.append(("T01", S.identity, VIOLET))
    parts += [("API", f"{S.code} API", S.accent), ("DOM", f"{S.code} {'lógica de dominio' if S.mode == 'tobe' else 'lógica de negocio'}", S.accent)]
    parts += [(k, lab, VIOLET if k.startswith("DOM-T") or k in NOISE_APPS | {"APP-014", "APP-015"} else BLUE) for k, lab, _ in cols]
    parts.append(("DB", f"Datos {S.code}", GREY))
    ev = event_of(f, S)
    if ev and not bus:
        parts.append(("T02", S.bus, AMBER))
    ep = (f.get("endpoints") or ["API"])[0]
    ep = re.sub(r"\(comando (\w+).*\)", r"[\1]", ep.replace("/api/v1", "")).replace("Comando ", "POST ")
    perm = ", ".join(perms(f["requirement_id"])) or "permiso de la operación"
    m = [("U", "API", trunc(ep, 70), "call")]
    if idn:
        m.append(("API", "API", f"Autentica y comprueba {trunc(perm, 40)}", "self"))
    else:
        m += [("API", "T01", f"Autentica y comprueba {trunc(perm, 40)}", "call"), ("T01", "API", "autorizado", "ret")]
    m.append(("API", "U", "403 sin permiso", "alt"))
    query = f["kind"] in ("query", "report")
    m.append(("API", "DOM", "Ejecuta la consulta" if query else "Ejecuta el comando", "call"))
    if f["inputs"]:
        m += [("DOM", "DOM", f"Valida {len(f['inputs'])} {'parámetros' if query else 'datos de entrada'}", "self"), ("DOM", "U", "400 con errores por campo", "alt")]
    for k, _, txt in cols:
        m += [("DOM", k, txt, "call"), (k, "DOM", "respuesta", "ret")]
    if query:
        m += [("DOM", "DB", "Lee los datos", "call"), ("DB", "DOM", "registros", "ret"), ("API", "U", "200 · resultado de la consulta", "ret")]
        return parts, m
    if f["rules"]:
        m += [("DOM", "DOM", f"Aplica {len(f['rules'])} reglas de negocio", "self"), ("DOM", "U", "403 regla de negocio incumplida", "alt")]
    m.append(("DOM", "DB", "Guarda los cambios" + (" (transacción atómica)" if f["atomicity"] else ""), "call"))
    if ev:
        m.append(("DOM", "DOM" if bus else "T02", f"Publica {ev}", "self" if bus else "call"))
    m.append(("API", "U", "200 · identificador y cambios aplicados", "ret"))
    return parts, m


def safe(s):
    return re.sub(r"\W+", "_", s)[:60]


# ---------------------------------------------------------------- figuras
def summary_charts(doc, S, tc, total):
    vf = sum(tc[k] for k in ("VAL", "FLD", "BR", "ERR"))
    doc.figure(PR.bar_h(S.w / "types.png", [(TYPE_ES.get(k, k), v) for k, v in tc.most_common()], color=S.accent, title="Requisitos por tipo", width=7.4),
               f"Los {n(total)} requisitos por tipo. Validaciones, campos, reglas y errores suman {n(vf)} ({round(100 * vf / max(total, 1))} %) del comportamiento a preservar.", 15)
    if not S.frs:
        return
    fam = collections.defaultdict(lambda: [0, 0])
    for f in S.frs:
        fam[S.group(f)][0 if f["kind"] in ("query", "report") else 1] += 1
    cats = sorted(fam, key=lambda k: -sum(fam[k]))
    doc.figure(PR.stacked_h(S.w / "families.png", cats, [("Consultas", [fam[k][0] for k in cats]), ("Operaciones", [fam[k][1] for k in cats])],
                            title=f"Funcionalidades por {S.group_kind}"), f"Las {len(S.frs)} funcionalidades por {S.group_kind} y tipo (consulta u operación que cambia datos).", 15)


def processes_callout(doc, S):
    doc.callout(f"Cada proceso se representa como un flujo BPMN simplificado con tres carriles: el actor que inicia cada paso, {S.lane}, que valida, "
                f"aplica las reglas y cambia el estado, y {S.others.lower()}. El círculo rojo en cada tarea indica el rechazo por validación o regla (400/403). "
                "Debajo de cada diagrama, la ficha del proceso detalla permisos, datos, reglas, eventos y resultado de cada paso.", "info", "Cómo leer los procesos.")


def process(doc, S, name, st):
    fr = [(s, rid, S.fmap[rid]) for s, rid in st if rid in S.fmap]
    if not fr:
        doc.table(["Paso", "Actividad", "Requisito"], [[i, s, rid] for i, (s, rid) in enumerate(st, 1)], widths=[1.4, 10, 5.6])
        return
    steps, rows = [], []
    for sname, rid, f in fr:
        ev = event_of(f, S)
        perm = ", ".join(perms(rid)) or "—"
        mc = any("maker-checker" in t for _, t in f["access"])
        res = result_of(f, S)
        steps.append(dict(name=sname, rid=rid, op=FM.ucfirst(f["operation"]), io=f"Valida {len(f['inputs'])} datos · aplica {len(f['rules'])} reglas",
                          result=res, mc=mc, event=ev, collab=[f"{k}: {t}" for k, _, t in collaborators(f, S)[:2]]))
        rows.append([sname, rid, perm + (" (maker-checker)" if mc else ""), f"{len(f['inputs'])} / {len(f['rules'])}", ev or "—", res])
    actor = collections.Counter(f["actor"] for _, _, f in fr).most_common(1)[0][0]
    doc.figure(PR.bpmn(S.w / f"bpmn_{safe(name)}.png", [actor, S.lane, S.others], steps),
               f"Proceso «{name}» en notación BPMN simplificada: tareas del actor, tareas de {S.code} con su resultado, rechazos, eventos publicados y "
               f"colaboraciones con {'otros dominios' if S.mode == 'tobe' else 'otras aplicaciones'}.", 16.5)
    doc.table(["Paso", "Requisito", "Permiso", "Datos / reglas", "Evento publicado", "Resultado"], rows, widths=[2.6, 2.6, 3.8, 1.6, 3.4, 3], font=7.5)


def usecases(doc, S):
    if not S.frs:
        return
    acts = collections.defaultdict(collections.Counter)
    for f in S.frs:
        acts[f["actor"]][S.group(f)] += 1
    fams = collections.Counter(S.group(f) for f in S.frs)
    L = [f"digraph G {{ rankdir=LR; {GV_HEAD} ranksep=1.4 nodesep=0.2;"]
    for i, a in enumerate(acts):
        L.append(f'"a{i}" [shape=box style="rounded,filled" fillcolor="#{NAVY}" color="#{NAVY}" fontcolor="white" label=<<font point-size="8">ACTOR</font><br/><b>{esc(a)}</b>>];')
    L.append(f'subgraph cluster_s {{ label="{esc(S.lane)}" fontname="Carlito" fontsize=13 fontcolor="#{S.accent}" color="#{S.accent}" style="rounded" penwidth=1.6;')
    for j, (fm, n_) in enumerate(fams.most_common()):
        L.append(f'"u{j}" [shape=ellipse style=filled fillcolor="#{tint(S.accent, 0.86)}" color="#{S.accent}" label=<<b>{esc(fm)}</b><br/><font point-size="9">{n_} funcionalidades</font>>];')
    L.append("}")
    idx = {fm: j for j, (fm, _) in enumerate(fams.most_common())}
    for i, (a, cnt) in enumerate(acts.items()):
        for fm, n_ in cnt.items():
            L.append(f'"a{i}" -> "u{idx[fm]}" [arrowhead=none penwidth={0.8 + min(n_, 60) / 12:.1f} label="{n_}"];')
    L.append("}")
    doc.h2("Diagrama de casos de uso")
    doc.figure(dot(S.w / "usecases.png", "\n".join(L)), f"Casos de uso por {S.group_kind} y actor que los ejecuta; el número indica las funcionalidades del actor en cada grupo.", 16)


def sequences(doc, S):
    ops = key_ops(S)
    if not ops:
        return
    doc.h2("Diagramas de secuencia de las operaciones clave")
    doc.p(f"Interacción entre el actor, {S.code} y {'los dominios' if S.mode == 'tobe' else 'las aplicaciones'} con los que colabora en {len(ops)} operaciones representativas "
          "(las que publican eventos, cambian el estado o colaboran con otros componentes). Las colaboraciones se derivan de la cadena de llamadas observada en el AS-IS"
          + ("; en el TO-BE se resuelven mediante APIs, referencias por ID y eventos (ver «Integraciones funcionales»), lo que es parte de la propuesta." if S.mode == "tobe"
             else " y son llamadas Java dentro del mismo proceso."))
    for f in ops:
        parts, msgs = seq_of(f, S)
        op = FM.ucfirst(f["operation"])
        doc.h3(op, rid=f["requirement_id"])
        doc.figure(PR.sequence(S.w / f"seq_{f['requirement_id']}.png", parts, msgs), f"Secuencia «{op}» ({f['requirement_id']}). Línea continua: petición; discontinua verde: respuesta; zona roja: rechazo.", 16.5)


def events(doc, S, bus_node):
    evs = S.events
    if not evs:
        doc.callout(f"No se observan eventos de negocio declarados por {S.code}; no se representa un flujo de eventos. "
                    "Los cambios se comunican mediante las operaciones e integraciones síncronas descritas en este documento.", "info", "Sin eventos propios.")
        return
    src = {e: [f for f in S.frs if event_of(f, S) == e] for e in evs}
    shown = sorted(evs, key=lambda e: (not src[e], e))[:16]
    L = [f"digraph G {{ rankdir=LR; {GV_HEAD} ranksep=0.9 nodesep=0.12;"]
    L.append(f'subgraph cluster_op {{ label="Operación que lo origina" fontname="Carlito" fontcolor="#{GREY}" color="#{LINE}" style="rounded,dashed";')
    links, internal = [], False
    for e in shown:
        for f in src[e][:2]:
            L.append(f'"{f["requirement_id"]}" [label=<<b>{esc(trunc(FM.ucfirst(f["operation"]), 48))}</b><br/><font point-size="8">{f["requirement_id"]}</font>> fillcolor="#{tint(S.accent, 0.88)}" color="#{S.accent}"];')
            links.append((f["requirement_id"], e))
        if not src[e]:
            internal = True
            links.append(("src_internal", e))
    if internal:
        L.append(f'"src_internal" [label="Proceso interno o batch\\n(sin operación directa en este documento)" fillcolor="#{LIGHT}" color="#{LINE}"];')
    L.append("}")
    L.append(f'subgraph cluster_ev {{ label="Eventos de negocio de {S.code}" fontname="Carlito" fontcolor="#{NAVY}" color="#{AMBER}" style="rounded";')
    for e in shown:
        L.append(f'"{e}" [shape=box style="rounded,filled" fillcolor="#{tint(AMBER, 0.82)}" color="#{AMBER}" label=<<b>{esc(e.replace("BusinessEvent", ""))}</b><br/><font point-size="8">{esc(trunc(G.event_es(e), 60))}</font>>];')
    L.append("}")
    L.append(f'bus [label=<<b>{esc(bus_node[0])}</b><br/><font point-size="9">{esc(bus_node[1])}</font>> fillcolor="#{VIOLET}" color="#{VIOLET}" fontcolor="white" margin="0.2,0.12"];')
    L.append(f'int [label="Suscriptores internos\\n(mismo proceso)" fillcolor="#{tint(BLUE, 0.86)}" color="#{BLUE}"];')
    L.append(f'ext [label="Consumidores externos\\nKafka / JMS (si está habilitado)" fillcolor="#{tint(BLUE, 0.86)}" color="#{BLUE}"];')
    seen = set()
    for a_, b_ in links:
        if (a_, b_) not in seen:
            seen.add((a_, b_))
            L.append(f'"{a_}" -> "{b_}";')
    for e in shown:
        L.append(f'"{e}" -> bus [color="#{AMBER}"];')
    L.append(f'bus -> int [color="#{VIOLET}"]; bus -> ext [color="#{VIOLET}"];')
    L.append("}")
    more = f" Se muestran {len(shown)} de {len(evs)} eventos (primero los que tienen operación de origen); la lista completa está en la tabla anterior." if len(evs) > len(shown) else ""
    inferred = " En las operaciones sin evento en su ficha, el evento se asigna por el nombre de la operación." if S.code in F04 else ""
    doc.figure(dot(S.w / "events.png", "\n".join(L)), f"Flujo de los eventos de negocio: operación que los publica, evento y su distribución a suscriptores internos y externos a través de {bus_node[0]}.{more}{inferred}", 17)


# ---------------------------------------------------------------- estados
def _op_label(f):
    return f"{trunc(FM.ucfirst(f['operation']), 40)}\\n{f['requirement_id']}"


def states_f04(doc, S):
    frs = {f["operation"].lower(): f["requirement_id"] for f in S.frs}

    def op(o):
        rid = frs.get(o)
        return f"{FM.ucfirst(o.replace(' la cuenta de ahorro', '').replace(' la cuenta de depósito a plazo fijo', ''))}" + (f"\\n{rid}" if rid else "")
    St = {k: G.status_es(k) for k in ("SUBMITTED_AND_PENDING_APPROVAL", "APPROVED", "ACTIVE", "REJECTED", "WITHDRAWN_BY_APPLICANT", "CLOSED", "MATURED", "PRE_MATURE_CLOSURE",
                                       "TRANSFER_IN_PROGRESS", "TRANSFER_ON_HOLD")}
    col = {"ACTIVE": GREEN, "CLOSED": GREY, "REJECTED": CORAL, "WITHDRAWN_BY_APPLICANT": CORAL, "MATURED": AMBER, "PRE_MATURE_CLOSURE": AMBER,
           "TRANSFER_IN_PROGRESS": VIOLET, "TRANSFER_ON_HOLD": VIOLET}
    L = [f"digraph G {{ rankdir=TB; {GV_HEAD} ranksep=0.45 nodesep=0.5;", f'start [shape=circle label="" width=0.22 style=filled fillcolor="#{NAVY}" color="#{NAVY}"];']
    for k, v in St.items():
        cc = col.get(k, BLUE)
        L.append(f'{k} [label=<<b>{esc(FM.ucfirst(v))}</b><br/><font point-size="8" color="#{GREY}">{k}</font>> fillcolor="#{tint(cc, 0.86)}" color="#{cc}" penwidth=1.6];')
    other = "DOM-F01" if S.mode == "tobe" else "APP-005"
    E = [("start", "SUBMITTED_AND_PENDING_APPROVAL", op("dar de alta la cuenta de ahorro"), "solid"),
         ("SUBMITTED_AND_PENDING_APPROVAL", "APPROVED", op("aprobar la cuenta de ahorro"), "solid"),
         ("APPROVED", "SUBMITTED_AND_PENDING_APPROVAL", op("deshacer la aprobación de la cuenta de ahorro"), "dashed"),
         ("SUBMITTED_AND_PENDING_APPROVAL", "REJECTED", op("rechazar la cuenta de ahorro"), "solid"),
         ("SUBMITTED_AND_PENDING_APPROVAL", "WITHDRAWN_BY_APPLICANT", op("registrar la retirada por el solicitante de la cuenta de ahorro"), "solid"),
         ("APPROVED", "ACTIVE", op("activar la cuenta de ahorro"), "solid"),
         ("ACTIVE", "CLOSED", op("cerrar la cuenta de ahorro"), "solid"),
         ("ACTIVE", "MATURED", "Vencimiento del depósito\\n(proceso batch)", "dashed"),
         ("MATURED", "CLOSED", op("cerrar la cuenta de depósito a plazo fijo"), "solid"),
         ("ACTIVE", "PRE_MATURE_CLOSURE", op("cerrar anticipadamente la cuenta de depósito a plazo fijo"), "solid"),
         ("ACTIVE", "TRANSFER_IN_PROGRESS", f"Traslado del cliente\\n({other})", "dotted"),
         ("TRANSFER_IN_PROGRESS", "TRANSFER_ON_HOLD", "Traslado en espera", "dotted")]
    for a, b, lab, sty in E:
        L.append(f'{a} -> {b} [label="{esc(lab)}" style={sty}];')
    L.append("}")
    doc.figure(dot(S.w / "states.png", "\n".join(L)), f"Ciclo de vida de una cuenta de {S.code} (SavingsAccountStatusType). Cada transición indica la operación y su requisito; "
               f"discontinua: transición automática o de deshacer; punteada: originada en {other}.", 17)
    L = [f"digraph G {{ rankdir=LR; {GV_HEAD}",
         f'ACT [label=<<b>Cuenta activa</b><br/><font point-size="8">subestado NONE</font>> fillcolor="#{tint(GREEN, 0.85)}" color="#{GREEN}"];']
    for k, lab, b, u in (("BLOCK", "Bloqueada", "bloquear la cuenta de ahorro", "desbloquear la cuenta de ahorro"),
                         ("BLOCK_CREDIT", "Abonos bloqueados", "bloquear los abonos de la cuenta de ahorro", "desbloquear los abonos de la cuenta de ahorro"),
                         ("BLOCK_DEBIT", "Cargos bloqueados", "bloquear los cargos de la cuenta de ahorro", "desbloquear los cargos de la cuenta de ahorro")):
        L.append(f'{k} [label=<<b>{lab}</b><br/><font point-size="8">{k}</font>> fillcolor="#{tint(CORAL, 0.86)}" color="#{CORAL}"];')
        L.append(f'ACT -> {k} [label="{esc(op(b))}"]; {k} -> ACT [label="{esc(op(u))}" style=dashed];')
    for k, lab in (("INACTIVE", "Inactiva"), ("DORMANT", "Durmiente"), ("ESCHEAT", "Abandonada (escheat)")):
        L.append(f'{k} [label=<<b>{lab}</b><br/><font point-size="8">{k}</font>> fillcolor="#{tint(AMBER, 0.86)}" color="#{AMBER}"];')
    L.append('ACT -> INACTIVE [label="Sin actividad\\n(proceso batch)" style=dotted]; INACTIVE -> DORMANT [style=dotted]; DORMANT -> ESCHEAT [style=dotted];')
    L.append("}")
    doc.figure(dot(S.w / "substates.png", "\n".join(L)), "Subestados de una cuenta activa (SavingsAccountSubStatusEnum): bloqueos manuales (rojo) e inactividad por proceso batch (ámbar).", 16)
    return {"SavingsAccountStatusType", "SavingsAccountSubStatusEnum"}


def states_loan(doc, S):
    sm = P.X["loan_state_machine"]
    evfr = collections.defaultdict(list)
    for f in S.frs:
        h = FM.HAND_BY_CLASS.get(f["component"] or "")
        if h and h.get("entity") == "LOAN":
            for ev in FM.ACTION_EVENT.get(h.get("action") or "", []):
                evfr[ev].append(f["requirement_id"])
    nodes = sorted({x for t in sm for x in t["from"]} | {t["to"] for t in sm if t.get("to")})
    L = [f"digraph G {{ rankdir=TB; {GV_HEAD} ranksep=0.42 nodesep=0.35;"]
    for k in nodes:
        cc = state_color(k)
        L.append(f'"{k}" [label=<<b>{esc(FM.ucfirst(G.status_es(k)))}</b><br/><font point-size="8" color="#{GREY}">{k}</font>> fillcolor="#{tint(cc, 0.86)}" color="#{cc}" penwidth=1.6];')
    seen = set()
    for t in sm:
        if not t.get("to"):
            continue
        for a in t["from"]:
            if (a, t["to"], t["event"]) in seen:
                continue
            seen.add((a, t["to"], t["event"]))
            rid = evfr.get(t["event"], [])
            L.append(f'"{a}" -> "{t["to"]}" [label="{esc(t["event"].replace("LOAN_", ""))}{chr(92) + "n" + rid[0] if rid else ""}" style={"solid" if rid else "dashed"}];')
    L.append("}")
    doc.figure(dot(S.w / "states_loan.png", "\n".join(L)), "Ciclo de vida del préstamo según DefaultLoanLifecycleStateMachine: cada transición indica el evento del ciclo de vida y, si existe, "
               "el requisito funcional que lo provoca; discontinua: transición sin operación directa (proceso interno o batch).", 17)
    return {"LoanStatus"}


def entity_phrase(name):
    base = re.sub(r"(Status|State|Stage)(Type|Enum|Enumerations|Enumeration)?$|(Type|Enum)$", "", name)
    try:
        np, _, _, unk = G.compound(G.toks(base))
    except Exception:
        return None
    return np.lower() if np and not unk else None


def states_generic(doc, S, skip, limit=3):
    models = [(nm, vals, src) for a in S.apps for nm, vals, src in FM.state_models(a) if nm not in skip and 3 <= len(vals) <= 16]
    models = sorted(models, key=lambda x: (-len(x[1]), x[0]))[:limit]
    for nm, vals, src in models:
        codes = [k for k, _ in vals]
        ent = entity_phrase(nm)
        edges = []
        if ent:
            for f in S.frs:
                o = f["operation"].lower()
                if ent not in o or f["kind"] in ("query", "report"):
                    continue
                kws = next((v for k, v in VERB_STATE if o.startswith(k)), None)
                if not kws:
                    continue
                tgt = next((c for c in codes if set(c.split("_")) & set(kws)), None)
                if tgt:
                    edges.append((f, tgt))
        edges = edges[:12]
        L = [f"digraph G {{ rankdir={'LR' if edges else 'TB'}; {GV_HEAD} ranksep={1.0 if edges else 0.35} nodesep={0.18 if edges else 0.4};"]
        if edges:
            L.append(f'subgraph cluster_ops {{ label="Operaciones" fontname="Carlito" fontcolor="#{GREY}" color="#{LINE}" style="rounded,dashed";')
            for f, _ in edges:
                L.append(f'"{f["requirement_id"]}" [label="{esc(_op_label(f))}" fillcolor="#{tint(S.accent, 0.88)}" color="#{S.accent}" fontsize=10];')
            L.append("}")
        L.append(f'subgraph cluster_st {{ label="{esc(nm)}" fontname="Carlito" fontsize=12 fontcolor="#{NAVY}" color="#{LINE}" style="rounded";')
        for k, v in vals:
            cc = state_color(k)
            L.append(f'"s_{k}" [label=<<b>{esc(FM.ucfirst(v))}</b><br/><font point-size="8" color="#{GREY}">{esc(k)}</font>> fillcolor="#{tint(cc, 0.86)}" color="#{cc}" penwidth=1.5];')
        if not edges:
            rows = [codes[i:i + 4] for i in range(0, len(codes), 4)]
            for r in rows:
                L.append("{ rank=same; " + " ".join(f'"s_{k}";' for k in r) + " }")
                for a_, b_ in zip(r, r[1:]):
                    L.append(f'"s_{a_}" -> "s_{b_}" [style=invis];')
            for r1, r2 in zip(rows, rows[1:]):
                L.append(f'"s_{r1[0]}" -> "s_{r2[0]}" [style=invis];')
        L.append("}")
        for f, tgt in edges:
            L.append(f'"{f["requirement_id"]}" -> "s_{tgt}" [color="#{state_color(tgt)}" penwidth=1.3];')
        L.append("}")
        cap = (f"Estados declarados en {nm} ({src}) y operaciones del documento que dejan el elemento en cada estado, deducidas del verbo de la operación. "
               "No se infieren los estados de origen de cada transición." if edges else
               f"Estados declarados en {nm} ({src}). No se ha podido asociar cada estado a una operación concreta con la evidencia disponible.")
        doc.figure(dot(S.w / f"states_{safe(nm)}.png", "\n".join(L)), cap + " Verde: operativo; azul: pendiente; rojo: rechazado o bloqueado; gris: cerrado o inactivo; ámbar: otros.", 16)


def states(doc, S):
    skip = set()
    if S.code in F04:
        skip |= states_f04(doc, S)
    if "APP-006" in S.apps:
        skip |= states_loan(doc, S)
    states_generic(doc, S, skip, limit=2 if skip else 3)


# ---------------------------------------------------------------- datos
def relations(S):
    rel = set()
    for t in S.owned:
        for fk in (TDEF.get(t) or {}).get("fks") or []:
            r = fk.get("ref_table") or ""
            if r and r != "m_appuser" and r != t:
                rel.add((r, t))
    return rel


def ent_name(t, S):
    if S.code in F04 and t in ENT_ES_F04:
        return ENT_ES_F04[t][0]
    cls = TABLE_ENT.get(t.lower())
    for toks in ([cls] if cls else []) + [None]:
        try:
            tk = G.toks(re.sub(r"(Entity|Data)$", "", toks)) if toks else [x for x in t.lower().split("_") if x not in ("m", "acc", "c", "r", "ref")]
            np, _, _, unk = G.compound(tk)
            if np and not unk:
                return FM.ucfirst(np)
        except Exception:
            pass
    return re.sub(r"^(m|acc|c|r|ref)_", "", t).replace("_", " ").capitalize()


def ent_kind(t, S):
    if S.code in F04 and t in ENT_ES_F04:
        return ENT_ES_F04[t][1]
    if any(k in t for k in PROD_K):
        return "P"
    if any(k in t for k in MOV_K):
        return "M"
    return "C"


def _degree(rel):
    d = collections.Counter()
    for a, b in rel:
        d[a] += 1
        d[b] += 1
    return d


def conceptual(doc, S, rel, limit=26):
    owned = set(S.owned)
    deg = _degree(rel)
    note = ""
    if len(owned) > limit:
        owned = set(sorted(owned, key=lambda t: (-deg[t], t))[:limit])
        note = f" Se muestran las {limit} entidades propias con más relaciones de {len(S.owned)}; el resto figura en «Modelo lógico de datos» y en la tabla de datos."
    rel = {(a, b) for a, b in rel if b in owned and (a in owned or a not in S.owned)}
    ext = collections.Counter(a for a, b in rel if a not in S.owned)
    keep_ext = {a for a, _ in ext.most_common(10)}
    rel = {(a, b) for a, b in rel if a in owned or a in keep_ext}
    if not owned:
        return
    L = [f"digraph G {{ rankdir=LR; {GV_HEAD} ranksep=0.5 nodesep=0.14;"]
    for t in sorted(owned | keep_ext):
        mine = t in S.owned
        kind = ent_kind(t, S) if mine else "X"
        col = {"P": VIOLET, "C": S.accent, "M": BLUE, "X": GREY}[kind]
        owner = "" if mine else "<br/><font point-size='8'>" + esc(S.owner_of(t)) + "</font>"
        L.append(f'"{t}" [fontsize=17 label=<<b>{"<br/>".join(esc(x) for x in textwrap.wrap(ent_name(t, S), 20))}</b>{owner}> fillcolor="#{tint(col, 0.84)}" color="#{col}" penwidth=1.5 {"style=\"rounded,filled,dashed\"" if not mine else ""}];')
    for a_, b_ in sorted(rel):
        L.append(f'"{a_}" -> "{b_}" [arrowhead=crow arrowtail=tee dir=both taillabel="1" headlabel="N" labelfontsize=8 color="#{GREY}"];')
    L.append("}")
    other = "otros dominios" if S.mode == "tobe" else "otras aplicaciones"
    doc.figure(dot(S.w / "conceptual.png", "\n".join(L)), f"Modelo conceptual: entidades de negocio de {S.code} y sus relaciones 1 a N, derivadas de las claves foráneas. Violeta: productos, configuración y catálogos; "
               f"{'verde azulado' if S.accent == TEAL else 'azul intenso'}: entidades principales; azul: movimientos, historial y registros; gris discontinuo: entidades de {other}.{note}", 17)


def _er_label(t, mine, S):
    hdr = S.accent if mine else GREY
    td = TDEF.get(t) or {}
    cs = td.get("columns") or []
    pk = ", ".join(c["name"] for c in cs if c.get("pk")) or "—"
    sub = f"{len(cs)} columnas · PK {esc(trunc(pk, 30))}" if mine else esc(f"{S.owner_of(t)} · referencia por ID")
    return (f'<<table border="1" cellborder="0" cellspacing="0" cellpadding="4" color="#{hdr}" bgcolor="white">'
            f'<tr><td bgcolor="#{hdr}"><font color="white" point-size="11"><b>{esc(t)}</b></font></td></tr>'
            f'<tr><td><font point-size="9" color="#{GREY}">{sub}</font></td></tr></table>>')


def _er(S, path, groups, rel, title_ext):
    L = [f"digraph G {{ rankdir=LR; {GV_HEAD} nodesep=0.12 ranksep=0.7 newrank=true; node [shape=plaintext style=\"\"];"]
    members = set()
    for i, (gname, mem) in enumerate(groups):
        L.append(f'subgraph cluster_{i} {{ label="{esc(gname)}" fontname="Carlito" fontsize=13 fontcolor="#{NAVY}" color="#{tint(S.accent, 0.5)}" style="rounded,filled" fillcolor="#{tint(S.accent, 0.94)}";')
        L += [f'"{t}" [label={_er_label(t, True, S)}];' for t in mem]
        L.append("}")
        members |= set(mem)
    rel = {(a, b) for a, b in rel if b in members or a in members}
    ext = collections.Counter(x for r in rel for x in r if x not in members)
    keep = {x for x, _ in ext.most_common(12)}
    rel = {(a, b) for a, b in rel if (a in members or a in keep) and (b in members or b in keep)}
    L.append(f'subgraph cluster_ext {{ label="{title_ext}" fontname="Carlito" fontsize=13 fontcolor="#{GREY}" color="#{LINE}" style="rounded,dashed";')
    L += [f'"{t}" [label={_er_label(t, t in S.owned, S) if t in S.owned else _er_label(t, False, S)}];' for t in sorted(keep)]
    L.append("}")
    for a_, b_ in sorted(rel):
        L.append(f'"{a_}" -> "{b_}" [arrowhead=crow color="#{GREY if a_ in keep else S.accent}" penwidth=1.3];')
    L.append("}")
    return dot(path, "\n".join(L))


def logical(doc, S, rel, single_max=24, group_max=26):
    owned = sorted(S.owned)
    if not owned:
        doc.callout(f"{S.code} no es propietario de tablas: la información que usa pertenece a {'otros dominios' if S.mode == 'tobe' else 'otras aplicaciones'}.", "info", "Sin tablas propias.")
        return
    gdefs = GROUPS_F04 if S.code in F04 else GROUPS_GENERIC
    deg = _degree(rel)
    placed, groups = set(), []
    for gname, pred in gdefs:
        mem = sorted(t for t in owned if t not in placed and pred(t))
        placed |= set(mem)
        if mem:
            groups.append((gname, mem))
    other = "Otros dominios" if S.mode == "tobe" else "Otras aplicaciones"
    excl = "Se omiten las columnas y relaciones de auditoría con m_appuser."
    if len(owned) <= (single_max if S.code == "DOM-F04" else 16):
        doc.figure(_er(S, S.w / "er.png", groups, rel, other), f"Modelo de datos de {S.code}: tablas propias agrupadas y tablas de {other.lower()} a las que se hace referencia (gris). {excl}", 17)
        return
    for i, (gname, mem) in enumerate(groups):
        note = ""
        if len(mem) > group_max:
            note = f" Se muestran las {group_max} tablas con más relaciones de {len(mem)}."
            mem = sorted(sorted(mem, key=lambda t: (-deg[t], t))[:group_max])
        doc.figure(_er(S, S.w / f"er_{i}.png", [(gname, mem)], rel, f"{other} y otros grupos"),
                   f"Modelo de datos de {S.code} — {gname}: {len(mem)} tablas propias y las tablas relacionadas de otros grupos o de {other.lower()} (gris).{note} {excl}", 17)


def crud(doc, S):
    if not S.frs:
        return
    fams = [k for k, _ in collections.Counter(S.group(f) for f in S.frs).most_common()]
    M = [[sum(1 for f in S.frs if S.group(f) == fm and verb(f["operation"]) == v) for v in VERBS] for fm in fams]
    doc.figure(PR.heatmap(S.w / "crud.png", fams, VERBS, M, title="Matriz de operaciones sobre los datos"),
               f"Funcionalidades por {S.group_kind} y tipo de operación sobre los datos: alta, consulta, modificación, cambio de estado, movimiento y baja.", 16)


def data(doc, S, h2=True):
    rel = relations(S)
    if h2:
        doc.h2("Modelo conceptual")
    conceptual(doc, S, rel)
    if h2:
        doc.h2("Modelo lógico de datos")
    logical(doc, S, rel)
    if h2:
        doc.h2("Operaciones sobre los datos")
    crud(doc, S)


def trace_chart(doc, S, reqs, covered, tc):
    cats = [k for k, _ in tc.most_common()]
    linked = [sum(1 for r in reqs if r["type"] == t and r["requirement_id"] in covered) for t in cats]
    doc.figure(PR.stacked_h(S.w / "trace.png", [TYPE_ES.get(k, k) for k in cats], [("Vinculados a una ficha funcional", linked),
                                                                                 ("Trazados solo a su evidencia", [tc[k] - l for k, l in zip(cats, linked)])],
                            title="Trazabilidad por tipo de requisito"),
               f"Los {n(sum(tc.values()))} requisitos tienen evidencia en el código; {n(sum(linked))} están además vinculados a la ficha funcional en la que se aplican.", 15)
