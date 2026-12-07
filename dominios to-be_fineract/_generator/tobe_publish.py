"""TO-BE registries per domain and root (master prompt §14-§17). All proposals are PROPOSED unless observed."""
import collections
import json

import tobe_model as T
from tobe_model import DOM, DOMAINS, P, domain_folder
from common import APP_BY_ID, COMMIT, TOBE, TODAY, wcsv, wjson, wjsonl
from diagrams import context_png, mermaid_context, mermaid_er

MAP = T.build_mapping()
OWN = {m["requirement_id"]: m for m in MAP if m["role"] == "OWNER"}
SECS = collections.defaultdict(list)
for m in MAP:
    if m["role"] != "OWNER":
        SECS[m["requirement_id"]].append(m)
REQ_BY_ID = {r["requirement_id"]: r for r in P.R}
DOM_REQS = collections.defaultdict(list)
for m in MAP:
    DOM_REQS[m["target_domain"]].append(m)
ROLE_ORDER = {"OWNER": 0, "ORCHESTRATOR": 1, "PARTICIPANT": 2, "CONSUMER": 3}

# ---- table ownership (DATA requirement owner) and consumers via FKs
TAB_OWNER, TAB_REQ = {}, {}
for r in P.R:
    if r["type"] == "DATA" and r["title"].startswith("Tabla "):
        n = r["title"].split()[1]
        TAB_OWNER[n.lower()] = OWN[r["requirement_id"]]["target_domain"]
        TAB_REQ[n.lower()] = r["requirement_id"]
TABLES = {t["name"].lower(): t for t in P.X["tables"] if not t.get("dropped")}
TAB_CONS = collections.defaultdict(set)
for t in TABLES.values():
    for fk in t.get("fks") or []:
        ref = fk["ref_table"].lower()
        if ref in TAB_OWNER and TAB_OWNER.get(t["name"].lower()) and TAB_OWNER[ref] != TAB_OWNER[t["name"].lower()]:
            TAB_CONS[ref].add(TAB_OWNER[t["name"].lower()])

# ---- endpoints / events per domain
LOC = collections.defaultdict(list)
for r in P.R:
    for c in r.get("code_references") or []:
        a, _, b = (c.get("lines") or "").partition("-")
        if a.isdigit():
            LOC[c["file"]].append((int(a), int(b or a), OWN[r["requirement_id"]]["target_domain"], r["requirement_id"]))


def owner_at(f, ln, app):
    hits = [x for x in LOC.get(f, ()) if x[0] - 3 <= ln <= x[1] + 3]
    if hits:
        c = collections.Counter(h[2] for h in hits).most_common(1)[0][0]
        return c, [h[3] for h in hits if h[2] == c][:5]
    return T.APP_DOM[app], []


EP = collections.defaultdict(list)
for e in P.X["endpoints"]:
    d, src = owner_at(e["file"], e["line"], e["app_id"])
    EP[d].append({**e, "source_requirements": src})
EVT = collections.defaultdict(list)
for e in P.X["events"]:
    if "/src/test/" in e["file"]:
        continue
    d, src = owner_at(e["file"], e.get("decl_line") or e["line"], e["app_id"])
    EVT[d].append({**e, "source_requirements": src})

# ---- domain dependencies
DEP = collections.defaultdict(lambda: {"count": 0, "types": collections.Counter(), "evidence": []})
for d in P.DEPS:
    s, t = d["source"], d["target"]
    if not s.startswith("APP-") or d["type"] == "BUILD_MODULE":
        continue
    ds = T.APP_DOM[s]
    dt = T.APP_DOM.get(t, t)
    if ds == dt:
        continue
    k = (ds, dt)
    DEP[k]["count"] += d["count"] or 1
    DEP[k]["types"]["AS-IS " + d["type"]] += 1
    DEP[k]["evidence"] += [x for x in (d.get("evidence_ids") or []) if x][:2]
for m in MAP:
    if m["role"] != "OWNER":
        k = (m["target_domain"], OWN[m["requirement_id"]]["target_domain"])
        DEP[k]["count"] += 1
        DEP[k]["types"]["REQ " + m["role"]] += 1
for tn, cons in TAB_CONS.items():
    for c in cons:
        k = (c, TAB_OWNER[tn])
        DEP[k]["count"] += 1
        DEP[k]["types"]["DATA_REFERENCE"] += 1
STYLE = {"AS-IS CODE_IMPORT": "SYNC_API", "AS-IS DATA_FOREIGN_KEY": "ID_REFERENCE + QUERY_API", "AS-IS EVENT_PUBLICATION": "ASYNC_EVENT",
         "AS-IS EXTERNAL_INTEGRATION": "ADAPTER", "AS-IS RUNTIME_INFRASTRUCTURE": "PLATFORM_SERVICE", "REQ CONSUMER": "SYNC_API",
         "REQ PARTICIPANT": "POLICY/EVENT_HOOK", "REQ ORCHESTRATOR": "ORCHESTRATION (COB step)", "DATA_REFERENCE": "ID_REFERENCE + QUERY_API"}


def dep_list():
    out = []
    for i, ((s, t), v) in enumerate(sorted(DEP.items()), 1):
        ext = not t.startswith("DOM-")
        styles = sorted({STYLE.get(k, "SYNC_API") for k in v["types"]})
        out.append({"dependency_id": f"TDEP-{i:04d}", "source_domain": s, "target": t, "target_kind": "EXTERNAL_SYSTEM" if ext else "DOMAIN",
                    "weight": v["count"], "as_is_basis": dict(v["types"]), "proposed_styles": styles, "evidence_ids": sorted(set(v["evidence"]))[:6],
                    "status": "PROPOSED", "classification": "OBSERVED_AS_IS_DEPENDENCY" if any(k.startswith("AS-IS") for k in v["types"]) else "DERIVED_FROM_MAPPING"})
    return out


DEPS = dep_list()


def fr_rows(d):
    by = collections.defaultdict(list)
    for m in DOM_REQS[d]:
        if m["role"] == "OWNER":
            by[m["capability"] or "General"].append(m)
    rows = []
    for i, (cap, ms) in enumerate(sorted(by.items(), key=lambda x: -len(x[1])), 1):
        tc = collections.Counter(m["requirement_type"] for m in ms)
        apps = sorted({m["as_is_application"] for m in ms})
        rows.append({"requirement_id": f"{d}-FR-{i:03d}", "domain_id": d, "type": "FUNCTIONAL", "title": f"Capacidad «{cap}»",
                     "description": f"{DOM[d][2]} debe proporcionar la capacidad «{cap}» preservando los {len(ms)} requisitos AS-IS heredados "
                                    f"({', '.join(f'{k} {v}' for k, v in tc.most_common())}) de {', '.join(apps)}.",
                     "source_requirements": [m["requirement_id"] for m in ms], "source_applications": apps,
                     "mapping_types": dict(collections.Counter(m["mapping_type"] for m in ms)),
                     "acceptance_criteria": [f"Given cualquiera de los {len(ms)} requisitos heredados, When se ejecuta su escenario derivado del AS-IS, Then el resultado es equivalente al observado en {COMMIT[:10]}."],
                     "status": "PROPOSED", "origin": "INHERITED_CONSOLIDATED"})
    return rows


def tr_rows(d):
    own = [m for m in DOM_REQS[d] if m["role"] == "OWNER"]
    by = collections.defaultdict(list)
    for m in own:
        by[m["requirement_type"]].append(m["requirement_id"])
    apps = sorted({m["as_is_application"] for m in own})
    fnd = [f for a in apps for f in P.FND[a]]
    tabs = [t for t, o in TAB_OWNER.items() if o == d]
    legacy = sum(P.CTX[a]["handlers_legacy"] for a in DOM[d][5])
    spec = [("API", "Contrato de API versionado", f"Exponer las {len(EP[d])} operaciones heredadas mediante el contrato contracts/openapi.json, preservando rutas, métodos, parámetros y semántica de error.", by["INT"] + by["FR"]),
            ("DAT", "Propiedad exclusiva de datos", f"Ser el único escritor de las {len(tabs)} tablas asignadas; otros dominios referencian por identificador y consultan por API o eventos.", by["DATA"]),
            ("EVT", "Publicación de eventos de dominio", f"Publicar los {len(EVT[d])} eventos heredados con esquema Avro mediante outbox transaccional (contracts/asyncapi.json).", [e for ev in EVT[d] for e in ev["source_requirements"]]),
            ("SEC", "Autorización por permisos heredados", "Aplicar los códigos de permiso heredados mediante Identidad y Control de Acceso (DOM-T01), sin ampliar privilegios.", by["AUTH"] + by["SEC"]),
            ("VAL", "Validación de entradas", "Conservar validaciones de campo, obligatoriedad, longitudes y formatos de los requisitos VAL/FLD heredados.", by["VAL"] + by["FLD"]),
            ("ERR", "Modelo de errores", "Conservar códigos y mensajes de error de negocio (ERR) en el modelo de errores de la API.", by["ERR"]),
            ("TRX", "Límites transaccionales", "Preservar los límites transaccionales y la atomicidad observados (TRX).", by["TRX"]),
            ("BAT", "Participación en COB/batch", "Registrar pasos COB y jobs heredados en la orquestación DOM-T03 con la misma secuencia y condiciones.", by["BAT"]),
            ("CFG", "Configuración por tenant", "Mantener la configuración heredada (CFG) con alcance por tenant.", by["CFG"]),
            ("NFR", "Requisitos no funcionales heredados", "Preservar NFR heredados (resiliencia, caché, rendimiento, observabilidad) y medir los no conocidos antes de fijar objetivos.", by["NFR"] + by["OPS"]),
            ("CMD", "Pipeline de comandos tipado", f"Migrar las escrituras al pipeline tipado FSIP-5 (CommandDispatcher); {legacy} handlers legacy en las aplicaciones de origen.", by["FR"] if legacy else []),
            ("FND", "Remediación de findings AS-IS", f"Resolver o aceptar formalmente los {len(fnd)} findings de las aplicaciones de origen.", [f["finding_id"] for f in fnd])]
    rows = []
    for code, title, desc, src in spec:
        if not src:
            continue
        rows.append({"requirement_id": f"{d}-TR-{code}", "domain_id": d, "type": "TECHNICAL", "title": title, "description": desc,
                     "source_requirements": sorted(set(src)), "status": "PROPOSED", "origin": "DERIVED_FROM_AS_IS"})
    return rows


def openapi(d):
    paths = collections.defaultdict(dict)
    for e in EP[d]:
        op = {"operationId": e.get("operation_id") or e["java_method"], "summary": e.get("summary") or e["java_method"], "tags": [e.get("tag") or DOM[d][2]],
              "x-as-is": {"class": e["class"], "method": e["java_method"], "file": e["file"], "line": e["line"], "application": e["app_id"],
                          "permissions": e.get("permissions"), "typed_dispatch": e.get("typed_dispatch"), "requirements": e["source_requirements"]},
              "parameters": [{"name": q, "in": "query", "required": False, "schema": {"type": "string"}} for q in (e.get("query_params") or [])],
              "responses": {"200": {"description": "Respuesta heredada del AS-IS"}, "400": {"description": "Error de validación (PlatformApiDataValidationException)"},
                            "403": {"description": "Sin permiso"}, "404": {"description": "Recurso no encontrado"}}}
        prev = paths[e["path"]].get(e["method"].lower())
        if prev:  # same path+method with different @Consumes (content negotiation) → one operation, several variants
            prev.setdefault("x-as-is-variants", []).append({**op["x-as-is"], "consumes": e.get("consumes")})
            continue
        if e.get("consumes"):
            op["x-as-is"]["consumes"] = e["consumes"]
        paths[e["path"]][e["method"].lower()] = op
    return {"openapi": "3.0.3", "info": {"title": f"{d} {DOM[d][2]} — API heredada (PROPOSED)", "version": "0.1.0-proposed",
                                         "description": f"Superficie de API heredada de apache/fineract@{COMMIT[:12]}. Rutas preservadas; contrato propuesto, no implementado."},
            "servers": [{"url": "/fineract-provider/api", "description": "Base path AS-IS"}],
            "components": {"securitySchemes": {"basicAuth": {"type": "http", "scheme": "basic"}, "oauth2": {"type": "oauth2", "flows": {}}},
                           "parameters": {"tenant": {"name": "Fineract-Platform-TenantId", "in": "header", "required": True, "schema": {"type": "string"}}}},
            "security": [{"basicAuth": []}, {"oauth2": []}], "paths": dict(sorted(paths.items()))}


def asyncapi(d):
    ch = {}
    for e in EVT[d]:
        ch[e["type"]] = {"description": f"Evento heredado {e['class']} (extiende {e.get('extends')})",
                         "subscribe": {"message": {"name": e["type"], "contentType": "application/avro", "x-as-is": {"file": e["file"], "line": e["line"], "requirements": e["source_requirements"]}}}}
    return {"asyncapi": "2.6.0", "info": {"title": f"{d} {DOM[d][2]} — eventos (PROPOSED)", "version": "0.1.0-proposed"},
            "servers": {"kafka": {"url": "kafka:9092", "protocol": "kafka", "description": "Placeholder de entorno; el broker real depende del despliegue"}},
            "defaultContentType": "application/avro", "channels": dict(sorted(ch.items()))}


def open_questions(d):
    q = ["Confirmar con negocio las reglas marcadas UNKNOWN en los requisitos heredados.",
         "Definir NFR objetivo (latencia, volumen, disponibilidad); el AS-IS no los documenta (NOT_ACCESSIBLE).",
         "Validar el comportamiento observado de la UI externa (openMF/web-app), no accesible en este análisis."]
    extra = {"DOM-F03": ["¿Se mantiene Working Capital Loan dentro de Cumplimiento de Préstamos o se separa cuando madure (hoy en fineract-working-capital-loan)?"],
             "DOM-F08": ["Aprobar la división de la definición de producto (ADR-002); alternativa: mantenerla en cada dominio de cumplimiento."],
             "DOM-F05": ["BIAN no define un Service Domain de capital social cooperativo; validar si el dominio se justifica por sí mismo."],
             "DOM-F06": ["El AS-IS no tiene rails SEPA/SWIFT/RTGS; confirmar si quedan fuera de alcance (no se crean por existir en BIAN)."],
             "DOM-T04": ["Aprobar la sustitución del pipeline legacy de comandos (ADR-003) y la retirada de las extensiones acme de ejemplo (ADR-009)."],
             "DOM-T02": ["Elegir broker objetivo (Kafka o JMS); ambos están soportados en el AS-IS."],
             "DOM-F02": ["No hay motor de scoring en el AS-IS; confirmar si Underwriting debe ampliarse o mantenerse manual."]}
    return q + extra.get(d, [])


def write_domain(d):
    dd = TOBE / domain_folder(d)
    (dd / "contracts").mkdir(parents=True, exist_ok=True)
    (dd / "diagrams").mkdir(exist_ok=True)
    rows = sorted(DOM_REQS[d], key=lambda m: (ROLE_ORDER[m["role"]], m["requirement_id"]))
    fr, tr = fr_rows(d), tr_rows(d)
    wjsonl(dd / "functional-requirements.jsonl", fr)
    wjsonl(dd / "technical-requirements.jsonl", tr)
    inh = [{"requirement_id": m["requirement_id"], "role": m["role"], "mapping_type": m["mapping_type"], "as_is_application": m["as_is_application"],
            "requirement_type": m["requirement_type"], "capability": m["capability"], "title": m["title"], "applicability": m["applicability"],
            "approval_status": m["approval_status"]} for m in rows]
    wcsv(dd / "inherited-requirements.csv", inh)
    trace = []
    for x in fr + tr:
        for s in x["source_requirements"]:
            trace.append({"to_be_requirement": x["requirement_id"], "source": s, "domain_id": d, "relation": "DERIVED_FROM" if x["type"] == "TECHNICAL" else "PRESERVES"})
    wcsv(dd / "traceability.csv", trace)
    tabs = sorted(t for t, o in TAB_OWNER.items() if o == d)
    owner_rows = [{"table": t, "owner_domain": d, "consumer_domains": ";".join(sorted(TAB_CONS.get(t, ()))), "columns": len(TABLES[t]["columns"]) if t in TABLES else "",
                   "as_is_requirement": TAB_REQ[t], "write_access": "OWNER_ONLY (PROPOSED)"} for t in tabs]
    wcsv(dd / "data-ownership.csv", owner_rows, ["table", "owner_domain", "consumer_domains", "columns", "as_is_requirement", "write_access"])
    wjson(dd / "data-model.json", {"domain_id": d, "status": "PROPOSED", "tables": [{"name": t, "columns": TABLES[t]["columns"], "fks": TABLES[t].get("fks"),
                                                                                     "as_is_requirement": TAB_REQ[t]} for t in tabs if t in TABLES]})
    deps_out = [x for x in DEPS if x["source_domain"] == d]
    deps_in = [x for x in DEPS if x["target"] == d]
    wjson(dd / "integrations.json", {"domain_id": d, "outbound": deps_out, "inbound": deps_in, "apis": len(EP[d]), "events": [e["type"] for e in EVT[d]]})
    wjson(dd / "contracts" / "openapi.json", openapi(d))
    wjson(dd / "contracts" / "asyncapi.json", asyncapi(d))
    inb = [(x["source_domain"], DOM[x["source_domain"]][2]) for x in deps_in][:30]
    outb = [(x["target"], DOM[x["target"]][2]) for x in deps_out if x["target"].startswith("DOM-")][:30]
    ext = [(x["target"], P.EXTS[x["target"]]["name"].split(" (")[0]) for x in deps_out if x["target"] in P.EXTS][:12]
    context_png(dd / "diagrams" / "context.png", (d, DOM[d][2]), inb, outb, ext, f"Contexto TO-BE (PROPOSED) — {d}")
    (dd / "diagrams" / "context.mmd").write_text(mermaid_context((d, DOM[d][2]), inb, outb, ext), encoding="utf-8")
    if tabs:
        tl = [TABLES[t] for t in tabs if t in TABLES]
        (dd / "diagrams" / "data-model.mmd").write_text(mermaid_er(tl, [(t["name"], fk) for t in tl for fk in (t.get("fks") or [])]), encoding="utf-8")
    oq = open_questions(d)
    (dd / "open-questions.md").write_text("\n".join([f"# Open questions — {d} {DOM[d][2]}", ""] + [f"{i}. {x}" for i, x in enumerate(oq, 1)]) + "\n", encoding="utf-8")
    adrs = [a for a in ADRS if d in a[3] or "*" in a[3]]
    (dd / "decisions.md").write_text("\n".join([f"# Decisiones — {d}", ""] + [f"- **{a[0]}** {a[1]} (estado: {a[4]}). Ver [architecture-decisions.md](../architecture-decisions.md#{a[0].lower()})." for a in adrs]) + "\n", encoding="utf-8")
    mt = collections.Counter(m["mapping_type"] for m in rows if m["role"] == "OWNER")
    rl = collections.Counter(m["role"] for m in rows)
    L = [f"# {d} — {DOM[d][2]}", "", f"Tipo: {DOM[d][3]} · Estado: PROPOSED · Aplicaciones AS-IS principales: {', '.join(f'{a} {APP_BY_ID[a][2]}' for a in DOM[d][5])}", "",
         DOM[d][4], "", "## Alineamiento BIAN (12.0.0)", "", "| Service Domain | Business Domain | Business Area | Alineamiento | Nota |", "|---|---|---|---|---|"]
    for s, al, note in DOM[d][6]:
        par = T.BIAN[s]["parents"]
        L.append(f"| {s} | {par[0] if par else '—'} | {par[-1] if par else '—'} | {al} | {note} |")
    L += ["", "## Requisitos", "", f"- Heredados como propietario: {rl['OWNER']} · orquestador {rl['ORCHESTRATOR']} · participante {rl['PARTICIPANT']} · consumidor {rl['CONSUMER']}",
          f"- Tipos de mapping (propietario): {', '.join(f'{k} {v}' for k, v in mt.most_common())}", f"- Requisitos funcionales consolidados: {len(fr)} · técnicos: {len(tr)}",
          f"- APIs heredadas: {len(EP[d])} · eventos: {len(EVT[d])} · tablas propias: {len(tabs)}", "", "## Artefactos", "",
          f"- [SDD funcional](SDD-FUNCIONAL-{d}.docx) · [SDD técnico](SDD-TECNICO-{d}.docx) · [Especificación de integración](ESPEC-INTEGRACION-{d}.docx)",
          "- [Requisitos funcionales](functional-requirements.jsonl) · [técnicos](technical-requirements.jsonl) · [heredados](inherited-requirements.csv) · [trazabilidad](traceability.csv)",
          "- [Integraciones](integrations.json) · [modelo de datos](data-model.json) · [ownership](data-ownership.csv) · [decisiones](decisions.md) · [open questions](open-questions.md)",
          "- Contratos: [OpenAPI](contracts/openapi.json) · [AsyncAPI](contracts/asyncapi.json) · Diagramas: [contexto](diagrams/context.mmd), [PNG](diagrams/context.png)"
          + (" · [modelo de datos](diagrams/data-model.mmd)" if tabs else ""), "",
          "Los dominios no equivalen a microservicios, repositorios ni unidades de despliegue (ADR-001).", ""]
    (dd / "README.md").write_text("\n".join(L), encoding="utf-8")
    return fr, tr


ADRS = [
    ("ADR-001", "Los dominios son límites lógicos; primera etapa como monolito modular con fronteras verificadas", "El AS-IS es un monolito modular con ciclos entre 22 aplicaciones y FKs cruzadas; separar despliegues sin romper ciclos aumentaría el riesgo.", ["*"], "PROPOSED"),
    ("ADR-002", "Definición de producto separada en Catálogo de Productos y Precios", "Productos de préstamo, ahorro, acciones y working capital se definen en dominios de cumplimiento; se propone centralizarlos (SPLIT). Requiere aprobación.", ["DOM-F08", "DOM-F03", "DOM-F04", "DOM-F05"], "PENDING_APPROVAL"),
    ("ADR-003", "Escrituras mediante pipeline tipado FSIP-5", "AGENTS.md documenta la migración a CommandDispatcher; los requisitos del pipeline legacy se marcan TECHNICAL_REPLACEMENT_PROPOSED.", ["DOM-T04", "*"], "PENDING_APPROVAL"),
    ("ADR-004", "Propiedad exclusiva de tablas y sustitución de FKs cruzadas por referencias por ID", "Las FKs entre aplicaciones (finding DAT) se mantienen en la etapa 1 y se sustituyen por referencias + API/eventos en etapas posteriores.", ["*"], "PROPOSED"),
    ("ADR-005", "Eventos de dominio con outbox y Avro", "Se conserva el patrón observado (m_external_event + Avro + Kafka/JMS) como contrato asíncrono.", ["DOM-T02", "*"], "PROPOSED"),
    ("ADR-006", "Multi-tenancy como capacidad de plataforma", "Se conserva la resolución de tenant por cabecera y BD/esquema por tenant (SECURITY.md).", ["DOM-T04", "DOM-T01"], "PROPOSED"),
    ("ADR-007", "Controles delegados al operador se mantienen fuera del dominio", "TLS, WAF, rate limiting, cifrado en reposo y OAuth2 IdP siguen siendo responsabilidad operativa (SECURITY.md); se documentan como requisitos de plataforma.", ["DOM-T01", "DOM-T04"], "PROPOSED"),
    ("ADR-008", "UI fuera de alcance", "La UI y el self-service son repositorios externos NOT_ACCESSIBLE; no se crea dominio de canales.", ["*"], "PROPOSED"),
    ("ADR-009", "Extensiones de ejemplo acme como candidatas a retirada", "custom/acme son ejemplos del mecanismo de extensión; se propone su retirada sólo con aprobación. El mecanismo se preserva.", ["DOM-T04"], "PENDING_APPROVAL"),
    ("ADR-010", "No se crean dominios sin evidencia AS-IS", "Tarjetas, comercio exterior y rails SEPA/SWIFT existen en BIAN pero no en Fineract; no se crean dominios para ellos.", ["*"], "PROPOSED"),
]


def root(frs, trs):
    wcsv(TOBE / "as-is-to-to-be-traceability.csv", MAP)
    inv = []
    for d in DOMAINS:
        rows = DOM_REQS[d[0]]
        inv.append({"domain_id": d[0], "name": d[2], "kind": d[3], "purpose": d[4], "primary_as_is_applications": ";".join(d[5]),
                    "bian_service_domains": "; ".join(s for s, _, _ in d[6]), "owned_requirements": sum(1 for m in rows if m["role"] == "OWNER"),
                    "supporting_requirements": sum(1 for m in rows if m["role"] != "OWNER"), "functional_requirements": len(frs[d[0]]), "technical_requirements": len(trs[d[0]]),
                    "apis": len(EP[d[0]]), "events": len(EVT[d[0]]), "owned_tables": sum(1 for o in TAB_OWNER.values() if o == d[0]), "status": "PROPOSED", "folder": domain_folder(d[0])})
    wcsv(TOBE / "domain-inventory.csv", inv)
    dm = []
    for d in DOMAINS:
        for s, al, note in d[6]:
            par = T.BIAN[s]["parents"]
            dm.append({"domain_id": d[0], "domain_name": d[2], "bian_version": T.BIAN_VERSION, "bian_business_area": par[-1] if par else "", "bian_business_domain": par[0] if par else "",
                       "bian_service_domain": s, "bian_stereotype": T.BIAN[s]["stereotype"] or "(no clasificado en la vista matriz)", "alignment": al,
                       "justification": note, "differences": "" if al == "FULL" else "Cobertura parcial del alcance BIAN; ver nota", "business_capabilities": "; ".join(sorted({m["capability"] for m in DOM_REQS[d[0]] if m["role"] == "OWNER"}))[:600],
                       "service_operations": "Inferidas de las APIs heredadas (contracts/openapi.json); no se asignan Service Operations BIAN oficiales",
                       "source_requirements": sum(1 for m in DOM_REQS[d[0]] if m["role"] == "OWNER"), "mapped_on": TODAY})
    wcsv(TOBE / "domain-mapping.csv", dm)
    master = [x for d in DOMAINS for x in frs[d[0]] + trs[d[0]]]
    master += [{"requirement_id": f"{m['target_domain']}-INH-{m['requirement_id']}", "domain_id": m["target_domain"], "type": "INHERITED", "title": m["title"],
                "source_requirements": [m["requirement_id"]], "role": m["role"], "mapping_type": m["mapping_type"], "status": "PROPOSED", "origin": "AS_IS"} for m in MAP]
    wjsonl(TOBE / "requirements-master.jsonl", master)
    wjson(TOBE / "domain-dependencies.json", {"generated": TODAY, "dependencies": DEPS})
    integ = [{"integration_id": f"TINT-{i:04d}", **{k: x[k] for k in ("source_domain", "target", "target_kind", "proposed_styles", "as_is_basis", "evidence_ids")},
              "contract": f"{domain_folder(x['target'])}/contracts/openapi.json" if x["target"].startswith("DOM-") else "Adaptador externo (contrato del proveedor NOT_ACCESSIBLE)",
              "status": "PROPOSED"} for i, x in enumerate(DEPS, 1)]
    for d in DOMAINS:
        for e in EVT[d[0]]:
            integ.append({"integration_id": f"TINT-E{len(integ):04d}", "source_domain": d[0], "target": "EVENT_BROKER", "target_kind": "ASYNC_CHANNEL", "proposed_styles": ["ASYNC_EVENT"],
                          "as_is_basis": {"event": e["type"]}, "evidence_ids": [], "contract": f"{domain_folder(d[0])}/contracts/asyncapi.json", "status": "PROPOSED"})
    wjson(TOBE / "integration-master.json", {"generated": TODAY, "integrations": integ})
    own = [{"table": t, "owner_domain": o, "consumer_domains": ";".join(sorted(TAB_CONS.get(t, ()))), "as_is_application": P.TABLE_APP.get(t, ""),
            "as_is_requirement": TAB_REQ[t], "status": "PROPOSED"} for t, o in sorted(TAB_OWNER.items())]
    wcsv(TOBE / "data-ownership-matrix.csv", own)
    L = ["# Decisiones de arquitectura (TO-BE Fineract)", "", f"Fecha {TODAY}. Todas las decisiones están PROPOSED o PENDING_APPROVAL; ninguna se ha implementado.", ""]
    for a in ADRS:
        L += [f"## {a[0]}", "", f"**{a[1]}**", "", f"- Contexto y justificación: {a[2]}", f"- Dominios afectados: {', '.join(a[3]).replace('*', 'todos')}", f"- Estado: {a[4]}", ""]
    (TOBE / "architecture-decisions.md").write_text("\n".join(L), encoding="utf-8")
    assigned = {m["requirement_id"] for m in MAP if m["role"] == "OWNER" and m["mapping_type"] != "PENDING_MAPPING"}
    un = [{"requirement_id": r["requirement_id"], "as_is_application": r["application_id"], "reason": "Sin dominio propietario"} for r in P.R if r["requirement_id"] not in assigned]
    wcsv(TOBE / "unassigned-requirements.csv", un, ["requirement_id", "as_is_application", "reason"])
    cov = {"generated": TODAY, "as_is_requirements": len(P.R), "mapped_requirements": len(assigned), "unassigned": len(un), "mapping_rows": len(MAP),
           "mapping_types_owner": dict(collections.Counter(m["mapping_type"] for m in MAP if m["role"] == "OWNER")),
           "roles": dict(collections.Counter(m["role"] for m in MAP)), "domains": len(DOMAINS),
           "pending_approval": sum(1 for m in MAP if m["role"] == "OWNER" and m["approval_status"] == "PENDING_APPROVAL"),
           "retirement_candidates": sum(1 for m in MAP if m["role"] == "OWNER" and m["mapping_type"] == "RETIREMENT_CANDIDATE"),
           "functional_requirements": sum(len(v) for v in frs.values()), "technical_requirements": sum(len(v) for v in trs.values()),
           "apis": sum(len(v) for v in EP.values()), "events": sum(len(v) for v in EVT.values()), "tables_owned": len(TAB_OWNER), "dependencies": len(DEPS)}
    wjson(TOBE / "modernization-coverage.json", cov)
    return cov


def main():
    frs, trs = {}, {}
    for d in DOMAINS:
        frs[d[0]], trs[d[0]] = write_domain(d[0])
    cov = root(frs, trs)
    print(json.dumps(cov, ensure_ascii=False))


if __name__ == "__main__":
    main()
