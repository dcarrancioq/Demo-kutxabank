"""Escribe los registros AS-IS estructurados, checklist Anexo A y artefactos por aplicación (md/csv/json/mmd)."""
import re, collections
from common import *

REFCAPS = [  # capacidades de la arquitectura bancaria de referencia (Fase 2.3) y términos de búsqueda
 ("Banca online / móvil", r"banca online|móvil|mobile"), ("Red de oficinas", r"oficina"), ("Contact center / IVR", r"ivr|contact center"),
 ("Cajeros / TPV", r"atm|cajero|tpv"), ("Open Banking PSD2", r"psd2|aisp|pisp"), ("Onboarding / KYC", r"onboarding|kyc"),
 ("CRM / gestión comercial", r"crm"), ("Originación de crédito", r"originaci"), ("Motor de reglas / BPM", r"drools|bpmn|regla"),
 ("Gestión documental", r"ecm|documental"), ("API management", r"kong|gateway"), ("Integración ESB / SOA", r"esb|soap|wsdl"),
 ("Mensajería de eventos / CDC", r"kafka|debezium|cdc"), ("Transferencia de ficheros", r"mft|sftp"), ("Cuentas y depósitos", r"cuenta|deposit"),
 ("Préstamos hipotecarios", r"hipotec"), ("Financiación al consumo", r"consumo|pos-financing"), ("Banca empresas / factoring / confirming", r"confirming|factoring"),
 ("Banca privada / asesoramiento MiFID", r"mifid|banca privada"), ("Seguros", r"seguro|póliza|poliza"), ("Fondos / gestión de activos", r"fondos|nav"),
 ("Pensiones", r"pensiones|previsi"), ("Tarjetas", r"tarjeta|iso ?8583|card"), ("Pagos SEPA / ISO 20022", r"sepa|pacs\.008|iso20022"),
 ("Tesorería y mercados", r"fix|tesorer"), ("Custodia de valores", r"custodia|isin"), ("Comercio exterior / avales", r"mt700|carta de crédito|letter ?of ?credit|aval"),
 ("Antifraude / AML / sanciones", r"fraude|aml|sanction"), ("Riesgo de crédito / scoring", r"scoring|score"), ("Recobro / morosidad", r"recobro|morosidad|delinquency"),
 ("Contabilidad general", r"contab|gl_|libro mayor"), ("Reporting regulatorio", r"regulator|supervisor|corep|finrep"), ("Lakehouse / ingesta", r"lakehouse|bronze"),
 ("Data warehouse", r"dwh|warehouse"), ("MDM cliente", r"mdm|golden"), ("BI", r"dashboard|kpi"), ("ML / GenAI", r"rag|genai|ml "),
 ("IAM / SCA", r"oidc|sca|saml"), ("HSM / criptografía", r"hsm|pin"), ("SIEM / SOC", r"siem|soc-"), ("Gobierno DORA / PCI", r"dora|pci"),
 ("Infraestructura / IaC", r"terraform|vpc"), ("CI/CD / DevSecOps", r"pipeline|sast"), ("RRHH / compras / legal", r"rrhh|proveedores|legal"),
 ("Notificaciones a cliente", r"push-alerts|notificaci"), ("Gestión de consentimientos", r"consentimiento|consent"),
 ("Gestión de garantías / colaterales", r"garant[ií]a|colateral|collateral"), ("Fiscalidad / retenciones", r"fiscal|irpf|retenci"),
 ("Gestión de comisiones y tarifas", r"comisi[oó]n|tarifa|fee"), ("Cheques / efectos", r"cheque|efecto"),
]

def checklist_eval(item_id, text, a, ctx):
    t = text.lower(); st, ev, note = "UNKNOWN", [], "Sin evidencia en el código propio ni en la configuración analizada; requiere análisis de entorno o del componente upstream."
    def has(lst, msg):
        nonlocal st, ev, note
        if lst:
            st = "CONFIRMED"; ev = lst[:5]; note = msg
            return True
        return False
    lang = ctx["langs"]; fnd = ctx["fnd"]; ints = ctx["ints"]; reqs = ctx["reqs"]
    if re.search(r"lenguaje", t): has(lang, "Lenguajes del código propio: " + ", ".join(lang))
    elif re.search(r"framework|librer|biblioteca", t): has(ctx["manifests"], "Manifiestos: " + "; ".join(ctx["manifests"]))
    elif re.search(r"versi[oó]n|obsolesc|soporte|eol|end of life", t):
        if ctx["manifests"]: st, ev, note = "INFERRED", ctx["manifests"], "Versiones declaradas en manifiestos; la vigencia de soporte (EOL) no se verifica sin fuente oficial."
    elif re.search(r"secret|credencial|contraseñ|clave", t): has([f["id"] for f in fnd if re.search(r"secreto|clave|md5|contraseñ", f["title"], re.I)], "Hallazgos de secretos/claves en código.") or None
    elif re.search(r"test|prueba|cobertura", t): has([f["id"] for f in fnd if "tests" in f["title"]], "No se han localizado tests en el código propio (INFERRED: ausencia de evidencia).") and None
    elif re.search(r"batch|job|planific|scheduler|cron|ventana", t): has(ctx["jobs"], "Jobs/transferencias planificadas observadas.")
    elif re.search(r"cola|mq|mensajer", t): has([i["id"] for i in ints if "MQ" in (i["protocol"] or "")], "Integraciones MQ observadas.")
    elif re.search(r"evento|kafka|t[oó]pico|streaming|cdc", t): has([i["id"] for i in ints if re.search(r"Kafka|CDC", i["protocol"] or "")], "Integraciones de eventos observadas.")
    elif re.search(r"fichero|sftp|mft|transferencia de archivos", t): has([i["id"] for i in ints if re.search(r"MFT|SFTP|fichero", i["protocol"] or "")], "Transferencias de ficheros observadas.")
    elif re.search(r"base de datos|tabla|esquema|persistencia|sql|modelo de datos|entidad", t): has(ctx["ents"], "Entidades/estructuras de datos observadas.")
    elif re.search(r"api|endpoint|rest|soap|interfaz|contrato|openapi|wsdl", t): has([r["id"] for r in reqs if r["type"] == "INT"], "Interfaces/endpoints observados.")
    elif re.search(r"cifrado|tls|https|certificad", t): has([f["id"] for f in fnd if re.search(r"tls|http://|pinning|cifrado|eidas|host key", f["title"], re.I)], "Hallazgos de cifrado/TLS.")
    elif re.search(r"log|traza|auditor", t): has([f["id"] for f in fnd if re.search(r"log|pii|pan|registro", f["title"], re.I)], "Hallazgos de logging/auditoría.")
    elif re.search(r"dependencia.*intern|aplicaciones internas|acoplamiento", t): has([i["id"] for i in ints if i["target_id"].startswith("APP") and i["source_id"].startswith("APP")], "Dependencias internas observadas.")
    elif re.search(r"extern|tercero|proveedor", t): has(ctx["unres"], "Referencias externas/no accesibles observadas.")
    elif re.search(r"c[oó]digo muerto|obsoleto|deuda", t): has([f["id"] for f in fnd if f["category"] == "COD" and "muerto" in f["title"].lower()], "Código muerto/obsoleto observado.")
    elif re.search(r"autentic|autoriz|acceso|sca|oidc", t): has([f["id"] for f in fnd if f["category"] == "SEC"], "Hallazgos de seguridad relacionados.")
    elif re.search(r"infraestructura|runtime|contenedor|kubernetes|openshift|mainframe|cloud|despliegue", t):
        if a["runtime"] != "UNKNOWN": st, ev, note = "CONFIRMED", [f"infra-observabilidad-iac/cmdb/service-catalog.yaml#L{a['cmdb_line']}"], f"Runtime declarado en CMDB: {a['runtime']} ({a['tier']})."
    elif re.search(r"configuraci[oó]n|parametr|hardcode|codificad", t): has([f["id"] for f in fnd if "codificados" in f["title"]], "Configuración codificada en fuente.")
    if st == "UNKNOWN" and a["upstream_components"]:
        note += " Componente(s) upstream pendiente(s): " + ", ".join(a["upstream_components"]) + "."
    return st, ev, note

def main():
    apps = rjson(GEN / "_work/apps.json"); evid = rjson(GEN / "_work/evidence.json"); ints = rjson(GEN / "_work/integrations.json")
    deps = rjson(GEN / "_work/dependencies.json"); reqs = rjsonl(GEN / "_work/requirements.jsonl"); fnd = rjson(GEN / "_work/findings.json")
    ents = rjson(GEN / "_work/entities.json"); jobs = rjson(GEN / "_work/jobs.json"); scr = rjson(GEN / "_work/screens.json")
    files = rjson(GEN / "_work/files.json"); ups = rjson(GEN / "_work/upstream.json"); its = rjson(GEN / "_work/iterations.json"); unres = rjson(GEN / "_work/unresolved.json")
    checklist = [l.strip().split(": ", 1) for l in (GEN / "checklist-anexo-a.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    # ---- registros globales
    by_top = collections.defaultdict(lambda: collections.Counter())
    for f in files: by_top[f["top"]][f["kind"]] += 1
    custom = [{k: f[k] for k in ("path", "top", "language", "lines", "bytes")} for f in files if f["kind"] == "custom"]
    docs = [{k: f[k] for k in ("path", "language", "lines", "bytes")} for f in files if f["kind"] == "documentation"]
    wjson(ASIS / "source-inventory.json", {"repository": REPO_URL, "branch": BRANCH, "commit": COMMIT, "generated": TODAY,
        "totals": {"files": len(files), "custom_files": len(custom), "custom_lines": sum(f["lines"] or 0 for f in custom),
                   "upstream_files": sum(u["files"] for u in ups), "upstream_lines": sum(u["lines"] for u in ups), "documentation_files": len(docs)},
        "per_folder": {k: dict(v) for k, v in sorted(by_top.items())}, "custom_files": custom, "documentation_files": docs, "upstream_components": ups,
        "classification_rule": "upstream = subdirectorio de segundo nivel que corresponde a un proyecto open source embebido (con LICENSE/manifiesto propio); custom = resto de ficheros de la carpeta; documentation = docs-arquitectura-funcional."})
    wcsv(ASIS / "application-inventory.csv", [{**{k: a[k] for k in ("id", "name", "layer", "cmdb_tech", "tier", "runtime", "custom_files", "custom_lines")},
        "custom_languages": "; ".join(a["custom_languages"]), "upstream_components": "; ".join(a["upstream_components"]), "upstream_files": a["upstream_files"],
        "accessibility": a["accessibility"], "analysis_status": a["analysis_status"], "discovered_iteration": a["discovered_iteration"], "discovery_reason": a["discovery_reason"],
        "requirements": sum(1 for r in reqs if r["app_id"] == a["id"]), "findings": sum(1 for f in fnd if f["app_id"] == a["id"]),
        "folder": f"{a['id']}-{slug(a['name'])}"} for a in apps] +
        [{"id": "EXT-%03d" % (i + 1), "name": u["reference"], "layer": "UNKNOWN", "cmdb_tech": "UNKNOWN", "tier": "UNKNOWN", "runtime": "UNKNOWN",
          "accessibility": "NOT_ACCESSIBLE", "analysis_status": "NOT_ACCESSIBLE", "discovery_reason": f"Referenciado en {u['path']}:{u['line']}"} for i, u in enumerate(unres)])
    wcsv(ASIS / "dependency-inventory.csv", [{**d, "protocols": "; ".join(d["protocols"]), "integration_ids": "; ".join(d["integration_ids"])} for d in deps])
    wjson(ASIS / "integration-inventory.json", ints)
    wjson(ASIS / "evidence-registry.json", {"commit": COMMIT, "count": len(evid), "evidence": evid})
    wjsonl(ASIS / "requirements-master.jsonl", reqs)
    wcsv(ASIS / "findings-master.csv", fnd)
    wcsv(ASIS / "unresolved-references.csv", unres)
    wcsv(ASIS / "data-entities.csv", ents); wcsv(ASIS / "batch-jobs.csv", jobs); wcsv(ASIS / "screens.csv", scr)
    corpus = "\n".join(e["snippet"].lower() for e in evid)
    caps = []
    for name, rx in REFCAPS:
        hits = [e for e in evid if re.search(rx, e["snippet"], re.I)]
        appsh = sorted({e["app_id"] for e in hits if e["app_id"] and e["app_id"] != "DOC"})
        caps.append({"capability": name, "status": "IDENTIFIED" if appsh else ("DOCUMENTED_ONLY" if hits else "NOT_FOUND"),
                     "applications": "; ".join(appsh), "evidence_sample": "; ".join(e["id"] for e in hits[:5]),
                     "note": "" if appsh else ("Solo aparece en documentación." if hits else "No se ha localizado evidencia en el código propio ni en la documentación .md (ausencia de evidencia ≠ ausencia de capacidad; puede residir en upstream o fuera del repositorio).")})
    wcsv(ASIS / "banking-capability-coverage.csv", caps)
    # ---- checklist y artefactos por app
    allchk = []
    for a in apps:
        aid = a["id"]; d = app_folder(a); d.mkdir(parents=True, exist_ok=True)
        R = [r for r in reqs if r["app_id"] == aid]; Fd = [f for f in fnd if f["app_id"] == aid]
        I = [i for i in ints if aid in (i["source_id"], i["target_id"])]; E = [e for e in evid if e["app_id"] == aid]
        ctx = {"langs": a["custom_languages"], "fnd": Fd, "ints": I, "reqs": R, "jobs": [j["job"] for j in jobs if j["app_id"] == aid],
               "ents": sorted({x["entity"] for x in ents if x["app_id"] == aid}), "unres": [u["reference"] for u in unres if u["path"].startswith(a["folder"] + "/")],
               "manifests": [f"{u['manifest']} v{u['declared_version']}" for u in ups if u["app_folder"] == a["folder"] and u["manifest"]] +
                            [f["path"] for f in files if f["top"] == a["folder"] and f["kind"] == "custom" and f["path"].endswith(("package.json", "pom.xml"))]}
        chk = []
        for cid, text in checklist:
            st, ev, note = checklist_eval(cid, text, a, ctx)
            chk.append({"app_id": aid, "check_id": cid, "check": text, "status": st, "evidence": "; ".join(map(str, ev)), "observation": note})
        allchk += chk
        wcsv(d / "technology-checklist.csv", chk)
        wjsonl(d / "requirements.jsonl", R)
        wcsv(d / "requirements.csv", [{k: r[k] for k in ("id", "type", "title", "description", "capability", "lifecycle", "status", "confidence", "evidence_source")} |
                                      {"source": r["source_refs"][0]["permalink"], "evidence_ids": "; ".join(r["evidence_ids"])} for r in R])
        wjson(d / "evidence.json", E)
        wcsv(d / "findings.csv", Fd)
        wcsv(d / "integrations.csv", I)
        wcsv(d / "business-rules.csv", [r for r in R if r["type"] == "BR"], ["id", "title", "description", "business_rules", "lifecycle", "evidence_source", "evidence_ids"])
        wcsv(d / "screens.csv", [s for s in scr if s["app_id"] == aid] or [{"app_id": aid, "route": "", "component": "", "path": "", "line": ""}][:0], ["app_id", "route", "component", "path", "line"])
        wcsv(d / "data-model.csv", [x for x in ents if x["app_id"] == aid], ["app_id", "entity", "attribute", "type", "path", "line"])
        wcsv(d / "batch-jobs.csv", [x for x in jobs if x["app_id"] == aid], ["app_id", "job", "kind", "schedule", "path", "line"])
        comps = [{"component": f["path"], "type": "custom", "language": f["language"], "lines": f["lines"]} for f in files if f["top"] == a["folder"] and f["kind"] == "custom"] + \
                [{"component": u["path"], "type": "upstream", "language": "; ".join(u["top_languages"]), "lines": u["lines"], "version": u["declared_version"], "analysis_status": u["analysis_status"]} for u in ups if u["app_folder"] == a["folder"]]
        wcsv(d / "components.csv", comps)
        wcsv(d / "traceability.csv", [{"requirement_id": r["id"], "evidence_id": e, "source": r["source_refs"][0]["path"], "line": r["source_refs"][0]["line_start"],
                                       "integrations": "; ".join(r["integrations"]), "findings": "; ".join(f["id"] for f in Fd if r["id"] in f["related_requirements"])} for r in R for e in r["evidence_ids"]])
        gaps = [f"- **{r['id']}**: {g}" for r in R for g in r["gaps"]][:60]
        (d / "gaps.md").write_text(f"# Gaps de conocimiento — {aid} {a['name']}\n\n" + ("\n".join(gaps) if gaps else "Sin gaps registrados.") +
            "\n\n## Componentes upstream pendientes\n" + ("\n".join(f"- `{u['path']}` ({u['files']} ficheros, {u['lines']} líneas) — {u['analysis_scope']}" for u in ups if u["app_folder"] == a["folder"]) or "Ninguno.") + "\n", encoding="utf-8")
        mm = ["flowchart LR", f'  A["{aid} {a["name"]}"]']
        for k, i in enumerate({(i["source"], i["target"], i["protocol"]) for i in I if i["status"] != "CONFIRMED_DISABLED"}):
            mm.append(f'  n{k}["{i[0] if i[1] == a["name"] else i[1]}"]')
            mm.append(f'  A -->|{i[2]}| n{k}' if i[0] == a["name"] else f'  n{k} -->|{i[2]}| A')
        (d / "context-diagram.mmd").write_text("\n".join(mm) + "\n", encoding="utf-8")
    wcsv(ASIS / "technology-checklist-master.csv", allchk)
    st = collections.Counter(c["status"] for c in allchk)
    cov = {"generated": TODAY, "commit": COMMIT, "applications": {"total": len(apps), "accessible": len(apps), "analyzed_full": sum(a["analysis_status"] == "ANALYZED" for a in apps),
            "partially_analyzed": sum(a["analysis_status"] == "PARTIALLY_ANALYZED" for a in apps), "not_accessible_references": len(unres)},
           "sources": {"custom_files": len(custom), "custom_files_with_requirements": len({r["source_refs"][0]["path"] for r in reqs if r["evidence_source"] != "DOCUMENTATION_SDD"}),
                       "documentation_files": len(docs), "upstream_files_inventoried": sum(u["files"] for u in ups), "upstream_files_functionally_analyzed": 0},
           "requirements": {"total": len(reqs), "by_type": dict(collections.Counter(r["type"] for r in reqs)), "by_source": dict(collections.Counter(r["evidence_source"] for r in reqs)),
                            "obsolete_candidates": sum(r["lifecycle"] != "ACTIVE" for r in reqs)},
           "findings": {"total": len(fnd), "by_severity": dict(collections.Counter(f["severity"] for f in fnd)), "by_category": dict(collections.Counter(f["category"] for f in fnd))},
           "integrations": {"total": len(ints), "by_status": dict(collections.Counter(i["status"] for i in ints))}, "dependencies": len(deps),
           "checklist": {"points_per_app": len(checklist), "total_evaluations": len(allchk), "by_status": dict(st)},
           "capabilities": dict(collections.Counter(c["status"] for c in caps)), "iterations": its}
    wjson(ASIS / "discovery-coverage.json", cov)
    print(json.dumps({k: cov[k] for k in ("applications", "sources", "checklist", "capabilities")}, ensure_ascii=False))

if __name__ == "__main__":
    main()
