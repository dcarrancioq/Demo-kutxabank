"""Materialise the AS-IS deliverables (root registries, per-application folders, DOCX SDDs, diagrams)."""
import collections
import json
import multiprocessing
import re
import sys

from common import (APPS, APP_BY_ID, ASIS, BRANCH, COMMIT, COMMIT_DATE, LOGICAL_REPO, MAIN_REPO_URL, RESULTS_REPO_URL, TODAY, WORK,
                    app_folder, rjson, wcsv, wjson, wjsonl)

X = rjson(WORK / "extract.json")
D = rjson(WORK / "discovery.json")
R = rjson(WORK / "requirements.json")
A = rjson(WORK / "assessment.json")
EV = rjson(WORK / "evidence.json")
EVI = {e["evidence_id"]: e for e in EV}
APP_IDS = [a[0] for a in APPS]
NONE_RE = re.compile(r"\bNone\b")


def scrub(o):
    if isinstance(o, str):
        return NONE_RE.sub("N/D", o.replace("operación None sobre None", "cualquier operación"))
    if isinstance(o, list):
        return [scrub(x) for x in o]
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items()}
    return o


R = [scrub(r) for r in R]
REQ = collections.defaultdict(list)
for r in R:
    REQ[r["application_id"]].append(r)
FND = collections.defaultdict(list)
for f in A["findings"]:
    FND[f["application_id"]].append(f)
CHK = collections.defaultdict(list)
for c in A["checklist"]:
    CHK[c["application_id"]].append(c)
CTX = A["context"]
TABLE_APP = A["table_app"]
JOB_APP = A["job_app"]
SEV_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"]
CAPS = D["capabilities"]
EXTS = D["externals"]


def by_app(items):
    out = collections.defaultdict(list)
    for x in items:
        out[x["app_id"]].append(x)
    return out


ENDP = by_app(X["endpoints"])
HAND = by_app(X["command_handlers"])
ENTS = by_app(X["entities"])
EVENTS = by_app(X["events"])
STEPS = by_app(X["cob_steps"])
ENUMS = by_app(X["enums"])
PROPS = by_app(X["properties"])
TESTS = by_app(X["tests"])
CLASSES = collections.defaultdict(list)
for c in X["classes"]:
    if "/src/test/" not in c["path"]:
        CLASSES[c["app_id"]].append(c)
TABLES = collections.defaultdict(list)
for t in X["tables"]:
    if not t.get("dropped"):
        TABLES[TABLE_APP.get(t["name"].lower(), "APP-001")].append(t)
JOBS = collections.defaultdict(list)
for j in X["jobs"]:
    JOBS[JOB_APP.get(j["enum"], "APP-014")].append(j)
INV = collections.defaultdict(list)
for f in X["inventory"]:
    INV[f["app_id"]].append(f)


def dep_rows():
    rows = []
    for i, d in enumerate(D["dependencies"], 1):
        tgt = d["target"]
        rows.append({"dependency_id": f"DEP-{i:04d}", "source": d["source"],
                     "source_name": APP_BY_ID[d["source"]][2] if d["source"] in APP_BY_ID else EXTS.get(d["source"], {}).get("name", d["source"]),
                     "target": tgt, "target_name": APP_BY_ID[tgt][2] if tgt in APP_BY_ID else EXTS.get(tgt, {}).get("name", tgt),
                     "type": d["type"], "direction": "OUTBOUND", "protocol": d.get("protocol") or ("in-process Java" if d["type"] == "CODE_IMPORT" else d["type"]),
                     "count": d.get("count"), "material": d.get("material"), "iteration": d["iteration"], "evidence_ids": d["evidence"],
                     "status": "CONFIRMED" if d["evidence"] else "HYPOTHESIS"})
    return rows


DEPS = dep_rows()


# ---------------------------------------------------------------- root files
def root_files():
    wjsonl(ASIS / "requirements-master.jsonl", R)
    wjson(ASIS / "evidence-registry.json", {"repository": MAIN_REPO_URL, "commit": COMMIT, "branch": BRANCH, "generated": TODAY,
                                            "count": len(EV), "evidence": EV}, indent=None)
    fcols = ["finding_id", "checklist_ids", "title", "category", "description", "application_id", "application_name", "component", "technology",
             "current_state", "status", "evidence_ids", "root_cause", "technical_impact", "functional_impact", "security_impact", "ecosystem_impact",
             "modernization_impact", "severity", "severity_justification", "probability", "confidence", "recommendation", "resolution_dependencies",
             "potential_blocker", "pending_validation", "security_md_triage"]
    wcsv(ASIS / "findings-master.csv", A["findings"], fcols)
    ccols = ["checklist_id", "application_id", "category", "title", "applicability", "assessment_status", "information_discovered", "finding_ids",
             "evidence_ids", "confidence", "knowledge_gap", "recommendation"]
    wcsv(ASIS / "technology-checklist-master.csv", A["checklist"], ccols)
    wcsv(ASIS / "dependency-inventory.csv", DEPS)
    rows = []
    for a in APPS:
        c = CTX[a[0]]
        fs = collections.Counter(f["severity"] for f in FND[a[0]])
        rows.append({"application_id": a[0], "name": a[2], "folder": app_folder(a[0]), "banking_layer": a[3], "application_type": a[4],
                     "description": a[5], "logical_repository": LOGICAL_REPO, "physical_repository": MAIN_REPO_URL, "commit": COMMIT,
                     "modules": "; ".join(sorted(c["modules"])), "main_technology": main_tech(a[0]), "files": c["files"], "production_files": c["prod_files"],
                     "production_loc": c["loc_prod"], "endpoints": c["endpoints"], "entities": c["entities"], "tables": c["tables"], "jobs": c["jobs"],
                     "cob_steps": c["cob_steps"], "events": c["events"], "requirements": len(REQ[a[0]]), "findings": len(FND[a[0]]),
                     "findings_by_severity": dict(fs), "discovery_iteration": D["applications"][a[0]]["iteration"],
                     "discovery_status": "ANALYZED", "boundary_method": D["applications"][a[0]]["method"],
                     "evidence_ids": D["applications"][a[0]]["evidence"]})
    wcsv(ASIS / "application-inventory.csv", rows)
    cap_rows = [{"capability_id": k, "name": v["name"], "banking_layer": v["layer"], "status": v["status"], "applications": v["apps"],
                 "source_kinds": v.get("source_kinds"), "search_pattern": v.get("pattern"), "iteration": v["iteration"],
                 "updated_iteration": v.get("updated_iteration"), "evidence_ids": v["evidence"]} for k, v in CAPS.items()]
    wcsv(ASIS / "banking-capability-coverage.csv", cap_rows)
    unres = [{"reference_id": k, **v} for k, v in D["unresolved"].items()] if isinstance(D["unresolved"], dict) else D["unresolved"]
    unres += [{"reference_id": k, "reference": v["name"], "type": v["kind"], "status": "NOT_ACCESSIBLE" if v["kind"] in ("EXTERNAL_APPLICATION",) else "EXTERNAL_REFERENCE_DOCUMENTED",
               "iteration": v["iteration"], "resolution": v["method"]} for k, v in EXTS.items()]
    wcsv(ASIS / "unresolved-references.csv", unres, ["reference_id", "reference", "type", "status", "iteration", "iteration_resolved", "resolution"])
    inv = {"repository": MAIN_REPO_URL, "logical_repository": LOGICAL_REPO, "commit": COMMIT, "branch": BRANCH, "commit_date": COMMIT_DATE,
           "generated": TODAY, "files": X["inventory"], "libraries": X["libraries"], "deployment": X["deployment"],
           "gradle_module_dependencies": X["gradle_module_deps"], "documentation": X["docs"],
           "external_repositories": [{"id": k, "name": v["name"], "kind": v["kind"], "status": "NOT_ACCESSIBLE" if v["kind"] == "EXTERNAL_APPLICATION" else "REFERENCED"}
                                     for k, v in EXTS.items()]}
    wjson(ASIS / "source-inventory.json", inv, indent=None)
    cat = collections.Counter(f["category"] for f in X["inventory"])
    referenced = {e["file_path"] for e in EV}
    cov = {"generated": TODAY, "commit": COMMIT, "sources_total": len(X["inventory"]), "sources_by_category": dict(cat),
           "sources_assigned_to_applications": sum(1 for f in X["inventory"] if f["app_id"]),
           "sources_with_evidence": sum(1 for f in X["inventory"] if f["path"] in referenced),
           "applications": len(APPS), "requirements": len(R), "requirements_by_type": dict(collections.Counter(r["type"] for r in R)),
           "requirements_with_evidence": sum(1 for r in R if r["evidence_ids"]), "evidence": len(EV),
           "findings": len(A["findings"]), "checklist_items": len(A["checklist"]),
           "checklist_by_status": dict(collections.Counter(c["assessment_status"] for c in A["checklist"])),
           "extraction": {k: len(v) if isinstance(v, (list, dict)) else v for k, v in X.items() if k not in ("constants_count",)},
           "capabilities": dict(collections.Counter(v["status"] for v in CAPS.values())), "external_systems": len(EXTS),
           "dependencies": len(DEPS), "iterations": len(D["iterations"]), "converged": D["converged"]}
    wjson(ASIS / "discovery-coverage.json", cov)
    state = {"phase": "AS-IS completado; TO-BE en curso", "repository": MAIN_REPO_URL, "commit": COMMIT, "branch": BRANCH, "updated": TODAY,
             "iterations": D["iterations"], "converged": D["converged"], "stable_consecutive": D["stable_consecutive"],
             "applications": D["applications"], "totals": D["iterations"][-1]["totals"], "pending_accessible_references": 0}
    wjson(ASIS / "discovery-state.json", state)
    log = ["# Registro de descubrimiento (discovery log)", "", f"Repositorio: {MAIN_REPO_URL} · commit `{COMMIT}` · rama `{BRANCH}` · fecha de extracción {TODAY}.", ""]
    for it in D["iterations"]:
        log += [f"## Iteración {it['iteration']}: {it['name']}", "", f"**Objetivo:** {it['objective']}", "", "**Acciones:**", ""]
        log += [f"- {x}" for x in it["actions"]]
        log += ["", f"- Nuevas aplicaciones: {', '.join(it['new_applications']) or 'ninguna'}",
                f"- Nuevas dependencias: {it['new_dependencies']}", f"- Nuevos sistemas externos: {', '.join(it['new_external_systems']) or 'ninguno'}",
                f"- Capacidades nuevas o cambiadas: {', '.join(it['new_or_changed_capabilities']) or 'ninguna'}",
                f"- Nuevas fuentes: {it['new_sources']}", f"- Estable: {'sí' if it['stable'] else 'no'}",
                f"- Totales: {json.dumps(it['totals'], ensure_ascii=False)}", ""]
        evts = [e for e in D["log"] if e[0] == it["iteration"]]
        if evts:
            log += ["| Evento | Detalle | Evidencias |", "|---|---|---|"]
            log += [f"| {e[1].replace('|', '/')} | {str(e[2]).replace('|', '/')} | {', '.join(e[3])} |" for e in evts]
            log.append("")
    log += ["## Criterio de convergencia", "", f"Convergencia: **{'alcanzada' if D['converged'] else 'no alcanzada'}** tras {len(D['iterations'])} iteraciones; "
            f"{D['stable_consecutive']} barridos consecutivos sin nuevas aplicaciones, dependencias materiales, sistemas externos, capacidades ni fuentes accesibles.", ""]
    (ASIS / "discovery-log.md").write_text("\n".join(log), encoding="utf-8")


def main_tech(a):
    langs = CTX[a]["languages"]
    top = sorted(langs.items(), key=lambda x: -x[1])[:2]
    base = "Java 17 (SDK)" if a == "APP-025" else ("Gradle/Groovy, GitHub Actions, Docker" if a == "APP-027" else "Java 25 / Spring Boot")
    return base + " · " + ", ".join(k for k, _ in top)


# ---------------------------------------------------------------- per app bundle
def lineage(a):
    out = []
    for e in ENDP[a]:
        for b in e["builders"]:
            out.append({"from": f"API {e['method']} {e['path']}", "to": f"COMMAND {b}", "type": "API_TO_COMMAND",
                        "evidence": f"{e['file']}:{e['line']}"})
        if e["typed_dispatch"]:
            out.append({"from": f"API {e['method']} {e['path']}", "to": "COMMAND typed (CommandDispatcher)", "type": "API_TO_COMMAND", "evidence": f"{e['file']}:{e['line']}"})
    for h in HAND[a]:
        out.append({"from": f"COMMAND {h.get('entity')}/{h.get('action')}", "to": f"HANDLER {h['class']} → {h.get('service_call') or 'servicio'}",
                    "type": "COMMAND_TO_SERVICE", "evidence": f"{h['path']}:{h['line']}"})
    for en in ENTS[a]:
        if en.get("table"):
            out.append({"from": f"ENTITY {en['class']}", "to": f"TABLE {en['table']}", "type": "ENTITY_TO_TABLE", "evidence": f"{en['path']}:{en['line']}"})
    for t in TABLES[a]:
        for fk in t.get("fks") or []:
            out.append({"from": f"TABLE {t['name']}.{fk['columns']}", "to": f"TABLE {fk['ref_table']}.{fk['ref_columns']} ({TABLE_APP.get(fk['ref_table'].lower(), '?')})",
                        "type": "FOREIGN_KEY", "evidence": f"{fk['file']}:{fk['line']}"})
    for e in EVENTS[a]:
        out.append({"from": f"BUSINESS_EVENT {e['class']}", "to": "APP-015 outbox m_external_event → Kafka/JMS (si está habilitado)", "type": "EVENT_PUBLICATION",
                    "evidence": f"{e['file']}:{e['line']}"})
    return out


def crud(a):
    res = []
    for en in ENTS[a]:
        stem = re.sub(r"(Entity|Data)$", "", en["class"])
        ops = collections.defaultdict(list)
        for e in X["endpoints"]:
            if e["class"].startswith(stem) or stem.lower() in e["path"].replace("/", "").lower():
                op = {"POST": "C", "GET": "R", "PUT": "U", "PATCH": "U", "DELETE": "D"}.get(e["method"])
                if op:
                    ops[op].append(f"{e['method']} {e['path']}")
        res.append({"entity": en["class"], "table": en.get("table"), "C": len(ops["C"]), "R": len(ops["R"]), "U": len(ops["U"]), "D": len(ops["D"]),
                    "endpoints": sorted({x for v in ops.values() for x in v})[:12], "confidence": "MEDIUM (inferido por nombre de recurso)"})
    return res


def evidence_subset(a):
    ids = set()
    for r in REQ[a]:
        ids.update(r["evidence_ids"])
    for f in FND[a]:
        ids.update(f["evidence_ids"])
    for c in CHK[a]:
        ids.update(c["evidence_ids"])
    ids.update(D["applications"][a]["evidence"])
    return [EVI[i] for i in sorted(ids) if i in EVI]


def gaps(a):
    g = collections.Counter()
    for r in REQ[a]:
        for k in r.get("knowledge_gaps") or []:
            g[k] += 1
    chk = [c for c in CHK[a] if c["assessment_status"] in ("UNKNOWN", "NOT_ACCESSIBLE")]
    caps = [(k, v) for k, v in CAPS.items() if a in v["apps"] and v["status"] != "COVERED"]
    return g, chk, caps


def req_csv_rows(rs):
    cols = ["requirement_id", "application_id", "type", "title", "functional_description", "module", "component", "capability", "actors", "trigger",
            "preconditions", "inputs", "constraints", "processing_logic", "decision_rules", "business_rules", "data_operations", "integrations", "outputs",
            "state_transitions", "postconditions", "side_effects", "alternative_flows", "exception_flows", "error_handling", "security_rules",
            "transaction_boundary", "dependencies", "acceptance_criteria", "test_scenarios", "existing_test_evidence", "evidence_ids", "code_references",
            "status", "confidence", "knowledge_gaps", "related_command", "permission", "extraction_date", "source_commit"]
    return cols


def app_files(a):
    from diagrams import context_png, mermaid_context, mermaid_er
    d = ASIS / app_folder(a)
    (d / "diagrams").mkdir(parents=True, exist_ok=True)
    rs = REQ[a]
    wjsonl(d / "requirements.jsonl", rs)
    wcsv(d / "requirements.csv", rs, req_csv_rows(rs))
    fcols = list(A["findings"][0].keys())
    wcsv(d / "findings.csv", FND[a], fcols)
    wcsv(d / "assessment-checklist.csv", CHK[a], ["checklist_id", "application_id", "category", "title", "applicability", "assessment_status",
                                                  "information_discovered", "finding_ids", "evidence_ids", "confidence", "knowledge_gap", "recommendation"])
    evs = evidence_subset(a)
    wjson(d / "evidence.json", {"application_id": a, "commit": COMMIT, "count": len(evs), "evidence": evs}, indent=None)
    files = INV[a]
    ref_files = {e["file_path"] for e in evs}
    wjson(d / "source-coverage.json", {
        "application_id": a, "commit": COMMIT, "files_total": len(files), "files_by_category": dict(collections.Counter(f["category"] for f in files)),
        "files_by_language": dict(collections.Counter(f["language"] for f in files)), "modules": CTX[a]["modules"],
        "files_with_evidence": sum(1 for f in files if f["path"] in ref_files), "files_analyzed": len(files),
        "files_without_requirement_evidence": [f["path"] for f in files if f["path"] not in ref_files and f["category"] == "production_code"][:2000],
        "analysis_method": "Extracción estática determinista (extract.py) sobre la totalidad de ficheros asignados; sin ejecución."})
    wjson(d / "component-inventory.json", {"application_id": a, "classes": CLASSES[a], "endpoints": ENDP[a], "command_handlers": HAND[a],
                                          "events": EVENTS[a], "cob_steps": STEPS[a], "enums": ENUMS[a]}, indent=None)
    wjson(d / "screen-catalogue.json", {"application_id": a, "status": "NOT_APPLICABLE", "screens": [],
                                       "justification": "Fineract es un backend sólo API: no contiene pantallas. La UI (openMF/web-app) y el self-service "
                                                        "(openMF/selfservice-plugin) son repositorios externos no incluidos (SECURITY.md §3) → NOT_ACCESSIBLE.",
                                       "external_ui_references": [k for k, v in EXTS.items() if v["kind"] == "EXTERNAL_APPLICATION"]})
    br = [{k: r.get(k) for k in ("requirement_id", "type", "title", "functional_description", "component", "decision_rules", "business_rules", "constraints",
                                 "error_handling", "evidence_ids", "code_references", "confidence", "status")} for r in rs if r["type"] in ("BR", "VAL", "FLD")]
    wjson(d / "business-rules.json", {"application_id": a, "count": len(br), "rules": br}, indent=None)
    wjson(d / "integration-catalogue.json", {
        "application_id": a, "inbound_rest": [{k: e[k] for k in ("method", "path", "operation_id", "summary", "permissions", "builders", "typed_dispatch", "file", "line")} for e in ENDP[a]],
        "outbound_external": [{"external_id": x, "name": EXTS[x]["name"], "kind": EXTS[x]["kind"], "evidence_ids": EXTS[x]["evidence"]} for x in CTX[a]["externals"] if x in EXTS],
        "internal_dependencies": [r for r in DEPS if r["source"] == a or r["target"] == a],
        "events_published": [{k: e[k] for k in ("class", "type", "file", "line")} for e in EVENTS[a]],
        "requirements": [r["requirement_id"] for r in rs if r["type"] == "INT"]}, indent=None)
    wjson(d / "data-dictionary.json", {"application_id": a, "ownership_rule": "Entidad JPA mapeada > prefijo de tabla (common.TABLE_RULES)",
                                      "tables": TABLES[a], "entities": ENTS[a], "crud": crud(a)}, indent=None)
    wjson(d / "data-lineage.json", {"application_id": a, "lineage": lineage(a)}, indent=None)
    wjson(d / "batch-catalogue.json", {"application_id": a, "jobs": JOBS[a], "cob_steps": STEPS[a],
                                      "requirements": [r["requirement_id"] for r in rs if r["type"] == "BAT"],
                                      "status": "NOT_APPLICABLE" if not JOBS[a] and not STEPS[a] else "INVENTORIED"}, indent=None)
    tr = [{"requirement_id": r["requirement_id"], "type": r["type"], "title": r["title"], "capability": r["capability"], "module": r["module"],
           "component": r["component"], "code_reference": "; ".join(f"{c['file']}:{c['lines']}" for c in (r.get("code_references") or [])[:3]),
           "evidence_ids": r["evidence_ids"], "status": r["status"], "confidence": r["confidence"],
           "acceptance_criteria": len(r.get("acceptance_criteria") or []), "test_scenarios": len(r.get("test_scenarios") or []),
           "existing_test_evidence": r.get("existing_test_evidence") or ""} for r in rs]
    wcsv(d / "traceability-matrix.csv", tr)
    g, chk, caps = gaps(a)
    kg = [f"# Knowledge gaps — {a} {APP_BY_ID[a][2]}", "", "Los desconocidos se mantienen como desconocidos; no se infieren valores.", "",
          "## Gaps declarados en requisitos", "", "| Gap | Nº de requisitos |", "|---|---|"]
    kg += [f"| {k.replace('|', '/')} | {v} |" for k, v in g.most_common()]
    kg += ["", "## Capacidades bancarias parciales o sin evidencia relacionadas", ""]
    kg += [f"- {k} {v['name']}: {v['status']}" for k, v in caps] or ["- Ninguna."]
    kg += ["", "## Puntos de la checklist no evaluables (UNKNOWN / NOT_ACCESSIBLE)", "", "| ID | Punto | Estado | Gap |", "|---|---|---|---|"]
    kg += [f"| {c['checklist_id']} | {c['title']} | {c['assessment_status']} | {c['knowledge_gap'].replace('|', '/')} |" for c in chk]
    kg += ["", "## Fuentes no accesibles", "", "- Interfaz de usuario y self-service (openMF/web-app, openMF/selfservice-plugin): NOT_ACCESSIBLE.",
           "- Entornos productivos, monitorización, volumetría, SLA, incidencias y contratos: NOT_ACCESSIBLE.", ""]
    (d / "knowledge-gaps.md").write_text("\n".join(kg), encoding="utf-8")
    inb = [(x, APP_BY_ID[x][2]) for x in CTX[a]["in"]]
    outb = [(x, APP_BY_ID[x][2]) for x in CTX[a]["out"]]
    ext = [(x, EXTS[x]["name"].split(" (")[0]) for x in CTX[a]["externals"] if x in EXTS]
    if a != "APP-025" and "EXT-RDBMS" not in CTX[a]["externals"]:
        ext = [("DB-TENANT", "BD del tenant (PostgreSQL/MariaDB/MySQL)")] + ext
    context_png(d / "diagrams" / "context.png", (a, APP_BY_ID[a][2]), inb, outb, ext, f"Diagrama de contexto AS-IS — {a}")
    (d / "diagrams" / "context.mmd").write_text(mermaid_context((a, APP_BY_ID[a][2]), inb, outb, ext), encoding="utf-8")
    if TABLES[a]:
        fks = [(t["name"], fk) for t in TABLES[a] for fk in (t.get("fks") or [])]
        (d / "diagrams" / "data-model.mmd").write_text(mermaid_er(TABLES[a], fks), encoding="utf-8")
    readme(a, d)


def readme(a, d):
    c = CTX[a]
    fs = collections.Counter(f["severity"] for f in FND[a])
    rq = collections.Counter(r["type"] for r in REQ[a])
    st = collections.Counter(x["assessment_status"] for x in CHK[a])
    L = [f"# {a} — {APP_BY_ID[a][2]}", "", APP_BY_ID[a][5], "",
         f"- Capa bancaria: {APP_BY_ID[a][3]} · Tipo: {APP_BY_ID[a][4]} · Tecnología principal: {main_tech(a)}",
         f"- Repositorio lógico: `{LOGICAL_REPO}` (commit `{COMMIT[:12]}`); módulos: {', '.join(sorted(c['modules']))}",
         f"- Límite de aplicación: {D['applications'][a]['method']}", "",
         "## Resumen", "", "| Métrica | Valor |", "|---|---|",
         f"| Ficheros (producción) | {c['files']} ({c['prod_files']}) |", f"| Líneas de producción | {c['loc_prod']} |",
         f"| Endpoints REST | {c['endpoints']} |", f"| Entidades / tablas | {c['entities']} / {c['tables']} |", f"| Jobs / pasos COB | {c['jobs']} / {c['cob_steps']} |",
         f"| Eventos de negocio | {c['events']} |", f"| Requisitos | {len(REQ[a])} ({', '.join(f'{k} {v}' for k, v in rq.most_common())}) |",
         f"| Findings | {len(FND[a])} ({', '.join(f'{k} {fs[k]}' for k in SEV_ORDER if fs[k]) or 'ninguno'}) |",
         f"| Checklist 341 puntos | {', '.join(f'{k} {v}' for k, v in st.most_common())} |", "",
         "## Artefactos", "",
         f"- [SDD AS-IS (DOCX)](SDD-AS-IS-{a}.docx)", f"- [Informe interactivo de findings (HTML)](findings-{a}.html)",
         "- [requirements.jsonl](requirements.jsonl) · [requirements.csv](requirements.csv)", "- [findings.csv](findings.csv) · [assessment-checklist.csv](assessment-checklist.csv)",
         "- [evidence.json](evidence.json) · [source-coverage.json](source-coverage.json) · [component-inventory.json](component-inventory.json)",
         "- [screen-catalogue.json](screen-catalogue.json) · [business-rules.json](business-rules.json) · [integration-catalogue.json](integration-catalogue.json)",
         "- [data-dictionary.json](data-dictionary.json) · [data-lineage.json](data-lineage.json) · [batch-catalogue.json](batch-catalogue.json)",
         "- [traceability-matrix.csv](traceability-matrix.csv) · [knowledge-gaps.md](knowledge-gaps.md) · [functional-requirements.json](functional-requirements.json)",
         "- Diagramas: [context.mmd](diagrams/context.mmd) · [context.png](diagrams/context.png)" + (" · [data-model.mmd](diagrams/data-model.mmd)" if TABLES[a] else ""), "",
         "## Findings", "", "| ID | Severidad | Título |", "|---|---|---|"]
    L += [f"| {f['finding_id']} | {f['severity']} | {f['title'].replace('|', '/')} |" for f in sorted(FND[a], key=lambda f: SEV_ORDER.index(f["severity"]))]
    if not FND[a]:
        L.append("| — | — | Sin findings para esta aplicación |")
    L += ["", "[Volver al índice AS-IS](../README.md)", ""]
    (d / "README.md").write_text("\n".join(L), encoding="utf-8")


def main(stage="all"):
    if stage in ("all", "root"):
        root_files()
        print("root files ok")
    if stage in ("all", "apps"):
        for a in APP_IDS:
            app_files(a)
        print("app files ok")
    if stage in ("all", "docx"):
        import sdd_asis
        with multiprocessing.Pool(4) as pool:
            for r in pool.imap_unordered(sdd_asis.build, APP_IDS):
                print("docx", r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
