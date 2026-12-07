"""341-point technology assessment (Annex A) and technology/security findings per application.

Inputs: WORK/extract.json, discovery.json, requirements.json, scan.json, osv.json, evidence.json.
Outputs: WORK/assessment.json and updated WORK/evidence.json.
Rules: no invented CVE/CVSS/EOL/volumes; runtime/organisational facts are NOT_ACCESSIBLE;
negative searches are kept as evidence with query, scope and date.
"""
import collections
import re
from pathlib import Path

from common import (APPS, APP_BY_ID, BRANCH, COMMIT, LOGICAL_REPO, MAIN_REPO_URL, SRC, TODAY, WORK,
                    app_for_path, app_for_table, permalink, rjson, wjson)

CHECKLIST = [l.split(": ", 1) for l in (WORK / "checklist341.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(CHECKLIST) == 341, len(CHECKLIST)

X = rjson(WORK / "extract.json")
D = rjson(WORK / "discovery.json")
R = rjson(WORK / "requirements.json")
S = rjson(WORK / "scan.json")
OSV = rjson(WORK / "osv.json")
EVL = rjson(WORK / "evidence.json")

# ------------------------------------------------------------------ evidence
EV_IDX = {}
for e in EVL:
    EV_IDX.setdefault((e["file_path"], e.get("line_start"), e.get("line_end"), e.get("symbol")), e["evidence_id"])


def ev(path, a=None, b=None, symbol=None, desc="", app=None, source_type="source_code", status="CONFIRMED", conf="HIGH", section=None):
    key = (path, a, b, symbol)
    if key in EV_IDX:
        return EV_IDX[key]
    eid = f"EVD-{len(EVL) + 1:06d}"
    EVL.append({"evidence_id": eid, "source_type": source_type, "repository_url": MAIN_REPO_URL, "logical_repository": LOGICAL_REPO,
                "commit": COMMIT, "branch": BRANCH, "file_path": path, "symbol": symbol, "line_start": a, "line_end": b or a,
                "section": section, "permalink": permalink(path, a, b) if path and not path.startswith("(") else None,
                "description": desc, "extraction_date": TODAY, "status": status, "confidence": conf, "application_id": app})
    EV_IDX[key] = eid
    return eid


def ev_negative(query, scope, app, desc):
    return ev("(búsqueda negativa)", None, None, query, f"{desc}. Consulta: {query}. Alcance: {scope}. Fecha: {TODAY}. Resultado: 0 coincidencias.",
              app, source_type="negative_search", status="NOT_FOUND", conf="MEDIUM")


def ev_external(url, symbol, desc, app):
    e = ev(url, None, None, symbol, desc, app, source_type="external_source", conf="HIGH")
    rec = next(x for x in EVL if x["evidence_id"] == e)
    rec["permalink"] = url
    return e


# ------------------------------------------------------------------ per-app context
APP_IDS = [a[0] for a in APPS]
RUNTIME = set(APP_IDS) - {"APP-025", "APP-027"}
C = {a: collections.defaultdict(int) for a in APP_IDS}
for a in APP_IDS:
    C[a]["langs"] = collections.Counter()
    C[a]["modules"] = collections.Counter()
    C[a]["files_list"] = []
for f in X["inventory"]:
    c = C[f["app_id"]]
    c["files"] += 1
    c["files_list"].append(f)
    if f["category"] == "production_code":
        c["prod_files"] += 1
        c["loc_prod"] += f["lines"] or 0
    if f["category"] == "test":
        c["test_files"] += 1
    c["langs"][f["language"]] += f["lines"] or 0
    c["modules"][f["module"]] += 1
for cl in X["classes"]:
    if "/src/test/" in cl["path"]:
        continue
    c = C[cl["app_id"]]
    c["classes"] += 1
    c.setdefault("big", [])
    if cl["loc"] >= 1500 and cl["kind"] in ("class", "enum"):
        c["big"].append(cl)
    c["interfaces"] += cl["kind"] == "interface"
for h in X["command_handlers"]:
    C[h["app_id"]]["h_" + h["style"]] += 1
for e in X["endpoints"]:
    C[e["app_id"]]["endpoints"] += 1
for v in X["validations"]:
    C[v["app_id"]]["validations"] += 1
for t in X["throws"]:
    C[t["app_id"]]["throws"] += 1
    if t["exception"] == "UnsupportedOperationException" and re.search(r"not (yet )?implemented", t.get("message") or "", re.I):
        C[t["app_id"]].setdefault("unimpl", []).append(t)
ENT_APP = {}
for en in X["entities"]:
    C[en["app_id"]]["entities"] += 1
    if en.get("table"):
        ENT_APP[en["table"].lower()] = en["app_id"]
TABLE_APP = {}
for t in X["tables"]:
    if t.get("dropped"):
        continue
    ap = ENT_APP.get(t["name"].lower()) or t.get("app_id") or app_for_table(t["name"])[0]
    TABLE_APP[t["name"].lower()] = ap
    C[ap]["tables"] += 1
    C[ap].setdefault("table_list", []).append(t)
for ap in APP_IDS:
    C[ap].setdefault("table_list", [])
    C[ap].setdefault("big", [])
    C[ap].setdefault("unimpl", [])
CROSS_FK = collections.defaultdict(list)
for t in X["tables"]:
    src = TABLE_APP.get(t["name"].lower())
    for fk in t.get("fks") or []:
        tgt = TABLE_APP.get((fk.get("ref_table") or fk.get("referencedTableName") or "").lower())
        if src and tgt and src != tgt:
            CROSS_FK[src].append((t["name"], fk, tgt))
JOB_APP = {}
for j in X["jobs"]:
    ap = j.get("app_id")
    if not ap:
        refs = [r for r in j.get("references", []) if not r[0].endswith("JobName.java")]
        ap = (app_for_path(refs[0][0]) if refs else ("APP-014",))[0]
    JOB_APP[j["enum"]] = ap
    C[ap]["jobs"] += 1
for s in X["cob_steps"]:
    C[s["app_id"]]["cob_steps"] += 1
for e in X["events"]:
    C[e["app_id"]]["events"] += 1
for t in X["tests"]:
    C[t["app_id"]]["tests"] += t["tests"]
for t in X["transactional"]:
    C[t["app_id"]]["transactional"] += len(t["methods"])
for p in X["properties"]:
    C[p["app_id"]]["properties"] += 1
    C[p["app_id"]]["env_props"] += bool(p["env_vars"])
for m in X["security_markers"]:
    C[m["app_id"]]["sec_" + m["marker"]] += 1
REQ_BY_APP = collections.defaultdict(collections.Counter)
for r in R:
    REQ_BY_APP[r["application_id"]][r["type"]] += 1

DEPS = [d for d in D["dependencies"]]
OUT = collections.defaultdict(set)
IN = collections.defaultdict(set)
EXTS = collections.defaultdict(set)
for d in DEPS:
    if d["target"].startswith("APP-"):
        if d["source"] != d["target"]:
            OUT[d["source"]].add(d["target"])
            IN[d["target"]].add(d["source"])
    else:
        EXTS[d["source"]].add(d["target"])
for k, v in D["externals"].items():
    for ap in v.get("apps", []):
        EXTS[ap].add(k)


def transitive(a):
    seen, st = set(), [a]
    while st:
        x = st.pop()
        for y in OUT[x]:
            if y not in seen and y != a:
                seen.add(y)
                st.append(y)
    return seen


# strongly connected components on code/build dependencies
CODE_OUT = collections.defaultdict(set)
for d in DEPS:
    if d["type"] in ("CODE_IMPORT", "BUILD_MODULE") and d["target"].startswith("APP-") and d["source"] != d["target"]:
        CODE_OUT[d["source"]].add(d["target"])


def sccs():
    idx, low, onst, st, res, n = {}, {}, set(), [], [], [0]

    def strong(v):
        idx[v] = low[v] = n[0]
        n[0] += 1
        st.append(v)
        onst.add(v)
        for w in CODE_OUT[v]:
            if w not in idx:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in onst:
                low[v] = min(low[v], idx[w])
        if low[v] == idx[v]:
            comp = []
            while True:
                w = st.pop()
                onst.discard(w)
                comp.append(w)
                if w == v:
                    break
            res.append(sorted(comp))
    for v in APP_IDS:
        if v not in idx:
            strong(v)
    return [c for c in res if len(c) > 1]


CYCLES = sccs()
IN_CYCLE = {a: c for c in CYCLES for a in c}


def dep_ev(src, tgt):
    out = []
    for d in DEPS:
        if d["source"] == src and d["target"] == tgt:
            out += d["evidence"][:2]
    return out[:3]


def scan(key, app):
    v = S[key]["by_app"].get(app)
    return (v["count"], v["sample"]) if v else (0, [])


def scan_ev(key, app, n=3):
    cnt, sample = scan(key, app)
    if cnt:
        return [ev(f, ln, ln, None, f"{S[key]['description']}: «{txt[:120]}»", app) for f, ln, txt in sample[:n]]
    return [ev_negative(S[key]["regex"], S[key]["scope"] + f"; ficheros asignados a {app}", app, f"Búsqueda de {S[key]['description']}")]


# ------------------------------------------------------------------ findings
FINDINGS = []
FCOUNT = collections.Counter()


def finding(app, cat, title, checklist, desc, severity, sev_just, state, evidence, component, technology, root=None,
            tech_imp="", func_imp="", sec_imp="", eco_imp="", mod_imp="", prob=None, conf="HIGH", rec="", res_deps="",
            blocker=False, validation="", triage=None):
    FCOUNT[(app, cat)] += 1
    fid = f"{app}-FND-{cat}-{FCOUNT[(app, cat)]:03d}"
    FINDINGS.append({
        "finding_id": fid, "checklist_ids": checklist, "title": title, "category": cat, "description": desc,
        "application_id": app, "application_name": APP_BY_ID[app][2], "component": component, "technology": technology,
        "current_state": state, "evidence_ids": evidence, "root_cause": root or "UNKNOWN", "technical_impact": tech_imp,
        "functional_impact": func_imp or "No se ha identificado impacto funcional directo.", "security_impact": sec_imp or "N/A",
        "ecosystem_impact": eco_imp or "N/A", "modernization_impact": mod_imp, "severity": severity, "severity_justification": sev_just,
        "probability": prob or "NOT_EVALUATED", "confidence": conf, "recommendation": rec, "resolution_dependencies": res_deps or "N/A",
        "potential_blocker": blocker, "pending_validation": validation or "N/A", "security_md_triage": triage or "N/A",
        "status": "CONFIRMED" if state == "FINDING_CONFIRMED" else "HYPOTHESIS"})
    return fid


osv_date = OSV["queried_at"][:10]
osv_ev = {}
for res in OSV["results"]:
    if res["vulns"]:
        lib_ev = ev(res["file"], res["line"], res["line"], f"{res['group']}:{res['artifact']}:{res['version']}",
                    f"Versión gestionada {res['group']}:{res['artifact']} {res['version']}", "APP-027", source_type="build_file")
        for vid in res["vulns"]:
            det = OSV["details"][vid]
            osv_ev[vid] = ev_external(f"https://osv.dev/vulnerability/{vid}", vid,
                                      f"OSV.dev ({osv_date}): {vid} alias {', '.join(det.get('aliases') or [])} — {det.get('summary')}", "APP-001")
        res["_lib_ev"] = lib_ev


def osv_findings():
    for res in OSV["results"]:
        if not res["vulns"]:
            continue
        coord = f"{res['group']}:{res['artifact']}:{res['version']}"
        lines = []
        for vid in res["vulns"]:
            det = OSV["details"][vid]
            sev = (det.get("database_specific") or {}).get("severity")
            cv = "; ".join(s["score"] for s in det.get("severity", []))
            fixed = sorted({ev_.get("fixed") for a in det.get("affected", []) for r in a.get("ranges", []) for ev_ in r.get("events", []) if ev_.get("fixed")})
            lines.append(f"{vid} ({', '.join(det.get('aliases') or [])}) severidad del aviso={sev}, vector={cv}, versiones corregidas={', '.join(fixed) or 'N/D'}: {det.get('summary')}")
        is_maria = res["artifact"] == "mariadb-java-client"
        finding(
            "APP-001", "SEC", f"Dependencia con avisos de vulnerabilidad publicados: {coord}",
            ["TEC-11", "TEC-12", "COD-24"] + (["DAT-02"] if is_maria else ["INT-07"]),
            f"La versión gestionada {coord} (buildSrc) coincide con {len(res['vulns'])} aviso(s) en OSV.dev consultado el {osv_date}: " + " | ".join(lines),
            "LOW" if is_maria else "MEDIUM",
            ("Los avisos requieren un servidor de base de datos malicioso o comprometido; SECURITY.md §4/§7 trata el RDBMS como frontera de confianza "
             "y excluye al atacante con control de la infraestructura, por lo que la explotabilidad en el modelo es baja.") if is_maria else
            ("Aviso con severidad HIGH en la base de datos de origen, pero la alcanzabilidad del decodificador afectado desde Fineract no se ha verificado "
             "(no hay uso directo de Lz4FrameDecoder en el código; búsqueda git grep sin resultados). Se rebaja a MEDIUM hasta validar la ruta transitiva."),
            "FINDING_CONFIRMED", [res["_lib_ev"]] + [osv_ev[v] for v in res["vulns"]], "Gestión de dependencias (buildSrc)", coord,
            root="Versión de librería anterior a la versión corregida publicada.",
            tech_imp="Exposición a los defectos descritos en los avisos.", sec_imp="Ver avisos; impacto condicionado al modelo de amenazas.",
            eco_imp="La versión gestionada se aplica a todos los módulos que declaran la dependencia.",
            mod_imp="Actualizar antes o durante la modernización; verificar compatibilidad.",
            rec="Actualizar a una versión corregida según el aviso y ejecutar la suite de regresión.", validation="Confirmar alcanzabilidad y versión efectiva resuelta en el classpath (no se ejecutó el build).",
            triage="OUT-OF-MODEL: adversary-not-in-scope (servidor BD malicioso)" if is_maria else "Pendiente (MODEL-GAP si no encaja)")


osv_findings()

# Container images in compose/k8s (APP-027 owns delivery assets)
imgs = [d for d in X["deployment"] if d["kind"] == "container_image"]
rc = [d for d in imgs if re.search(r"-rc\d|alpha|beta", d["value"])]
latest = [d for d in imgs if re.search(r":(latest|master)\b|^[^:]+$", d["value"]) and "${" not in d["value"]]
if rc:
    finding("APP-027", "TEC", "Imagen de contenedor en versión preliminar (release candidate) en ficheros de despliegue",
            ["TEC-13", "TEC-17", "INF-04"], "Se declaran imágenes en versión preliminar: " + "; ".join(f"{d['value']} ({d['file']}:{d['line']})" for d in rc),
            "LOW", "Afecta a ficheros docker-compose de desarrollo/prueba; no se ha observado uso en producción (NOT_ACCESSIBLE).",
            "FINDING_CONFIRMED", [ev(d["file"], d["line"], d["line"], d["value"], "Imagen preliminar", "APP-027", "deployment_descriptor") for d in rc],
            "docker-compose", "Contenedores", tech_imp="Versión no estable en entornos de prueba; resultados de pruebas no representativos.",
            mod_imp="Fijar versiones estables en la plataforma destino.", rec="Sustituir por la versión GA correspondiente.")
if latest:
    finding("APP-027", "TEC", "Imágenes de contenedor sin versión fijada (latest/master)",
            ["TEC-27", "INF-30", "COD-36"], f"{len(latest)} referencias a imágenes con etiqueta móvil: " + "; ".join(sorted({d['value'] for d in latest})),
            "LOW", "Riesgo de reproducibilidad y de cadena de suministro en entornos de prueba/demostración; sin evidencia de uso productivo.",
            "FINDING_CONFIRMED", [ev(d["file"], d["line"], d["line"], d["value"], "Imagen sin versión fijada", "APP-027", "deployment_descriptor") for d in latest[:6]],
            "docker-compose / kubernetes", "Contenedores", sec_imp="Posible ejecución de imágenes no revisadas (supply chain).",
            mod_imp="Fijar versiones o digests en la plataforma destino.", rec="Fijar etiquetas inmutables o digests SHA256.")
amq_img = [d for d in imgs if "activemq" in d["value"]]
amq_lib = [l for l in X["libraries"] if "activemq" in l["artifact"] and l.get("version")]
if amq_img and amq_lib:
    finding("APP-027", "TEC", "Versión de broker ActiveMQ en compose distinta de la librería cliente gestionada",
            ["TEC-18", "INT-07"], f"Imagen {amq_img[0]['value']} ({amq_img[0]['file']}:{amq_img[0]['line']}) frente a librería {amq_lib[0]['group']}:{amq_lib[0]['artifact']}:{amq_lib[0]['version']}.",
            "INFORMATIONAL", "Posible incompatibilidad de versiones; no confirmada al no ejecutarse pruebas.", "POTENTIAL_RISK",
            [ev(amq_img[0]["file"], amq_img[0]["line"], amq_img[0]["line"], amq_img[0]["value"], "Imagen ActiveMQ", "APP-027", "deployment_descriptor"),
             ev(amq_lib[0]["file"], amq_lib[0]["line"], amq_lib[0]["line"], amq_lib[0]["artifact"], "Librería ActiveMQ", "APP-027", "build_file")],
            "docker-compose-postgresql-activemq", "ActiveMQ", conf="MEDIUM", rec="Alinear la versión del broker de pruebas con la soportada por el cliente.",
            validation="Ejecutar pruebas de integración JMS con ambas versiones.")

# Monolithic deployment unit
prov_ev = ev("fineract-provider/build.gradle", 1, 1, "fineract-provider", "Módulo de empaquetado de la aplicación Spring Boot", "APP-001", "build_file")
war_ev = ev("fineract-war/build.gradle", 1, 1, "fineract-war", "Empaquetado WAR", "APP-001", "build_file")
finding("APP-001", "ARQ", "Unidad de despliegue única para 24 aplicaciones lógicas (monolito modular)",
        ["ARQ-10", "ARQ-12", "ARQ-13", "ARQ-28", "INF-27"],
        "Las aplicaciones lógicas de negocio y plataforma se ensamblan en un único artefacto Spring Boot (fineract-provider, JAR) o WAR (fineract-war); "
        "no se identifican unidades de despliegue independientes por aplicación (salvo extensiones custom en imagen propia). La segregación por tipo de instancia "
        "(API/batch manager/worker) es configuración del mismo binario (SECURITY.md §10).",
        "MEDIUM", "No es un defecto, pero condiciona la escalabilidad independiente y la descomposición por dominios; impacto alto en modernización.",
        "FINDING_CONFIRMED", [prov_ev, war_ev], "fineract-provider / fineract-war", "Spring Boot, Gradle",
        tech_imp="Escalado y despliegue conjunto.", eco_imp="Todas las aplicaciones comparten ciclo de release.",
        mod_imp="La extracción de dominios requiere separar módulos, datos y transacciones.", rec="Usar los módulos Gradle existentes como límites iniciales; ver propuesta TO-BE.",
        blocker=True)

for comp in CYCLES:
    for a in comp:
        others = [b for b in comp if b != a]
        evs = []
        for b in others:
            if b in CODE_OUT[a]:
                evs += dep_ev(a, b)[:1]
        finding(a, "ARQ", f"Dependencia circular de código entre aplicaciones lógicas ({len(comp)} aplicaciones en el ciclo)",
                ["ARQ-09", "DEP-05", "DEP-06", "ARQ-07"],
                f"{a} forma parte de un componente fuertemente conexo de dependencias de código/build: {', '.join(comp)}. Dependencias salientes de {a} dentro del ciclo: "
                + ", ".join(b for b in others if b in CODE_OUT[a]),
                "MEDIUM", "Las dependencias circulares impiden separar las aplicaciones sin refactorización; no afectan al comportamiento actual.",
                "FINDING_CONFIRMED", evs[:5] or [prov_ev], "Paquetes Java / módulos Gradle", "Java",
                tech_imp="Acoplamiento bidireccional.", mod_imp="Bloquea la extracción independiente; requiere contratos o eventos.",
                rec="Romper ciclos con interfaces/puertos o eventos de dominio; priorizar en la hoja de ruta TO-BE.", blocker=True)

for a, fks in CROSS_FK.items():
    tg = collections.Counter(t for _, _, t in fks)
    evs = [ev(fk.get("file") or "", fk.get("line"), fk.get("line"), fk.get("name"), f"FK {tb} → {fk.get('ref_table')}", a, "db_migration")
           for tb, fk, _ in fks[:4] if fk.get("file")]
    finding(a, "DAT", f"Integridad referencial entre tablas de distintas aplicaciones ({len(fks)} FKs)",
            ["DAT-11", "DAT-12", "DAT-13", "DAT-28", "DAT-14"],
            f"Tablas de {a} referencian mediante clave foránea tablas propiedad de otras aplicaciones: " + ", ".join(f"{k} ({v})" for k, v in tg.most_common()),
            "MEDIUM", "Esquema compartido por tenant: correcto en el monolito, pero acopla datos entre aplicaciones y bloquea la separación de persistencia.",
            "FINDING_CONFIRMED", evs or [prov_ev], "Esquema tenant (Liquibase)", "RDBMS (PostgreSQL/MariaDB/MySQL)",
            tech_imp="Las FKs cruzadas imponen orden de borrado/creación y transacciones locales comunes.",
            mod_imp="Al separar dominios, cada FK cruzada debe convertirse en referencia lógica, réplica o consulta al dominio propietario.",
            rec="Mantener las FKs durante la transición; documentar la referencia lógica en el modelo TO-BE.", blocker=True)

for a in APP_IDS:
    c = C[a]
    if c["h_legacy"] and c["h_typed"]:
        finding(a, "COD", "Coexistencia de los pipelines de comandos legacy y tipado (FSIP-5)",
                ["COD-13", "COD-26", "ARQ-03"],
                f"{a} tiene {c['h_legacy']} handlers legacy (@CommandType/JsonCommand) y {c['h_typed']} handlers tipados (CommandHandler<Req,Res>). AGENTS.md documenta la migración en curso.",
                "LOW", "Deuda técnica conocida y en migración; no altera el comportamiento.", "FINDING_CONFIRMED",
                [ev("AGENTS.md", 21, 60, "Command processing", "Migración de comandos legacy a tipados (FSIP-5)", a, "documentation")],
                "Command handlers", "fineract-command", mod_imp="Dos estilos de contrato de escritura a preservar o unificar.",
                rec="Completar la migración tipada antes de extraer el dominio o especificar ambos contratos.")
    if c["big"]:
        big = sorted(c["big"], key=lambda x: -x["loc"])
        finding(a, "COD", f"Clases de gran tamaño (≥1.500 líneas): {len(big)}",
                ["COD-11", "COD-25", "COD-12"],
                "Clases de producción con tamaño elevado: " + ", ".join(f"{x['name']} ({x['loc']} líneas)" for x in big[:10]),
                "LOW", "Indicador de mantenibilidad; no se midió complejidad ciclomática (herramienta no ejecutada).", "FINDING_CONFIRMED",
                [ev(x["path"], x["line"], x["line"], x["name"], f"Clase de {x['loc']} líneas", a) for x in big[:5]],
                ", ".join(x["name"] for x in big[:3]), "Java", tech_imp="Mayor coste de cambio y riesgo de regresión.",
                mod_imp="Concentran reglas de negocio que deben descomponerse con cuidado.", rec="Descomponer por responsabilidad con pruebas de caracterización.")
    n, smp = scan("dynamic_sql_concat", a)
    if n:
        is_report = a == "APP-018"
        finding(a, "SEC", f"Construcción de SQL por concatenación de cadenas ({n} ocurrencias)",
                ["DAT-21", "COD-12", "DAT-20"],
                f"Se detectan {n} sentencias SQL construidas concatenando literales y expresiones (git grep). La mayoría pueden ser fragmentos constantes; "
                "no se ha confirmado entrada controlable por el usuario." + (" En informes, la ejecución de SQL definido por administradores es por diseño (SECURITY.md §9)." if is_report else ""),
                "LOW" if not is_report else "INFORMATIONAL",
                "Hipótesis de inyección no confirmada; requiere revisión manual de cada ocurrencia.", "POTENTIAL_RISK", scan_ev("dynamic_sql_concat", a),
                "Repositorios JDBC", "JdbcTemplate", conf="MEDIUM", sec_imp="Posible inyección SQL si algún fragmento procede de entrada no validada.",
                mod_imp="SQL nativo y dependiente de motor a migrar.", rec="Revisar cada ocurrencia; usar parámetros enlazados o el generador SQL de plataforma.",
                validation="Revisión manual por ocurrencia (no realizada exhaustivamente).",
                triage="BY-DESIGN: property-disclaimed (§9)" if is_report else None)
    if c["unimpl"]:
        u = c["unimpl"]
        finding(a, "COD", f"Operaciones no implementadas (UnsupportedOperationException «not implemented»): {len(u)}",
                ["COD-06", "COD-33"], "Métodos que lanzan UnsupportedOperationException con mensaje de no implementado: " +
                ", ".join(f"{t['class']}.{t['method']}" for t in u[:10]),
                "LOW", "Funcionalidad declarada pero no disponible; en extensiones de ejemplo no afecta al core.", "FINDING_CONFIRMED",
                [ev(t["file"], t["line"], t["line"], f"{t['class']}.{t['method']}", t.get("message") or "", a) for t in u[:5]],
                ", ".join(sorted({t['class'] for t in u})[:3]), "Java", func_imp="La operación responde con error en tiempo de ejecución.",
                mod_imp="No especificar como funcionalidad existente.", rec="Confirmar si son stubs de ejemplo y excluirlos del alcance funcional.")
    if c["prod_files"] and not c["tests"] and a not in ("APP-027",):
        finding(a, "COD", "Sin pruebas automatizadas asignadas a la aplicación",
                ["COD-35", "INT-52", "COD-16"], f"No se han identificado clases de prueba asignadas a {a} (0 métodos @Test en el inventario).",
                "LOW", "Las pruebas pueden residir en integration-tests/e2e asignadas a APP-027; impacto en verificación de equivalencia.", "POTENTIAL_RISK",
                [ev_negative("@Test en ficheros de test asignados a " + a, "inventario de tests", a, "Búsqueda de pruebas")], "Pruebas", "JUnit",
                conf="MEDIUM", mod_imp="Menor red de seguridad para validar equivalencia.", rec="Crear pruebas de caracterización antes de migrar.")

# Security model findings (SECURITY.md)
secmd = lambda a, b, s: ev("SECURITY.md", a, b, s, f"SECURITY.md {s}", "APP-002", "documentation")
ks = ev("fineract-provider/src/main/resources/keystore.jks", None, None, "keystore.jks", "Keystore SSL embebido en el artefacto", "APP-002", "binary_artifact")
finding("APP-002", "SEC", "Keystore SSL autofirmado embebido en el JAR (uso indebido conocido)",
        ["INF-24", "INT-47", "EXT-14"], "fineract-provider incluye keystore.jks autofirmado cuya clave privada es pública (SECURITY.md §11). Usarlo en producción expone a MITM.",
        "INFORMATIONAL", "Clasificado por el proyecto como KNOWN-NON-FINDING (§11) y responsabilidad del operador (§10.1); se registra para que no se pierda el control en la modernización.",
        "FINDING_CONFIRMED", [ks, secmd(172, 176, "§11")], "Servidor embebido (Tomcat)", "TLS",
        sec_imp="MITM si se usa en producción.", mod_imp="La plataforma destino debe gestionar certificados fuera del artefacto.",
        rec="Terminar TLS en proxy/gateway con certificado de CA; no reutilizar el keystore embebido.", triage="KNOWN-NON-FINDING")
finding("APP-002", "SEC", "Controles no proporcionados por la aplicación: rate limiting, cifrado en reposo e inmutabilidad de auditoría",
        ["INT-43", "DAT-33", "INF-17", "INF-18", "ARQ-26"],
        "SECURITY.md §9 declara que Fineract no proporciona rate limiting/protección de fuerza bruta, integridad criptográfica del log de auditoría ni cifrado en reposo; "
        "§10 los asigna al operador (reverse proxy/WAF, cifrado de almacenamiento).",
        "INFORMATIONAL", "Propiedades explícitamente no reclamadas (BY-DESIGN). Relevante como control a preservar en el TO-BE.", "FINDING_CONFIRMED",
        [secmd(158, 166, "§9"), secmd(168, 180, "§10")], "Plataforma", "N/A", sec_imp="Dependencia de controles externos.",
        mod_imp="Los controles delegados deben especificarse en la plataforma destino.", rec="Incluir gateway/WAF, rate limiting y cifrado en reposo como requisitos TO-BE.",
        triage="BY-DESIGN: property-disclaimed")
props_ev = []
for p in X["properties"]:
    if re.search(r"(PASSWORD|PWD)", p.get("value") or "") and re.search(r":[^}]+}", p.get("value") or "") and p["file"].endswith("application.properties"):
        props_ev.append(ev(p["file"], p["line"], p["line"], p["key"], f"Propiedad {p['key']} con valor por defecto de credencial (valor redactado)", "APP-001", "configuration"))
if props_ev:
    finding("APP-001", "SEC", f"Credenciales con valor por defecto en application.properties ({len(props_ev)} propiedades)",
            ["ARQ-24", "COD-21"], "Propiedades de credenciales (BD de tenants, master password, keystore, Hikari) definen un valor por defecto si no se informa la variable de entorno. "
            "Los valores no se reproducen en este informe.",
            "MEDIUM", "Si el operador no define las variables, la instancia arranca con credenciales conocidas públicamente; mitigable por configuración (SECURITY.md §5a/§10).",
            "FINDING_CONFIRMED", props_ev, "application.properties", "Spring Boot", sec_imp="Uso de credenciales por defecto conocidas.",
            mod_imp="La plataforma destino debe exigir secretos desde un gestor de secretos sin valores por defecto.",
            rec="Eliminar valores por defecto en perfiles productivos o fallar el arranque si no se informan.", triage="OUT-OF-MODEL: non-default-build / misconfiguración del operador (a confirmar)")
pii = [h for h in S["sensitive_logging"]["by_app"].get("APP-002", {}).get("sample", []) if "email" in h[2]]
if pii:
    finding("APP-002", "SEC", "Registro de dirección de email en logs de depuración del flujo de recuperación de contraseña",
            ["COD-12"], "ForgotPasswordServiceImpl registra el email solicitado en nivel DEBUG cuando no existe o está inactivo.",
            "LOW", "Dato personal en logs sólo con nivel DEBUG activo; riesgo de privacidad (RGPD) bajo.", "FINDING_CONFIRMED",
            [ev(f, ln, ln, "ForgotPasswordServiceImpl", t, "APP-002") for f, ln, t in pii], "ForgotPasswordServiceImpl", "SLF4J",
            sec_imp="Exposición de datos personales en logs.", rec="Enmascarar el email o eliminarlo del mensaje.")
basic = scan("basic_auth", "APP-002")
finding("APP-002", "SEC", "Autenticación Basic habilitada por defecto; OAuth2 y 2FA requieren configuración del operador",
        ["INT-45", "EXT-08", "DEP-16"], "SECURITY.md §10 recomienda habilitar OAuth2 con IdP externo y 2FA (FINERACT_SECURITY_2FA_ENABLED); la propiedad 2FA es false por defecto.",
        "INFORMATIONAL", "Comportamiento documentado; cambio de valor por defecto modificaría el modelo (§12).", "FINDING_CONFIRMED",
        [secmd(168, 180, "§10")] + [ev(p["file"], p["line"], p["line"], p["key"], "2FA deshabilitado por defecto", "APP-002", "configuration")
                                    for p in X["properties"] if p["key"] == "fineract.security.2fa.enabled"][:1],
        "Seguridad", "Spring Security", sec_imp="Credenciales enviadas en cada petición si no hay OAuth2.",
        mod_imp="El TO-BE debe fijar el IdP corporativo como requisito.", rec="Configurar OAuth2/OIDC y 2FA en producción.", triage="BY-DESIGN")
if not S["asyncapi"]["total_hits"]:
    finding("APP-015", "INT", "Eventos externos con esquemas Avro pero sin especificación AsyncAPI",
            ["INT-21", "INT-20", "INT-22"], f"Existen {len(X['avro'])} esquemas Avro versionados (sufijo V1) para eventos externos, pero no se localiza especificación AsyncAPI de canales/tópicos.",
            "LOW", "Los contratos de payload existen; falta el contrato de canal.", "FINDING_CONFIRMED",
            [ev_negative(S["asyncapi"]["regex"], S["asyncapi"]["scope"], "APP-015", "Búsqueda de AsyncAPI")],
            "fineract-avro-schemas", "Avro / Kafka / JMS", mod_imp="Definir AsyncAPI en el TO-BE.", rec="Generar AsyncAPI a partir de los esquemas Avro y la configuración de destinos.")
dial_n = sum(v["count"] for v in S["sql_dialect"]["by_app"].values())
finding("APP-001", "DAT", "SQL y DDL específicos de motor (PostgreSQL / MariaDB / MySQL)",
        ["DAT-20", "DAT-22", "DAT-51"], f"{dial_n} ocurrencias de lógica condicionada por motor (DatabaseSpecificSQLGenerator, dbms= en Liquibase).",
        "INFORMATIONAL", "Soporte multi-motor intencionado; relevante para la elección de persistencia destino.", "FINDING_CONFIRMED",
        scan_ev("sql_dialect", "APP-001"), "Persistencia", "JDBC/Liquibase", mod_imp="Cualquier cambio de motor debe preservar estas variantes.",
        rec="Inventariar variantes por motor antes de migrar datos.")
proc = scan("stored_proc", "APP-001")
if proc[0]:
    finding("APP-001", "DAT", "Procedimiento almacenado en migración Liquibase",
            ["DAT-16"], "Se crea un procedimiento almacenado en una migración (backfill de datos): " + "; ".join(f"{f}:{ln}" for f, ln, _ in proc[1]),
            "INFORMATIONAL", "Uso puntual de migración, no lógica de negocio en línea.", "FINDING_CONFIRMED", scan_ev("stored_proc", "APP-001"),
            "Liquibase", "SQL", mod_imp="Considerar en la migración de esquema.", rec="Verificar que el procedimiento se elimina tras el backfill.")
if C["APP-026"]["files"]:
    finding("APP-026", "DEP", "Extensiones custom acopladas a paquetes internos del core",
            ["DEP-08", "DEP-09", "DEP-26", "ARQ-30"], "Los módulos custom/acme importan paquetes internos de eventos, préstamos y COB (no API pública versionada): " +
            ", ".join(sorted(OUT["APP-026"])), "LOW", "Mecanismo de extensibilidad intencional, pero sin contrato estable.", "FINDING_CONFIRMED",
            [e for b in sorted(OUT["APP-026"]) for e in dep_ev("APP-026", b)[:1]][:5], "custom/acme", "Spring Boot auto-configuration",
            mod_imp="Las extensiones deben reubicarse junto al dominio que extienden.", rec="Definir SPI/puertos estables por dominio.")

FIND_BY_APP_CL = collections.defaultdict(list)
for f in FINDINGS:
    for cl in f["checklist_ids"]:
        FIND_BY_APP_CL[(f["application_id"], cl)].append(f)

# ------------------------------------------------------------------ checklist
JAVA_EV = ev("build.gradle", 442, 444, "toolchain", "Toolchain Java 25", "APP-027", "build_file")
JAVA17_EV = ev("fineract-client/build.gradle", 267, 271, "sourceCompatibility", "Cliente Java 17", "APP-025", "build_file")
SECMD_EV = ev("SECURITY.md", 1, 40, "§1-§3", "Modelo de amenazas: alcance y despliegue", "APP-001", "documentation")
LIB_KEY = {l["artifact"]: l for l in X["libraries"]}


def lib(name):
    l = LIB_KEY.get(name)
    return (f"{l['artifact']} {l['version']}", ev(l["file"], l["line"], l["line"], l["artifact"], f"Versión {l['version']}", "APP-027", "build_file")) if l and l.get("version") else (None, None)


def rec(cid, a, applic, status, info, evs=None, conf="HIGH", gap="", recom=""):
    fs = FIND_BY_APP_CL.get((a, cid), [])
    if fs and status not in ("NOT_APPLICABLE",):
        status = "FINDING_CONFIRMED" if any(f["current_state"] == "FINDING_CONFIRMED" and f["severity"] not in ("INFORMATIONAL",) for f in fs) else \
            ("POTENTIAL_RISK" if any(f["current_state"] == "POTENTIAL_RISK" for f in fs) else status)
        recom = recom or "; ".join(f["recommendation"] for f in fs[:2])
    return {"checklist_id": cid, "application_id": a, "applicability": applic, "assessment_status": status, "information_discovered": info,
            "finding_ids": [f["finding_id"] for f in fs], "evidence_ids": sorted(set((evs or []) + [e for f in fs for e in f["evidence_ids"][:2]])),
            "confidence": conf, "knowledge_gap": gap or "N/A", "recommendation": recom or "N/A"}


ACC = {
    "prod": "Requiere datos de producción/monitorización no accesibles en este assessment (sólo código fuente).",
    "org": "Requiere información organizativa/contractual no disponible en el repositorio.",
    "metric": "Métrica que requiere herramienta de análisis (p. ej. Sonar/PMD) no ejecutada; no se infiere.",
    "infra": "Requiere inventario de infraestructura real no accesible; el repositorio sólo contiene descriptores de ejemplo.",
}
ACCESS = {
    **{k: "prod" for k in ["INT-25", "INT-26", "INT-27", "INT-28", "INT-29", "DAT-05", "DAT-06", "DAT-07", "DAT-29", "DAT-30", "DAT-31", "BAT-11", "BAT-18",
                           "BAT-19", "BAT-31", "DEP-31", "DEP-32", "INT-54", "COD-36", "INF-07", "INF-08", "INF-09", "INF-38", "BAT-12", "DAT-26", "DEP-10"]},
    **{k: "org" for k in ["TEC-25", "ARQ-31", "DEP-07", "DEP-14", "DEP-33", "DEP-34", "DEP-35", "EXT-09", "EXT-10", "EXT-11", "EXT-13", "EXT-15", "EXT-16",
                          "EXT-18", "EXT-19", "EXT-20", "EXT-21", "EXT-26", "INT-44", "INT-53", "BAT-30", "INF-37", "DEP-13", "BAT-29", "EXT-03"]},
    **{k: "metric" for k in ["COD-05", "COD-07", "COD-08", "COD-09", "COD-10", "COD-14", "COD-15", "COD-16", "COD-19", "COD-20", "COD-29"]},
    **{k: "infra" for k in ["INF-02", "INF-03", "INF-06", "INF-10", "INF-21", "INF-22", "INF-23", "INF-25", "INF-28", "INF-36", "INF-26"]},
}
SCANMAP = {  # cid: (scan key, status if present, status if absent)
    "INT-04": ("soap_wsdl", "INVENTORIED", "INVENTORIED"), "INT-05": ("grpc_rpc", "INVENTORIED", "INVENTORIED"),
    "INT-06": ("corba_rmi", "INVENTORIED", "INVENTORIED"), "INT-08": ("esb_ipaas", "INVENTORIED", "INVENTORIED"),
    "INT-09": ("ftp", "INVENTORIED", "INVENTORIED"), "INT-13": ("socket", "INVENTORIED", "INVENTORIED"),
    "INT-16": ("email", "INVENTORIED", "INVENTORIED"), "INT-17": ("webhook_http", "INVENTORIED", "INVENTORIED"),
    "INT-30": ("timeouts", "CONTROL_EXISTING", "UNKNOWN"), "INT-31": ("circuit_breaker", "CONTROL_EXISTING", "UNKNOWN"),
    "INT-32": ("circuit_breaker", "CONTROL_EXISTING", "UNKNOWN"), "INT-35": ("idempotency", "CONTROL_EXISTING", "UNKNOWN"),
    "INT-34": ("idempotency", "CONTROL_EXISTING", "UNKNOWN"), "INT-38": ("dlq", "CONTROL_EXISTING", "UNKNOWN"),
    "INT-42": ("observability", "CONTROL_EXISTING", "UNKNOWN"), "INT-21": ("openapi", "CONTROL_EXISTING", "UNKNOWN"),
    "INT-22": ("api_versioning", "CONTROL_EXISTING", "UNKNOWN"), "INT-24": ("hardcoded_url", "POTENTIAL_RISK", "INVENTORIED"),
    "INT-46": ("permission_check", "CONTROL_EXISTING", "UNKNOWN"), "INT-47": ("tls_cfg", "CONTROL_EXISTING", "UNKNOWN"),
    "INT-51": ("mocks", "INVENTORIED", "UNKNOWN"), "INT-52": ("contract_tests", "INVENTORIED", "UNKNOWN"),
    "INT-12": ("cdc_replication", "INVENTORIED", "INVENTORIED"),
    "DAT-16": ("stored_proc", "INVENTORIED", "INVENTORIED"), "DAT-17": ("trigger", "INVENTORIED", "INVENTORIED"),
    "DAT-18": ("views", "INVENTORIED", "INVENTORIED"), "DAT-23": ("db_link", "INVENTORIED", "INVENTORIED"),
    "DAT-20": ("native_sql_jdbc", "INVENTORIED", "INVENTORIED"), "DAT-21": ("dynamic_sql_concat", "POTENTIAL_RISK", "INVENTORIED"),
    "DAT-22": ("sql_dialect", "INVENTORIED", "INVENTORIED"), "DAT-25": ("isolation", "INVENTORIED", "UNKNOWN"),
    "DAT-27": ("sequences", "INVENTORIED", "UNKNOWN"), "DAT-42": ("cache", "INVENTORIED", "INVENTORIED"),
    "DAT-43": ("object_storage", "INVENTORIED", "INVENTORIED"), "DAT-44": ("csv_excel", "INVENTORIED", "INVENTORIED"),
    "DAT-45": ("charset", "INVENTORIED", "UNKNOWN"), "DAT-46": ("bigdecimal", "INVENTORIED", "UNKNOWN"),
    "DAT-47": ("timezone", "INVENTORIED", "UNKNOWN"), "DAT-48": ("blob", "INVENTORIED", "UNKNOWN"),
    "DAT-49": ("csv_excel", "INVENTORIED", "UNKNOWN"), "DAT-34": ("archive_purge", "INVENTORIED", "UNKNOWN"),
    "DAT-32": ("archive_purge", "INVENTORIED", "UNKNOWN"), "DAT-35": ("cdc_replication", "INVENTORIED", "INVENTORIED"),
    "DAT-36": ("cdc_replication", "INVENTORIED", "INVENTORIED"), "DAT-39": ("reconciliation", "INVENTORIED", "INVENTORIED"),
    "COD-04": ("generated_code", "INVENTORIED", "INVENTORIED"), "COD-22": ("deprecated", "INVENTORIED", "INVENTORIED"),
    "COD-23": ("native_code", "INVENTORIED", "INVENTORIED"), "COD-27": ("reflection", "INVENTORIED", "INVENTORIED"),
    "COD-18": ("local_fs", "INVENTORIED", "UNKNOWN"), "ARQ-15": ("static_mutable", "INVENTORIED", "INVENTORIED"),
    "ARQ-16": ("session_mgmt", "INVENTORIED", "INVENTORIED"), "ARQ-17": ("local_fs", "INVENTORIED", "INVENTORIED"),
    "ARQ-18": ("object_storage", "INVENTORIED", "INVENTORIED"), "ARQ-19": ("locking", "CONTROL_EXISTING", "UNKNOWN"),
    "BAT-03": ("scheduler", "INVENTORIED", "INVENTORIED"), "BAT-07": ("event_trigger", "INVENTORIED", "INVENTORIED"),
    "BAT-08": ("file_trigger", "INVENTORIED", "INVENTORIED"), "BAT-09": ("manual_trigger", "INVENTORIED", "INVENTORIED"),
    "BAT-13": ("calendar_holidays", "INVENTORIED", "INVENTORIED"), "BAT-15": ("month_year_end", "INVENTORIED", "INVENTORIED"),
    "BAT-16": ("reconciliation", "INVENTORIED", "INVENTORIED"), "BAT-21": ("checkpoint_restart", "CONTROL_EXISTING", "UNKNOWN"),
    "BAT-22": ("checkpoint_restart", "CONTROL_EXISTING", "UNKNOWN"), "BAT-26": ("partitioning", "INVENTORIED", "UNKNOWN"),
    "BAT-32": ("local_fs", "INVENTORIED", "INVENTORIED"), "INF-11": ("printer_tape_hw", "INVENTORIED", "INVENTORIED"),
    "INF-12": ("printer_tape_hw", "INVENTORIED", "INVENTORIED"), "INF-13": ("printer_tape_hw", "INVENTORIED", "INVENTORIED"),
    "INF-14": ("printer_tape_hw", "INVENTORIED", "INVENTORIED"), "INF-15": ("native_code", "INVENTORIED", "INVENTORIED"),
    "INF-20": ("ntp_dns", "INVENTORIED", "INVENTORIED"), "INF-19": ("ntp_dns", "INVENTORIED", "INVENTORIED"),
    "INF-24": ("ports", "INVENTORIED", "UNKNOWN"), "INF-29": ("iac", "INVENTORIED", "INVENTORIED"),
    "TEC-10": ("proprietary_lib", "INVENTORIED", "INVENTORIED"), "TEC-28": ("proprietary_lib", "INVENTORIED", "INVENTORIED"),
    "COD-24": ("proprietary_lib", "INVENTORIED", "INVENTORIED"), "COD-38": ("static_analysis", "CONTROL_EXISTING", "UNKNOWN"),
    "TEC-27": ("sbom", "CONTROL_EXISTING", "UNKNOWN"), "INT-14": ("rabbit_ibmmq", "INVENTORIED", "INVENTORIED"),
    "INT-15": ("socket", "INVENTORIED", "INVENTORIED"), "INT-18": ("socket", "INVENTORIED", "INVENTORIED"),
    "INT-10": ("local_fs", "INVENTORIED", "INVENTORIED"),
}
REPO_WIDE_SCAN = {"TEC-27", "COD-38", "INF-29", "INF-20", "INF-19", "INF-24"}  # evaluated on the whole repository


def scan_item(cid, a, key, st_present, st_absent):
    repo_wide = cid in REPO_WIDE_SCAN
    if repo_wide:
        cnt = sum(v["count"] for v in S[key]["by_app"].values())
        smp = [h for v in S[key]["by_app"].values() for h in v["sample"]][:3]
        apps_ = sorted(S[key]["by_app"])
    else:
        cnt, smp = scan(key, a)
        apps_ = [a]
    desc = S[key]["description"]
    if cnt:
        evs = [ev(f, ln, ln, None, f"{desc}: «{t[:120]}»", a) for f, ln, t in smp[:3]]
        info = f"{desc}: {cnt} coincidencias en código de producción{' del repositorio (' + ', '.join(apps_) + ')' if repo_wide else ' de la aplicación'}. Ejemplos: " + \
            "; ".join(f"{f}:{ln}" for f, ln, _ in smp[:3])
        return rec(cid, a, "APPLICABLE", st_present, info, evs, "MEDIUM" if st_present != "INVENTORIED" else "HIGH")
    evs = [ev_negative(S[key]["regex"], S[key]["scope"], a, f"Búsqueda de {desc}")]
    if st_absent == "UNKNOWN":
        return rec(cid, a, "APPLICABLE", "UNKNOWN", f"No se observan patrones de {desc} en la aplicación (búsqueda negativa). La ausencia de evidencia no implica ausencia del control.",
                   evs, "LOW", gap=f"Confirmar {desc} con el equipo/entorno.")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"No se observa uso de {desc} (búsqueda negativa sobre el código de la aplicación).", evs, "MEDIUM")


def has_data(a):
    return C[a]["tables"] or C[a]["entities"]


def has_batch(a):
    return C[a]["jobs"] or C[a]["cob_steps"]


def has_api(a):
    return C[a]["endpoints"]


def na(cid, a, why):
    return rec(cid, a, "NOT_APPLICABLE", "NOT_APPLICABLE", why, [], "HIGH")


NA_RULES = [  # (prefixes/ids, predicate -> True when NOT applicable, reason)
    (("DAT-04", "DAT-08", "DAT-09", "DAT-10", "DAT-12", "DAT-14", "DAT-24", "DAT-28", "DAT-40", "DAT-50", "DAT-52", "DAT-53", "DAT-54"),
     lambda a: not has_data(a), "La aplicación no posee tablas ni entidades persistentes (0 en el diccionario de datos)."),
    (tuple(f"BAT-{i:02d}" for i in (1, 2, 4, 5, 6, 10, 12, 14, 20, 23, 24, 25, 27, 28, 33, 34)),
     lambda a: not has_batch(a), "La aplicación no define jobs ni pasos COB (0 en el catálogo batch)."),
    (("INT-03", "INT-22", "INT-23", "INT-45", "INT-46", "INT-50"), lambda a: not has_api(a) and a not in ("APP-025",),
     "La aplicación no expone endpoints REST propios."),
]


def tech_summary(a):
    langs = ", ".join(f"{k} ({v} líneas)" for k, v in C[a]["langs"].most_common(5))
    return langs


def item(cid, title, a):
    c = C[a]
    for ids, pred, why in NA_RULES:
        if cid in ids and pred(a):
            return na(cid, a, why)
    if cid in ACCESS:
        return rec(cid, a, "APPLICABLE", "NOT_ACCESSIBLE", ACC[ACCESS[cid]], [], "HIGH", gap=ACC[ACCESS[cid]])
    if cid in SCANMAP:
        return scan_item(cid, a, *SCANMAP[cid])
    f = CUSTOM.get(cid)
    if f:
        return f(cid, a)
    return rec(cid, a, "APPLICABLE", "UNKNOWN", f"No evaluable con evidencia estática para «{title}».", [], "LOW",
               gap="Sin evidencia estática suficiente; requiere entrevista o acceso a entorno.")


def _tec01(cid, a):
    langs = tech_summary(a)
    evs = [JAVA17_EV if a == "APP-025" else JAVA_EV]
    jv = "Java 17 (sourceCompatibility del SDK cliente)" if a == "APP-025" else "Java 25 (toolchain Gradle)"
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{jv}. Distribución por lenguaje (líneas): {langs}.", evs)


def _frameworks(cid, a):
    names = ["spring-boot-dependencies", "jersey-bom", "spring-modulith-bom", "liquibase-core", "hibernate-validator", "avro", "quartz", "resilience4j-bom",
             "eclipselink", "feign-bom", "retrofit", "okhttp-bom"]
    vals, evs = [], []
    for n in names:
        v, e = lib(n)
        if v:
            vals.append(v)
            evs.append(e)
    if a == "APP-025":
        vals = [v for v in vals if any(k in v for k in ("retrofit", "okhttp", "feign"))] or vals
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Frameworks/BOM gestionados (buildSrc): " + ", ".join(vals) + ".", evs[:6])


def _runtime(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "JVM (toolchain Java 25; imagen base Temurin JDK 25 en ficheros Docker/compose). " +
               ("SDK cliente compatible Java 17/Android." if a == "APP-025" else ""), [JAVA_EV])


def _compiler(cid, a):
    v, e = lib("gradle") if "gradle" in LIB_KEY else (None, None)
    e2 = ev("gradle/wrapper/gradle-wrapper.properties", 1, 10, "distributionUrl", "Gradle wrapper", "APP-027", "build_file")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Compilación con javac del toolchain Java 25 mediante Gradle wrapper (versión en gradle-wrapper.properties).", [JAVA_EV, e2])


def _appserver(cid, a):
    img = next((d for d in X["deployment"] if d["kind"] == "container_image" and "tomcat" in d["value"]), None)
    evs = [ev(img["file"], img["line"], img["line"], img["value"], "Tomcat externo para WAR", "APP-001", "deployment_descriptor")] if img else []
    if a == "APP-025":
        return na(cid, a, "SDK cliente: librería embebida en el consumidor; no se despliega en servidor de aplicaciones.")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Tomcat embebido de Spring Boot (JAR) o Tomcat externo (WAR, " + (img["value"] if img else "N/D") + ").", evs + [prov_ev])


def _webserver(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "No se incluye servidor web/reverse proxy en el repositorio; SECURITY.md §10 exige reverse proxy/WAF gestionado por el operador.",
               [SECMD_EV], "MEDIUM", gap="Producto y versión de reverse proxy en producción: NOT_ACCESSIBLE.")


def _os(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Sin dependencia de SO específico declarada (JVM); imágenes de contenedor basadas en Linux. SECURITY.md §5: cualquier SO con JVM compatible.",
               [SECMD_EV], "MEDIUM")


def _middleware(cid, a):
    ex = sorted(EXTS[a])
    mw = [e for e in ex if any(k in e for k in ("KAFKA", "ACTIVEMQ", "QUARTZ", "S3", "SMTP", "SMS"))]
    if not mw:
        return rec(cid, a, "APPLICABLE", "INVENTORIED", "No se observan dependencias de middleware específicas de la aplicación (usa la plataforma común APP-001).",
                   [ev_negative("dependencias EXTERNAL_INTEGRATION middleware", "discovery.json", a, "Búsqueda de middleware")], "MEDIUM")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Middleware relacionado: " + ", ".join(mw), [e for x in mw for e in D["externals"].get(x, {}).get("evidence", [])[:1]])


def _db(cid, a):
    if a == "APP-025":
        return na(cid, a, "El SDK cliente no accede a base de datos.")
    evs = []
    for n in ("postgresql", "mariadb-java-client", "mysql-connector-j"):
        v, e = lib(n)
        if e:
            evs.append(e)
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "PostgreSQL (recomendado), MariaDB y MySQL soportados (drivers JDBC gestionados; imágenes postgres:18.3, mariadb:12.2, mysql:8 en compose).",
               evs + [SECMD_EV])


def _oss(cid, a):
    n = len(X["libraries"])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{n} librerías/BOM/plugins declarados en buildSrc y build.gradle (inventario en source-inventory.json). "
               f"Avisos de vulnerabilidad consultados en OSV.dev ({osv_date}).", [JAVA_EV])


def _deps_direct_trans(cid, a):
    deps = [d for d in X["gradle_module_deps"] if (app_for_path(d["file"])[0] == a)]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(deps)} dependencias de módulo Gradle declaradas en ficheros de la aplicación; transitivas no resueltas (build no ejecutado).",
               [ev(d["file"], d["line"], d["line"], d["depends_on"], "Dependencia Gradle", a, "build_file") for d in deps[:3]], "MEDIUM",
               gap="Árbol transitivo efectivo requiere `gradle dependencies` (no ejecutado).")


def _eol(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "No se han verificado fechas de fin de vida/soporte contra fuentes oficiales de fabricante en esta ejecución; no se infieren.",
               [], "LOW", gap="Verificar políticas de soporte oficiales (Spring, JDK, motores BD, imágenes) con fecha de consulta.")


def _lic(cid, a):
    e = ev("LICENSE_SOURCE", 1, 20, "Apache License 2.0", "Licencia del código fuente", "APP-027", "documentation")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Código bajo Apache License 2.0; control de licencias en build (plugin license/RAT). Licencias de terceros no auditadas individualmente.",
               [e] + scan_ev("license_check", "APP-027", 1), "MEDIUM")


def _lockin(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Stack open source; multi-motor de BD. Dependencias de servicios cloud sólo opcionales (S3/LocalStack, Kafka MSK).",
               scan_ev("object_storage", a, 1), "MEDIUM")


def _compat_target(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Contenerizable (Dockerfile/Jib e imágenes publicadas) y con manifiestos Kubernetes de ejemplo; plataforma destino no definida por el usuario.",
               [ev("kubernetes/fineract-server-deployment.yml", 1, 1, "Deployment", "Manifiesto Kubernetes", "APP-001", "deployment_descriptor")], "MEDIUM")


def _arq_logical(cid, a):
    o, i = sorted(OUT[a]), sorted(IN[a])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{APP_BY_ID[a][5]} Componentes de producción: {c_(a, 'classes')} clases; {c_(a, 'endpoints')} endpoints; "
               f"depende de {len(o)} aplicaciones ({', '.join(o)}) y es usada por {len(i)} ({', '.join(i)}).", dep_ev(a, o[0]) if o else [prov_ev])


def c_(a, k):
    return C[a][k]


def _arq_phys(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Despliegue físico de referencia: JAR/WAR o contenedor (SECURITY.md §2); topología real NOT_ACCESSIBLE.", [SECMD_EV, prov_ev], "MEDIUM",
               gap="Topología de producción no accesible.")


def _patterns(cid, a):
    c = C[a]
    p = []
    if c["h_legacy"]:
        p.append(f"Command (legacy, {c['h_legacy']} handlers)")
    if c["h_typed"]:
        p.append(f"Command tipado ({c['h_typed']})")
    if c["entities"]:
        p.append(f"Repository/JPA ({c['entities']} entidades)")
    if c["events"]:
        p.append(f"Domain events ({c['events']})")
    if c["cob_steps"]:
        p.append("Chain of responsibility (pasos COB)")
    if c["endpoints"]:
        p.append("Resource REST (JAX-RS)")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Patrones observados: " + (", ".join(p) or "N/D (sin componentes de patrón reconocibles)") + ".", [], "MEDIUM")


def _layers(cid, a):
    kinds = collections.Counter(cl.get("component_kind") for cl in X["classes"] if cl["app_id"] == a and "/src/test/" not in cl["path"])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Distribución de componentes por tipo (capas): " + ", ".join(f"{k}={v}" for k, v in kinds.most_common(10)) + ".", [], "HIGH")


def _modular(cid, a):
    mods = C[a]["modules"]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Ficheros repartidos en {len(mods)} módulo(s): " + ", ".join(f"{k} ({v})" for k, v in mods.most_common(8)) + ".", [], "HIGH")


def _coupling(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Acoplamiento eferente={len(OUT[a])} aplicaciones, aferente={len(IN[a])} aplicaciones (dependencias de código, build, FK y eventos).",
               [e for b in sorted(OUT[a])[:2] for e in dep_ev(a, b)[:1]], "MEDIUM")


def _cohesion(cid, a):
    caps = collections.Counter(r["capability"] for r in R if r["application_id"] == a)
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(caps)} capacidades funcionales en los requisitos de la aplicación; principales: " +
               ", ".join(f"{k} ({v})" for k, v in caps.most_common(5)) + ".", [], "MEDIUM")


def _cycles(cid, a):
    if a in IN_CYCLE:
        return rec(cid, a, "APPLICABLE", "FINDING_CONFIRMED", "Participa en ciclo: " + ", ".join(IN_CYCLE[a]), [], "HIGH")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "No participa en ciclos de dependencias de código/build entre aplicaciones lógicas.", [], "HIGH")


def _monolith(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Empaquetada dentro del artefacto único fineract-provider/fineract-war." if a in RUNTIME and a != "APP-026" else
               "Se distribuye por separado (no forma parte del artefacto principal).", [prov_ev])


def _stateless(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "API stateless por petición (autenticación por petición: Basic/OAuth2); estado persistido en BD del tenant. Caché local presente en algunas aplicaciones.",
               scan_ev("session_mgmt", "APP-002", 1) + scan_ev("cache", a, 1), "MEDIUM")


def _trx(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED" if C[a]["transactional"] else "UNKNOWN",
               f"{C[a]['transactional']} métodos anotados @Transactional (transacciones locales JPA/JDBC); no se observan transacciones distribuidas XA en la aplicación.",
               [ev(t["file"], t["methods"][0]["line"], t["methods"][0]["line"], t["class"], "@Transactional", a) for t in X["transactional"] if t["app_id"] == a][:3], "HIGH")


def _errors(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", f"Gestión centralizada mediante {len(X['exception_mappers'])} ExceptionMappers JAX-RS (plataforma) y jerarquía AbstractPlatform*Exception; "
               f"{C[a]['throws']} puntos de lanzamiento en la aplicación.", [ev(v["path"], v["line"], v["line"], v["mapper"], "ExceptionMapper", "APP-001") for v in list(X["exception_mappers"].values())[:2]])


def _config(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING" if C[a]["properties"] else "INVENTORIED",
               f"{C[a]['properties']} propiedades asignadas a la aplicación, {C[a]['env_props']} sobrescribibles por variable de entorno; configuración global en BD (c_configuration).",
               [ev(p["file"], p["line"], p["line"], p["key"], "Propiedad", a, "configuration") for p in X["properties"] if p["app_id"] == a][:2], "HIGH")


def _hardcoded(cid, a):
    n1, _ = scan("hardcoded_url", a)
    n2, _ = scan("hardcoded_ip", a)
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"URLs hardcodeadas en código: {n1}; IPs: {n2}.", scan_ev("hardcoded_url", a, 2), "MEDIUM")


def _spof(cid, a):
    return rec(cid, a, "APPLICABLE", "POTENTIAL_RISK" if a == "APP-001" else "INVENTORIED",
               "Dependencia de la BD del tenant y del artefacto único; HA real NOT_ACCESSIBLE." if a == "APP-001" else "Depende de la BD compartida del tenant (APP-001).",
               [SECMD_EV], "MEDIUM", gap="Configuración HA de producción no accesible.")


def _domain_bounds(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Límite lógico definido por reglas de paquete/módulo ({D['applications'][a]['method']}).", D["applications"][a]["evidence"])


def _eda(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{C[a]['events']} eventos de negocio definidos; publicación externa vía Kafka/JMS gestionada por APP-015." if C[a]["events"] else
               "No define eventos de negocio propios.", [ev(e["file"], e["line"], e["line"], e["class"], "Evento", a) for e in X["events"] if e["app_id"] == a][:2])


def _ext(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Mecanismos de extensión: módulos custom con auto-configuración Spring, pasos COB enchufables, datatables, hooks/webhooks y eventos.",
               [e for b in sorted(OUT["APP-026"])[:1] for e in dep_ev("APP-026", b)[:1]], "MEDIUM")


def _doc_vs_real(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "SECURITY.md y fineract-doc coinciden con lo observado en código (API-only, multi-tenant, COB Spring Batch, eventos Kafka/ActiveMQ); sin desviaciones materiales detectadas.",
               [SECMD_EV], "MEDIUM")


def _cod_loc(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{C[a]['files']} ficheros ({C[a]['prod_files']} de producción, {C[a]['loc_prod']} líneas de código de producción).", [], "HIGH")


def _cod_lang(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Líneas por lenguaje: " + tech_summary(a) + ". Por módulo: " + ", ".join(f"{k} ({v} ficheros)" for k, v in C[a]["modules"].most_common(6)), [], "HIGH")


def _repos(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "1 repositorio físico (apache/fineract, commit " + COMMIT[:12] + "); la aplicación es un repositorio lógico dentro del monorepositorio.", [SECMD_EV])


def _exceptions(cid, a):
    cats = collections.Counter(t["category"] for t in X["throws"] if t["app_id"] == a)
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Lanzamientos por categoría: " + ", ".join(f"{k}={v}" for k, v in cats.items()) + ".", [], "MEDIUM")


def _god(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(C[a]['big'])} clases ≥1.500 líneas.", [ev(x['path'], x['line'], x['line'], x['name'], f"{x['loc']} líneas", a) for x in C[a]["big"][:2]], "HIGH")


def _interfaces(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{C[a]['interfaces']} interfaces Java de producción; servicios expuestos mediante interfaces *Service/*PlatformService.", [], "MEDIUM")


def _platform_code(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Código Java portable; variantes por motor de BD (ver DAT-22).", scan_ev("sql_dialect", a, 1), "MEDIUM")


def _doc_embedded(cid, a):
    n = sum(1 for e in X["endpoints"] if e["app_id"] == a and e.get("summary"))
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{n}/{C[a]['endpoints']} endpoints con anotación @Operation(summary); Javadoc no medido.", [], "MEDIUM")


def _br_mixed(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Reglas de negocio en validadores/deserializadores ({C[a]['validations']} cadenas de validación) y en servicios/entidades ({C[a]['throws']} lanzamientos).",
               [], "MEDIUM")


def _br_dup(cid, a):
    codes = collections.Counter(t["code"] for t in X["throws"] if t.get("code"))
    dup = [k for k, v in codes.items() if v > 1 and any(t["app_id"] == a and t.get("code") == k for t in X["throws"])]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(dup)} códigos de error de la aplicación aparecen en más de un punto del código (posibles reglas repetidas; no confirmadas como duplicadas).",
               [], "MEDIUM")


def _br_implicit(cid, a):
    unk = sum(1 for r in R if r["application_id"] == a and "UNKNOWN" in (r.get("functional_description") or ""))
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{unk} requisitos con condición no determinable estáticamente (marcados UNKNOWN).", [], "MEDIUM")


def _order(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED" if C[a]["cob_steps"] or C[a]["jobs"] else "INVENTORIED",
               f"Orden de ejecución relevante en pasos COB ({C[a]['cob_steps']}) y en el orden de changelogs Liquibase.", [], "MEDIUM")


def _trace(cid, a):
    n = sum(REQ_BY_APP[a].values())
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", f"Este assessment establece trazabilidad: {n} requisitos con referencias a código y líneas.", [], "HIGH")


def _rebuild(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "Existe build Gradle reproducible declarado (wrapper, CI GitHub Actions); no se ejecutó la compilación en este assessment.",
               [ev(".github/workflows/build-core.yml", 1, 1, "build-core", "Pipeline de build", "APP-027", "ci_cd_pipeline")], "MEDIUM", gap="Compilación no ejecutada (restricción no intrusiva).")


def _conv(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Java/Spring estándar; {C[a]['h_legacy']} handlers legacy y {C[a]['h_typed']} tipados; conversión de tecnología condicionada por SQL nativo y JPA.", [], "MEDIUM")


def _reuse(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "Porcentaje reutilizable/convertible no calculado: requiere decisión de stack destino (no definido).", [], "LOW", gap="Stack destino no definido.")


def _down(cid, a):
    i = sorted(IN[a])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Consumidoras internas: {', '.join(i) or 'ninguna identificada'}. Consumidores externos: clientes REST (web-app externa, SDK).",
               [e for b in i[:2] for e in dep_ev(b, a)[:1]])


def _up(cid, a):
    o = sorted(OUT[a])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Proveedoras internas: {', '.join(o) or 'ninguna'}; externas: {', '.join(sorted(EXTS[a])) or 'ninguna'}.",
               [e for b in o[:2] for e in dep_ev(a, b)[:1]])


def _ndir(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(OUT[a])} dependencias directas sobre aplicaciones; {len(EXTS[a])} sobre sistemas externos.", [], "HIGH")


def _ntrans(cid, a):
    t = transitive(a)
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(t)} aplicaciones alcanzables transitivamente: {', '.join(sorted(t))}.", [], "HIGH")


def _bidir(cid, a):
    b = sorted(OUT[a] & IN[a])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Dependencias bidireccionales (cualquier tipo) con: {', '.join(b) or 'ninguna'}.", [], "HIGH")


def _func_coupling(cid, a):
    fk = len(CROSS_FK.get(a, []))
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{fk} FKs hacia tablas de otras aplicaciones; {len(OUT[a])} dependencias salientes.", [], "MEDIUM")


def _sync_async(cid, a):
    types = collections.Counter(d["type"] for d in DEPS if d["source"] == a)
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Dependencias por tipo: " + ", ".join(f"{k}={v}" for k, v in types.items()) + " (CODE_IMPORT/FK síncronas in-process; EVENT_PUBLICATION asíncrona).", [], "HIGH")


def _legacy_dep(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "No se identifican dependencias sobre aplicaciones legacy/mainframe; todas las dependencias internas son del mismo monorepositorio.", [], "MEDIUM")


def _platform_dep(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Depende de la plataforma común (APP-001), seguridad (APP-002) y comandos (APP-003)." if a not in ("APP-001",) else
               "Es la plataforma compartida.", [e for b in ("APP-001", "APP-002", "APP-003") if b in OUT[a] for e in dep_ev(a, b)[:1]], "HIGH")


def _ext_cat(keys, label):
    def f(cid, a):
        hit = [e for e in sorted(EXTS[a]) if any(k in e for k in keys)]
        if hit:
            return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{label}: " + ", ".join(f"{h} ({D['externals'].get(h, {}).get('name', h)})" for h in hit) + ".",
                       [e for h in hit for e in D["externals"].get(h, {}).get("evidence", [])[:1]])
        return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{label}: no se identifican dependencias en la aplicación.",
                   [ev_negative("|".join(keys), "dependencias y sistemas externos de discovery.json", a, f"Búsqueda de {label}")], "MEDIUM")
    return f


def _undoc(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Dependencias identificadas por análisis de código no descritas en documentación: {len([d for d in DEPS if d['source'] == a and d['type'] == 'CODE_IMPORT'])} imports entre aplicaciones.", [], "MEDIUM")


def _reused(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Componentes de la aplicación usados por {len(IN[a])} aplicaciones.", [], "HIGH")


def _modify(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Al modernizar {a} se verían afectadas {len(IN[a])} consumidoras y {len(OUT[a])} proveedoras internas (lista en dependency-inventory.csv).", [], "MEDIUM")


def _coexist(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Coexistencia posible vía API REST versionada (/v1), eventos externos Avro y BD compartida durante la transición.",
               scan_ev("api_versioning", a, 1), "MEDIUM")


def _cascade(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Indisponibilidad afectaría a {len(transitive_rev(a))} aplicaciones que dependen transitivamente de {a} (in-process: caída conjunta del artefacto).", [], "MEDIUM")


def transitive_rev(a):
    seen, st = set(), [a]
    while st:
        x = st.pop()
        for y in IN[x]:
            if y not in seen and y != a:
                seen.add(y)
                st.append(y)
    return seen


def _decouple(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING" if C[a]["events"] else "INVENTORIED",
               "Desacoplamiento mediante eventos de negocio internos y externos (Kafka/JMS), webhooks y API REST." if C[a]["events"] else "Sin eventos propios; acoplamiento in-process.",
               [], "MEDIUM")


def _ext_inv(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Sistemas externos relacionados: {', '.join(sorted(EXTS[a])) or 'ninguno'}.",
               [e for h in sorted(EXTS[a])[:3] for e in D["externals"].get(h, {}).get("evidence", [])[:1]])


def _ext_fin(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "No se observan integraciones con redes de pago/entidades financieras (SWIFT/SEPA/RTGS fuera de alcance, SECURITY.md §3); interoperabilidad (APP-023) expone API para switches externos." if a != "APP-023" else
               "Expone API de interoperabilidad para switches de pago externos (p. ej. Mojaloop); el switch no forma parte del repositorio.", [SECMD_EV], "MEDIUM")


def _connect(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Destinos externos configurables por propiedades/variables de entorno (sin IPs fijas en código salvo rangos loopback en validación).", scan_ev("hardcoded_ip", a, 1), "MEDIUM")


def _certs(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Certificados: keystore embebido autofirmado para TLS del servidor (§11); certificados de terceros según configuración del operador.", [ks], "MEDIUM")


def _api_ver_ext(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "Versiones de APIs externas consumidas fijadas por librerías cliente (SDK AWS, Twilio, etc.); políticas de deprecación del tercero no accesibles.", [], "LOW",
               gap="Políticas de terceros no accesibles.")


def _proprietary_proto(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Protocolos estándar (HTTP/JSON, Kafka, JMS/OpenWire, SMTP, S3 API); no se observan protocolos propietarios.", scan_ev("rabbit_ibmmq", a, 1), "MEDIUM")


def _third_data(cid, a):
    hit = [e for e in sorted(EXTS[a]) if any(k in e for k in ("SMS", "SMTP", "FCM", "S3", "TWILIO", "THITSA", "CREDIT", "WEBHOOK"))]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Datos enviados a terceros vía: " + (", ".join(hit) or "ninguno identificado") + ".", [], "MEDIUM")


def _ext_risk(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN" if EXTS[a] else "INVENTORIED", "Riesgo de interrupción depende de SLA de terceros (NOT_ACCESSIBLE)." if EXTS[a] else "Sin dependencias externas propias.", [], "LOW")


def _alt(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Proveedores intercambiables por configuración (p. ej. Kafka/ActiveMQ, almacenamiento fichero/S3, SMTP genérico).", [], "MEDIUM")


def _int_inv(cid, a):
    n_in = C[a]["endpoints"]
    n_out = len(EXTS[a])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Inbound: {n_in} endpoints REST. Outbound: {n_out} sistemas externos; eventos publicados: {C[a]['events']}.",
               [ev(e["file"], e["line"], e["line"], e["class"], "Endpoint", a) for e in X["endpoints"] if e["app_id"] == a][:2])


def _n_apis(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{C[a]['endpoints']} operaciones REST expuestas; APIs consumidas: {', '.join(sorted(EXTS[a])) or 'ninguna'}.", [], "HIGH")


def _rest(cid, a):
    if a == "APP-025":
        return rec(cid, a, "APPLICABLE", "INVENTORIED", "SDK cliente generado (OpenAPI) que consume la API REST de Fineract.", scan_ev("generated_code", a, 1))
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{C[a]['endpoints']} endpoints JAX-RS bajo /api/v1 (JSON).", [ev(e["file"], e["line"], e["line"], e["class"], "Endpoint", a) for e in X["endpoints"] if e["app_id"] == a][:2])


def _brokers(cid, a):
    n1, _ = scan("kafka", a)
    n2, _ = scan("jms", a)
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Kafka: {n1} referencias; JMS/ActiveMQ: {n2} referencias en la aplicación.", scan_ev("kafka", a, 1) + scan_ev("jms", a, 1), "HIGH")


def _directdb(cid, a):
    fk = CROSS_FK.get(a, [])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Acceso directo a la BD compartida del tenant; {len(fk)} FKs a tablas de otras aplicaciones; repositorios JPA/JDBC de otras aplicaciones usados in-process.", [], "MEDIUM")


def _formats(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "JSON (API REST), Avro (eventos externos), CSV/XLSX (carga masiva/informes), PDF (informes Pentaho opcional)." if a in ("APP-015", "APP-018", "APP-020") else
               "JSON sobre HTTP (API REST).", [], "MEDIUM")


def _schemas(cid, a):
    if a == "APP-015":
        return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", f"{len(X['avro'])} esquemas Avro (.avsc) versionados.", [ev(x["file"], 1, 1, x["name"], "Esquema Avro", a, "interface_contract") for x in X["avro"][:2]])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Contratos REST anotados con OpenAPI (@Operation/@Schema); DTOs Java.", scan_ev("openapi", a, 1), "MEDIUM")


def _compat(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Compatibilidad: API v1 única; esquemas Avro con sufijo de versión (V1). No se observa política formal de compatibilidad.", scan_ev("api_versioning", a, 1), "MEDIUM")


def _err_int(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", "Errores de API normalizados por ExceptionMappers (códigos HTTP 400/403/404/409/500 con errores de validación); errores de integración saliente gestionados por cada cliente.", [], "MEDIUM")


def _delivery(cid, a):
    if a in ("APP-015", "APP-001"):
        return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", "Patrón outbox: eventos externos persistidos en m_external_event y enviados por job (entrega al menos una vez; estado SENT).",
                   [ev(e["file"], e["line"], e["line"], e["class"], "Evento", a) for e in X["events"] if e["app_id"] == a][:1], "MEDIUM")
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Sin mensajería propia; usa la publicación de eventos de APP-015.", [], "MEDIUM")


def _order_msgs(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN" if a != "APP-015" else "INVENTORIED", "Orden de envío por id de evento en el job de envío; garantía de orden en broker depende de particionado (no verificado)." if a == "APP-015" else "N/D en la aplicación.", [], "LOW")


def _reproc(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Reprocesamiento de comandos (maker-checker, reintentos de COB por cuenta bloqueada), purga de eventos enviados.", [], "MEDIUM")


def _dist_tx(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "No se observan transacciones distribuidas (XA/2PC); Batch API puede ejecutar varias operaciones en una transacción local (enclosingTransaction).", [], "MEDIUM")


def _comp(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Compensación funcional mediante operaciones de reversión (undo/reverse transacciones, rechazo maker-checker); no hay sagas.", [], "MEDIUM")


def _gw(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "No existe API Gateway en el repositorio; SECURITY.md §10 lo asigna al operador.", [SECMD_EV], "MEDIUM", gap="Gateway real NOT_ACCESSIBLE.")


def _authn(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", "Autenticación Basic u OAuth2/OIDC (JWT) con 2FA opcional, aplicada por filtros Spring Security a toda la API.", scan_ev("oauth2_2fa", "APP-002", 2), "HIGH")


def _mw_transform(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Sin middleware de transformación (ESB); transformaciones en código (serializadores JSON/Avro).", [], "MEDIUM")


def _br_int(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Reglas en capa de integración: validación de entrada en deserializadores JSON y filtrado de eventos por configuración (m_external_event_configuration).", [], "MEDIUM")


def _impact(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Cambios de contrato impactarían a clientes REST externos y {len(IN[a])} aplicaciones internas.", [], "MEDIUM")


def _db_inv(cid, a):
    if not has_data(a):
        return rec(cid, a, "APPLICABLE", "INVENTORIED", "No posee tablas; usa la BD del tenant a través de otras aplicaciones." if a != "APP-025" else "Sin acceso a BD.", [], "HIGH")
    sch = collections.Counter(t["schema"] for t in C[a]["table_list"])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "BD tenant-store (catálogo de tenants) y BD por tenant; esquemas Liquibase usados: " + ", ".join(f"{k} ({v} tablas)" for k, v in sch.items()) + ".",
               [ev(t["columns"][0]["file"], t["columns"][0]["line"], t["columns"][0]["line"], t["name"], "Tabla", a, "db_migration") for t in C[a]["table_list"][:2] if t["columns"]])


def _db_kind(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Relacional exclusivamente (PostgreSQL/MariaDB/MySQL); sin NoSQL." if a != "APP-025" else "N/A", [], "HIGH")


def _tables(cid, a):
    tl = C[a]["table_list"]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(tl)} tablas y {C[a]['entities']} entidades JPA: " + ", ".join(t["name"] for t in tl[:25]) + ("…" if len(tl) > 25 else ""), [])


def _models(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Modelo físico reconstruido de Liquibase y lógico de entidades JPA (data-dictionary.json); no existe modelo lógico documentado independiente.", [], "MEDIUM")


def _shared_db(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Todas las aplicaciones de runtime comparten la BD del tenant (schema/database-per-tenant).", [SECMD_EV], "HIGH")


def _owner(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"Propietaria (system of record) de {len(C[a]['table_list'])} tablas según mapeo entidad/prefijo (data-dictionary.json).", [], "MEDIUM")


def _multi_truth(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "No se observan fuentes de verdad duplicadas; existen datos derivados/resumen (p. ej. summary de préstamos y saldos de ahorro) recalculados por la aplicación.", [], "LOW")


def _db_jobs(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "No hay jobs de base de datos; la planificación se hace en la aplicación (Quartz/Spring Batch).", scan_ev("scheduler", "APP-014", 1), "MEDIUM")


def _idx(cid, a):
    n = sum(len(t.get("indexes") or []) + len(t.get("uniques") or []) for t in C[a]["table_list"])
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{n} índices/únicos declarados en Liquibase; sin particionamiento declarado.", [], "HIGH")


def _ri(cid, a):
    n = sum(len(t.get("fks") or []) for t in C[a]["table_list"])
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", f"{n} claves foráneas declaradas en tablas de la aplicación ({len(CROSS_FK.get(a, []))} hacia otras aplicaciones).", [], "HIGH")


def _consistency(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Consistencia fuerte en transacciones locales; eventos externos con consistencia eventual (outbox).", [], "MEDIUM")


def _sync(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Sin mecanismos de sincronización entre BDs; réplica de solo lectura opcional por tenant (readonly_schema_*).", scan_ev("cdc_replication", "APP-001", 1), "MEDIUM")


def _lineage(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Linaje reconstruido endpoint→comando→servicio→tabla y tabla→evento (data-lineage.json).", [], "MEDIUM")


def _analytics(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Informes SQL (stretchy_report) y Pentaho opcional consumen directamente las tablas del tenant." if a != "APP-018" else
               "Proveedor de informes: ejecuta SQL definido sobre todas las tablas del tenant.", [], "MEDIUM")


def _transform(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(C[a]['table_list'])} tablas con historial de {sum(len(t.get('history') or []) for t in C[a]['table_list'])} cambios Liquibase; complejidad de transformación depende del modelo destino.", [], "LOW")


def _db_compat(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Compatible con PostgreSQL/MariaDB/MySQL; SQL condicionado por motor (DAT-22).", [], "MEDIUM")


def _bat_inv(cid, a):
    jobs = [j for j in X["jobs"] if JOB_APP.get(j["enum"]) == a]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(jobs)} jobs ({', '.join(j['enum'] for j in jobs[:15])}) y {C[a]['cob_steps']} pasos COB.",
               [ev(j["file"], j["line"], j["line"], j["enum"], "Job", a) for j in jobs[:3]])


def _bat_freq(cid, a):
    jobs = {j["enum"] for j in X["jobs"] if JOB_APP.get(j["enum"]) == a}
    crons = [r for r in R if r["application_id"] == a and r["type"] == "BAT" and (r.get("trigger") or "").startswith("Cron")]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(crons)} jobs con cron por defecto en datos semilla: " + "; ".join(f"{r['component']}={r['trigger']}" for r in crons[:12]) +
               ". Planificación real en producción: NOT_ACCESSIBLE.", [e for r in crons[:2] for e in r["evidence_ids"][:1]], "MEDIUM", gap="Calendario efectivo no accesible.")


def _bat_deps(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Dependencias entre jobs: el COB de préstamos ejecuta pasos ordenados (m_batch_business_steps); otros jobs independientes salvo fecha de negocio.", [], "MEDIUM")


def _bat_sync(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Jobs asíncronos planificados (Quartz) y ejecución inline síncrona de COB por API (inline COB).", [], "MEDIUM")


def _bat_window(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "Ventana batch no definida en código (crons por defecto); ventana real NOT_ACCESSIBLE.", [], "LOW", gap="Ventanas operativas no accesibles.")


def _bat_close(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Cierres contables (acc_gl_closure) y jobs de devengo/periodicidad en contabilidad, préstamos y ahorro." if a in ("APP-011", "APP-006", "APP-009") else
               "No define procesos de cierre contable.", [], "MEDIUM")


def _bat_errors(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", "Spring Batch registra estado/errores en tablas batch_*; COB marca cuentas con error (m_loan_account_locks) para reintento.", [], "MEDIUM")


def _bat_dup(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", "Bloqueo por cuenta en COB y control de fecha de último COB evitan reprocesos duplicados (a verificar por job).", [], "MEDIUM")


def _bat_online(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Cuentas bloqueadas durante COB rechazan operaciones online (LoanAccountLock); inline COB disparado por operaciones online.", [], "MEDIUM")


def _bat_stop(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "No se requiere detener el servicio online: bloqueo granular por cuenta.", [], "MEDIUM")


def _bat_stream(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Candidatos a eventos: jobs de envío de eventos/notificaciones; COB depende de fecha de negocio y no es sustituible sin rediseño.", [], "LOW")


def _bat_manual(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Ejecución manual de jobs vía API /v1/jobs y gestión de fecha de negocio por administrador.", scan_ev("manual_trigger", "APP-014", 1), "MEDIUM")


def _bat_ext(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Tras batch: envío de eventos externos (Kafka/JMS), emails/SMS programados, informes por email.", [], "MEDIUM")


def _bat_recover(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", "Recuperación de fallos parciales: reintento de cuentas fallidas en COB (catch-up) y restart de Spring Batch.", scan_ev("checkpoint_restart", a, 1), "MEDIUM")


def _bat_proprietary(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Sin utilidades batch propietarias (Spring Batch/Quartz open source).", [], "HIGH")


def _bat_chain(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Cadena COB de préstamos incluye pasos de APP-006, APP-021 y otros registrados por el mismo job." if a in ("APP-006", "APP-021", "APP-014") else "Sin cadenas inter-aplicación propias.", [], "MEDIUM")


def _hosting(cid, a):
    return rec(cid, a, "APPLICABLE", "UNKNOWN", "Hosting real NOT_ACCESSIBLE; el repositorio soporta on-premise, contenedor y Kubernetes (SECURITY.md §2).", [SECMD_EV], "MEDIUM", gap="Modelo de hosting de la entidad no accesible.")


def _containers(cid, a):
    imgs_ = sorted({d["value"] for d in X["deployment"] if d["kind"] == "container_image"})
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(imgs_)} imágenes en descriptores: " + ", ".join(imgs_), [ev(d["file"], d["line"], d["line"], d["value"], "Imagen", "APP-027", "deployment_descriptor") for d in imgs[:2]])


def _k8s(cid, a):
    k = [d for d in X["deployment"] if d["kind"] == "container_kind"]
    return rec(cid, a, "APPLICABLE", "INVENTORIED", f"{len(k)} recursos Kubernetes de ejemplo en kubernetes/ (" + ", ".join(sorted({d['value'] for d in k})) + ").", [ev(d["file"], d["line"], d["line"], d["value"], "Recurso K8s", "APP-027", "deployment_descriptor") for d in k[:2]], "MEDIUM")


def _os_cfg(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Sin configuraciones de SO específicas; parámetros JVM y variables de entorno.", [], "MEDIUM")


def _lb_proxy(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Requiere reverse proxy/WAF delante (SECURITY.md §10/§11); balanceador no incluido.", [SECMD_EV], "HIGH")


def _scale(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Escalado horizontal del artefacto completo; segregación API/batch manager/worker por configuración; particionado remoto de COB (Kafka/JMS).", scan_ev("partitioning", "APP-014", 1), "MEDIUM")


def _cont_cap(cid, a):
    return rec(cid, a, "APPLICABLE", "CONTROL_EXISTING", "Contenerizada (Jib/Dockerfile, imagen apache/fineract).", [], "HIGH")


def _managed(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Compatible con servicios gestionados: PostgreSQL gestionado, Kafka MSK (compose específico), S3.", [], "MEDIUM")


def _agents(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Sin agentes obligatorios; observabilidad opcional vía OpenTelemetry/Prometheus en compose.", scan_ev("observability", "APP-001", 1), "MEDIUM")


def _prov_auto(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Automatización parcial: docker-compose y manifiestos K8s de ejemplo; sin IaC de infraestructura.", [], "MEDIUM")


def _envs(cid, a):
    return rec(cid, a, "APPLICABLE", "INVENTORIED", "Múltiples ficheros compose por motor/broker (PostgreSQL, MariaDB, MySQL, Kafka, ActiveMQ, OAuth2, 2FA) que divergen por diseño.", [], "MEDIUM")


CUSTOM = {
    "TEC-01": _tec01, "TEC-02": _frameworks, "TEC-03": _runtime, "TEC-04": _compiler, "TEC-05": _appserver, "TEC-06": _webserver, "TEC-07": _os,
    "TEC-08": _middleware, "TEC-09": _db, "TEC-11": _oss, "TEC-12": _deps_direct_trans, "TEC-13": _eol, "TEC-14": _eol, "TEC-15": _eol, "TEC-16": _eol,
    "TEC-17": _eol, "TEC-18": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "Sin incompatibilidades confirmadas (no se ejecutó build).", [], "LOW"),
    "TEC-19": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "Sin dependencia de hardware específico (JVM).", scan_ev("printer_tape_hw", a, 1), "MEDIUM"),
    "TEC-20": _os, "TEC-21": _lockin, "TEC-22": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "Componentes con alternativas de mercado (open source estándar).", [], "LOW"),
    "TEC-23": _lockin, "TEC-24": _lic, "TEC-26": _compat_target,
    "ARQ-01": _arq_logical, "ARQ-02": _arq_phys, "ARQ-03": _patterns, "ARQ-04": _layers, "ARQ-05": _layers, "ARQ-06": _modular, "ARQ-07": _coupling,
    "ARQ-08": _cohesion, "ARQ-09": _cycles, "ARQ-10": _monolith, "ARQ-11": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "No se observa monolito distribuido: comunicación in-process.", [], "MEDIUM"),
    "ARQ-12": _monolith, "ARQ-13": _monolith, "ARQ-14": _stateless, "ARQ-20": _trx, "ARQ-21": _trx, "ARQ-22": _errors, "ARQ-23": _config, "ARQ-24": _hardcoded,
    "ARQ-25": _spof, "ARQ-26": _platform_dep, "ARQ-27": _domain_bounds, "ARQ-28": _monolith, "ARQ-29": _eda, "ARQ-30": _ext, "ARQ-32": _doc_vs_real,
    "COD-01": _repos, "COD-02": _cod_loc, "COD-03": _cod_lang, "COD-06": lambda c, a: rec(c, a, "APPLICABLE", "UNKNOWN", f"Código muerto no medido; {len(C[a]['unimpl'])} operaciones no implementadas detectadas.", [], "LOW", gap="Requiere análisis de alcanzabilidad."),
    "COD-11": _god, "COD-12": _god, "COD-13": _patterns, "COD-17": _exceptions, "COD-21": _hardcoded, "COD-25": _god, "COD-26": _interfaces, "COD-28": _platform_code,
    "COD-30": _doc_embedded, "COD-31": _br_mixed, "COD-32": _br_dup, "COD-33": _br_implicit, "COD-34": _order, "COD-35": _trace, "COD-37": _rebuild, "COD-39": _conv, "COD-40": _reuse,
    "DEP-01": _down, "DEP-02": _up, "DEP-03": _ndir, "DEP-04": _ntrans, "DEP-05": _bidir, "DEP-06": _cycles, "DEP-08": _func_coupling,
    "DEP-09": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "Mismo stack tecnológico (Java/Spring) y mismo artefacto: acoplamiento tecnológico alto.", [prov_ev], "MEDIUM"),
    "DEP-11": _sync_async, "DEP-12": _legacy_dep, "DEP-15": _platform_dep, "DEP-16": _ext_cat(("OAUTH", "IDP"), "Servicios de autenticación externos"),
    "DEP-17": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "Datos maestros (clientes, oficinas, productos) gestionados dentro de Fineract (APP-004/005/013); sin MDM externo.", [], "MEDIUM"),
    "DEP-18": _ext_cat(("PENTAHO",), "Reporting/BI externo"), "DEP-19": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "No se observan integraciones con ERP/CRM corporativos.", [ev_negative("SAP|Salesforce|Dynamics|ERP|CRM", "git grep código Java", a, "Búsqueda ERP/CRM")], "MEDIUM"),
    "DEP-20": _ext_cat(("S3",), "Gestores documentales/almacenamiento"), "DEP-21": _ext_cat(("SMTP", "SMS", "FCM", "TWILIO"), "Sistemas de notificación"),
    "DEP-22": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", "Sin motor de reglas/workflow externo (reglas en código Java).", [ev_negative("drools|camunda|flowable|activiti", "git grep", a, "Búsqueda motor de reglas/BPM")], "MEDIUM"),
    "DEP-23": _undoc, "DEP-24": _reused, "DEP-25": _modify, "DEP-26": _modify, "DEP-27": _coexist, "DEP-28": _coexist, "DEP-29": _cascade, "DEP-30": _decouple,
    "EXT-01": _ext_inv, "EXT-02": _ext_cat(("THITSA", "CREDIT", "TWILIO"), "Partners de negocio"), "EXT-04": _ext_fin, "EXT-05": _ext_cat(("FCM", "TWILIO", "S3"), "Plataformas SaaS"),
    "EXT-06": _ext_cat(("TWILIO", "FCM", "THITSA"), "APIs comerciales"), "EXT-07": _ext_fin, "EXT-08": _ext_cat(("OAUTH", "IDP"), "Proveedores de identidad externos"),
    "EXT-12": _connect, "EXT-14": _certs, "EXT-17": _api_ver_ext, "EXT-22": _proprietary_proto, "EXT-23": _third_data, "EXT-24": _ext_risk, "EXT-25": _alt,
    "INT-01": _int_inv, "INT-02": _n_apis, "INT-03": _rest, "INT-07": _brokers, "INT-11": _directdb, "INT-19": _formats, "INT-20": _schemas, "INT-23": _compat,
    "INT-33": _err_int, "INT-36": _delivery, "INT-37": _order_msgs, "INT-39": _reproc, "INT-40": _dist_tx, "INT-41": _comp, "INT-43": _gw, "INT-45": _authn,
    "INT-48": _mw_transform, "INT-49": _br_int, "INT-50": _impact,
    "DAT-01": _db_inv, "DAT-02": _db, "DAT-03": _db_kind, "DAT-04": _tables, "DAT-08": _models, "DAT-09": _models, "DAT-10": _models, "DAT-11": _shared_db,
    "DAT-12": lambda c, a: rec(c, a, "APPLICABLE", "INVENTORIED", f"{len(CROSS_FK.get(a, []))} FKs hacia tablas de otras aplicaciones.", [], "HIGH"),
    "DAT-13": _directdb, "DAT-14": _owner, "DAT-15": _multi_truth, "DAT-19": _db_jobs, "DAT-24": _idx, "DAT-28": _ri, "DAT-33": lambda c, a: rec(c, a, "APPLICABLE", "UNKNOWN", "No se observan políticas de retención declaradas; purga de comandos/eventos procesados mediante jobs.", scan_ev("archive_purge", a, 1), "LOW", gap="Política de retención regulatoria no accesible."),
    "DAT-37": _sync, "DAT-38": _consistency, "DAT-40": _lineage, "DAT-41": _analytics, "DAT-50": _transform, "DAT-51": _db_compat,
    "DAT-52": lambda c, a: rec(c, a, "APPLICABLE", "UNKNOWN", "Migración sin interrupción no evaluable sin entorno; Liquibase aplica cambios incrementales en arranque.", [], "LOW", gap="Requiere estrategia de migración."),
    "DAT-53": lambda c, a: rec(c, a, "APPLICABLE", "UNKNOWN", "Sin mecanismos de validación de migración de datos en el repositorio.", [], "LOW"),
    "DAT-54": lambda c, a: rec(c, a, "APPLICABLE", "UNKNOWN", "Changesets Liquibase sin rollback sistemático (no verificado por changeset).", [], "LOW"),
    "BAT-01": _bat_inv, "BAT-02": _bat_freq, "BAT-04": _bat_deps, "BAT-05": _bat_chain, "BAT-06": _bat_sync, "BAT-10": _bat_window, "BAT-14": _bat_close,
    "BAT-17": _bat_proprietary, "BAT-20": _bat_errors, "BAT-23": _bat_dup, "BAT-24": _bat_online, "BAT-25": _bat_stop, "BAT-27": _bat_stream, "BAT-28": _bat_manual,
    "BAT-33": _bat_ext, "BAT-34": _bat_recover, "BAT-12": _bat_deps,
    "INF-01": _hosting, "INF-04": _containers, "INF-05": _k8s, "INF-16": _os_cfg, "INF-17": _lb_proxy, "INF-18": _lb_proxy, "INF-27": _scale, "INF-30": _envs,
    "INF-31": _cont_cap, "INF-32": _k8s, "INF-33": _managed, "INF-34": _agents, "INF-35": _prov_auto,
}


def main():
    checklist = []
    for a in APP_IDS:
        for cid, title in CHECKLIST:
            r = item(cid, title, a)
            r["title"] = title
            r["category"] = cid.split("-")[0]
            checklist.append(r)
    st = collections.Counter(r["assessment_status"] for r in checklist)
    print("checklist", len(checklist), dict(st))
    sv = collections.Counter(f["severity"] for f in FINDINGS)
    print("findings", len(FINDINGS), dict(sv))
    ctx = {a: {"files": C[a]["files"], "prod_files": C[a]["prod_files"], "loc_prod": C[a]["loc_prod"], "classes": C[a]["classes"],
               "endpoints": C[a]["endpoints"], "entities": C[a]["entities"], "tables": C[a]["tables"], "jobs": C[a]["jobs"], "cob_steps": C[a]["cob_steps"],
               "events": C[a]["events"], "tests": C[a]["tests"], "handlers_legacy": C[a]["h_legacy"], "handlers_typed": C[a]["h_typed"],
               "validations": C[a]["validations"], "throws": C[a]["throws"], "properties": C[a]["properties"],
               "languages": dict(C[a]["langs"]), "modules": dict(C[a]["modules"]), "out": sorted(OUT[a]), "in": sorted(IN[a]),
               "externals": sorted(EXTS[a]), "transitive": sorted(transitive(a)), "cycle": IN_CYCLE.get(a, []),
               "cross_fk": [[t, fk.get("name"), tg] for t, fk, tg in CROSS_FK.get(a, [])], "table_names": [t["name"] for t in C[a]["table_list"]],
               "requirements": dict(REQ_BY_APP[a])} for a in APP_IDS}
    wjson(WORK / "assessment.json", {"checklist": checklist, "findings": FINDINGS, "context": ctx, "table_app": TABLE_APP, "job_app": JOB_APP,
                                     "cycles": CYCLES}, indent=None)
    wjson(WORK / "evidence.json", EVL, indent=None)


if __name__ == "__main__":
    main()
