"""README, log, estado, dashboard de progreso y quality gate AS-IS (validaciones reales)."""
import collections, csv, re, zipfile
from common import *

def gate():
    reqs = rjsonl(ASIS / "requirements-master.jsonl"); evid = {e["id"] for e in rjson(ASIS / "evidence-registry.json")["evidence"]}
    fnd = rjson(GEN / "_work/findings.json"); apps = rjson(GEN / "_work/apps.json"); cov = rjson(ASIS / "discovery-coverage.json")
    checks = []
    def C(name, ok, detail, limit=False): checks.append({"check": name, "result": "PASS" if ok else ("LIMITATION" if limit else "FAIL"), "detail": detail})
    ids = [r["id"] for r in reqs]; C("IDs de requisito únicos", len(ids) == len(set(ids)), f"{len(ids)} requisitos")
    fids = [f["id"] for f in fnd]; C("IDs de finding únicos", len(fids) == len(set(fids)), f"{len(fids)} findings")
    bad = [r["id"] for r in reqs if not r["evidence_ids"] or any(e not in evid for e in r["evidence_ids"])]; C("Todos los requisitos con evidencia resoluble", not bad, f"sin evidencia: {len(bad)}")
    C("Cobertura fuente→requisito (código propio)", cov["sources"]["custom_files"] == cov["sources"]["custom_files_with_requirements"], f"{cov['sources']['custom_files_with_requirements']}/{cov['sources']['custom_files']} ficheros")
    missing = [a["id"] for a in apps if not (app_folder(a) / f"SDD-AS-IS-{a['id']}.docx").exists() or not (app_folder(a) / "tech-security-report.html").exists()]
    C("SDD DOCX e informe HTML por aplicación", not missing, f"faltan: {missing}")
    badz = []
    for a in apps:
        p = app_folder(a) / f"SDD-AS-IS-{a['id']}.docx"
        try:
            with zipfile.ZipFile(p) as z:
                if "word/document.xml" not in z.namelist(): badz.append(a["id"])
        except Exception:
            badz.append(a["id"])
    C("DOCX válidos (OOXML)", not badz, f"inválidos: {badz}")
    broken = []
    for h in list(ASIS.glob("*.html")) + list(ASIS.glob("APP-*/*.html")):
        for href in re.findall(r"href=['\"]([^'\"#]+)['\"]", h.read_text(encoding="utf-8")):
            if href.startswith(("http", "mailto", "${")) : continue
            if not (h.parent / href).exists(): broken.append(f"{h.name}->{href}")
    C("Enlaces relativos HTML resolubles (estáticos)", not broken, f"rotos: {broken[:5]}")
    ph = [p.name for p in ASIS.rglob("*") if p.is_file() and p.suffix in (".md", ".csv", ".json", ".jsonl", ".html") and "_generator" not in str(p) and re.search(r"\bTODO\b|lorem ipsum|TBD\b", p.read_text(encoding="utf-8", errors="ignore"))]
    C("Sin marcadores de contenido pendiente", not ph, f"{ph[:5]}")
    sec = [p.name for p in ASIS.rglob("*") if p.is_file() and p.suffix in (".md", ".csv", ".json", ".jsonl", ".html") and "demo_insecure_static_jwt_secret" in p.read_text(encoding="utf-8", errors="ignore")]
    C("Sin secretos en artefactos (valor del secreto JWT redactado)", not sec, f"{sec[:5]}")
    C("Iteraciones mínimas (3) y convergencia (2 sin novedades)", len(cov["iterations"]) >= 3 and all(i["new_count"] == 0 for i in cov["iterations"][-2:]), f"{len(cov['iterations'])} iteraciones")
    C("Checklist 341 puntos × aplicación", cov["checklist"]["total_evaluations"] == 341 * len(apps), f"{cov['checklist']['total_evaluations']} evaluaciones")
    C("Análisis funcional de componentes upstream embebidos", False, f"{cov['sources']['upstream_files_inventoried']} ficheros inventariados, 0 analizados funcionalmente (lote U pendiente)", limit=True)
    C("Requisitos documentales confirmados en código", False, f"{cov['requirements']['by_source'].get('DOCUMENTATION_SDD',0)} requisitos SDD documentales con implementación NOT_FOUND en código propio", limit=True)
    status = "FAIL" if any(c["result"] == "FAIL" for c in checks) else ("PASS_WITH_DOCUMENTED_LIMITATIONS" if any(c["result"] == "LIMITATION" for c in checks) else "PASS")
    return status, checks

def main():
    apps = rjson(GEN / "_work/apps.json"); cov = rjson(ASIS / "discovery-coverage.json"); its = cov["iterations"]; unres = rjson(GEN / "_work/unresolved.json")
    fnd = rjson(GEN / "_work/findings.json"); ups = rjson(GEN / "_work/upstream.json")
    log = ["# Discovery log", "", f"Repositorio {REPO_URL} · commit `{COMMIT}` · generado {TODAY}", ""]
    for it in its:
        log += [f"## Iteración {it['iteration']} — {it['objective']}", f"- Nuevas aplicaciones: **{it['new_count']}**" + (f" ({', '.join(it['new_applications'])})" if it["new_applications"] else ""),
                *( [f"- Procesadas como punto de partida: {', '.join(it['processed'])}"] if it.get("processed") else []),
                *( [f"- Rondas de expansión transitiva: {it['rounds']}"] if it.get("rounds") else []),
                *( [f"- Servicios CMDB sin carpeta: {it['cmdb_without_folder'] or 'ninguno'} · carpetas sin entrada CMDB: {it['folder_without_cmdb'] or 'ninguna'}"] if "cmdb_without_folder" in it else []), ""]
    log += ["## Referencias no resueltas", *[f"- `{u['reference']}` — {u['path']}:{u['line']} → {u['status']}" for u in unres], "",
            "## Decisión de convergencia", "Las iteraciones 4 y 5 re-ejecutaron todas las búsquedas (referencias directas, inversas, hostnames, colas, tópicos, rutas de ficheros) sin nuevas aplicaciones: convergencia alcanzada para el código propio. El análisis funcional de los componentes upstream queda como lote pendiente (no bloquea la convergencia del grafo de aplicaciones porque sus referencias bancarias están en el código propio)."]
    (ASIS / "discovery-log.md").write_text("\n".join(log) + "\n", encoding="utf-8")
    status, checks = gate()
    wjson(ASIS / "discovery-state.json", {"repository": REPO_URL, "commit": COMMIT, "generated": TODAY, "phase": "AS-IS completado; TO-BE generado", "iterations_done": len(its),
        "converged": True, "quality_gate": status, "pending_batches": [{"batch": "U", "scope": "Análisis funcional de componentes upstream embebidos", "components": [u["path"] for u in ups]}],
        "regenerate": "cd 'findings as-is/_generator' && python3 discover.py && python3 integrations.py && python3 requirements.py && python3 build_asis.py && python3 functional_spec.py && python3 render_asis.py && python3 landscape_asis.py && python3 tobe.py && python3 tobe_docs.py && python3 tobe_landscape.py && python3 tech_report.py && python3 docs_asis.py"})
    sev = collections.Counter(f["severity"] for f in fnd)
    md = [f"# Quality gate AS-IS — {status}", "", f"Commit `{COMMIT}` · {TODAY}", "", "| Verificación | Resultado | Detalle |", "|---|---|---|",
          *[f"| {c['check']} | {c['result']} | {c['detail']} |" for c in checks], "", "## Limitaciones documentadas",
          "- Los 23 componentes open source embebidos (≈160.000 ficheros) se han inventariado (manifiesto, versión, licencia, lenguajes, volumen) pero no analizado funcionalmente; se registran como findings `INFO`/`NOT_ASSESSED`.",
          "- Los requisitos de los SDD documentales (`docs-arquitectura-funcional/sdd`) se incluyen con evidencia documental y gap explícito, porque su implementación no aparece en el código propio.",
          "- El repositorio es sintético: severidades e impactos se refieren al artefacto y deben validarse en un entorno real.",
          "- Sin escaneo SCA/CVE online: solo se cita una vulnerabilidad pública conocida (commons-collections 3.2.1), marcada para confirmación."]
    (ASIS / "assessment-completeness.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    rd = [f"# Findings AS-IS — Demo-kutxabank", "", f"Assessment basado en evidencias del repositorio {REPO_URL} (commit `{COMMIT}`). Quality gate: **{status}**.", "",
          "## Cifras", f"- Aplicaciones: {cov['applications']['total']} accesibles ({cov['applications']['analyzed_full']} analizadas completas, {cov['applications']['partially_analyzed']} parciales por upstream) + {len(unres)} referencias no accesibles.",
          f"- Requisitos atómicos: {cov['requirements']['total']} ({', '.join(f'{k} {v}' for k,v in cov['requirements']['by_type'].items())}).",
          f"- Findings: {cov['findings']['total']} ({', '.join(f'{k} {v}' for k,v in sev.items())}).", f"- Integraciones: {cov['integrations']['total']} · dependencias: {cov['dependencies']}.",
          f"- Checklist Anexo A: {cov['checklist']['total_evaluations']} evaluaciones ({', '.join(f'{k} {v}' for k,v in cov['checklist']['by_status'].items())}).", "",
          "## Navegación", "- `as-is-landscape.html`: landscape interactivo · `discovery-progress.html`: dashboard · `assessment-completeness.md`: quality gate",
          "- Registros: `source-inventory.json`, `application-inventory.csv`, `dependency-inventory.csv`, `integration-inventory.json`, `evidence-registry.json`, `requirements-master.jsonl`, `findings-master.csv`, `technology-checklist-master.csv`, `data-entities.csv`, `batch-jobs.csv`, `screens.csv`, `banking-capability-coverage.csv`, `unresolved-references.csv`, `discovery-coverage.json`, `discovery-state.json`",
          "- Por aplicación (`APP-xxx-*`): `SDD-AS-IS-APP-xxx.docx`, `tech-security-report.html`, `requirements.jsonl/csv`, `evidence.json`, `findings.csv`, `technology-checklist.csv`, `components.csv`, `screens.csv`, `business-rules.csv`, `integrations.csv`, `data-model.csv`, `batch-jobs.csv`, `traceability.csv`, `gaps.md`, `context-diagram.mmd`",
          "- `_generator/`: scripts reproducibles que generan todos los artefactos a partir del repositorio (no modifican código fuente).", "",
          "## Estados de evidencia", "`CONFIRMED`, `CONFIRMED_DISABLED`, `INFERRED`, `CONFLICTING`, `UNKNOWN`, `NOT_ACCESSIBLE`, `NOT_ASSESSED`, `PARTIALLY_ANALYZED`. La ausencia de evidencia no se presenta como evidencia de ausencia.", "",
          "## Aplicaciones", "| ID | Aplicación | Capa | Tecnología | Estado | Req. | Findings |", "|---|---|---|---|---|---|---|"]
    inv = list(csv.DictReader(open(ASIS / "application-inventory.csv", encoding="utf-8")))
    rd += [f"| {r['id']} | [{r['name']}]({r['folder']}/tech-security-report.html) | {r['layer']} | {r['cmdb_tech']} | {r['analysis_status']} | {r['requirements']} | {r['findings']} |" for r in inv if r["id"].startswith("APP")]
    (ASIS / "README.md").write_text("\n".join(rd) + "\n", encoding="utf-8")
    # dashboard
    rows = "".join(f"<tr><td>{r['id']}</td><td><a href='{r['folder']}/tech-security-report.html'>{esc(r['name'])}</a></td><td>{r['layer']}</td><td>{r['analysis_status']}</td><td>{r['requirements']}</td><td>{r['findings']}</td><td>{r['discovered_iteration']}</td></tr>" for r in inv if r["id"].startswith("APP"))
    itr = "".join(f"<tr><td>{i['iteration']}</td><td>{esc(i['objective'])}</td><td>{i['new_count']}</td></tr>" for i in its)
    gk = "".join(f"<tr><td>{esc(c['check'])}</td><td>{c['result']}</td><td>{esc(c['detail'])}</td></tr>" for c in checks)
    k = lambda t, v: f"<div class=k><small>{t}</small><b>{v}</b></div>"
    (ASIS / "discovery-progress.html").write_text(f"""<!doctype html><html lang=es><meta charset=utf-8><title>Progreso del descubrimiento</title><style>body{{font:14px system-ui,Arial;margin:0;background:#f5f7fa}}header{{background:#0b3d91;color:#fff;padding:16px 26px}}main{{padding:18px 26px}}.k{{display:inline-block;background:#fff;border-radius:8px;padding:10px 16px;margin:4px;box-shadow:0 1px 3px #0002}}.k b{{display:block;font-size:22px}}table{{border-collapse:collapse;background:#fff;width:100%;margin:8px 0 18px}}td,th{{border:1px solid #e5e7eb;padding:5px 8px;font-size:12.5px}}th{{background:#eef2f7}}</style>
<header><h1>Dashboard de descubrimiento AS-IS</h1>Commit {COMMIT[:10]} · {TODAY} · Fase: AS-IS completado · Quality gate: <b>{status}</b></header><main>
{k('Aplicaciones', cov['applications']['total'])}{k('Analizadas completas', cov['applications']['analyzed_full'])}{k('Parciales (upstream)', cov['applications']['partially_analyzed'])}{k('No accesibles', len(unres))}
{k('Requisitos', cov['requirements']['total'])}{k('Findings', cov['findings']['total'])}{k('CRITICAL', sev.get('CRITICAL',0))}{k('HIGH', sev.get('HIGH',0))}{k('Integraciones', cov['integrations']['total'])}{k('Ficheros propios cubiertos', str(cov['sources']['custom_files_with_requirements'])+'/'+str(cov['sources']['custom_files']))}
{k('Upstream inventariado (ficheros)', cov['sources']['upstream_files_inventoried'])}{k('Upstream analizado funcionalmente', 0)}
<p><a href='as-is-landscape.html'>Landscape AS-IS</a> · <a href='../dominios to-be/to-be-landscape.html'>Landscape TO-BE</a> · <a href='../dominios to-be/modernization-progress.html'>Progreso TO-BE</a></p>
<h2>Iteraciones</h2><table><tr><th>#</th><th>Objetivo</th><th>Nuevas aplicaciones</th></tr>{itr}</table><h2>Quality gate</h2><table><tr><th>Verificación</th><th>Resultado</th><th>Detalle</th></tr>{gk}</table>
<h2>Aplicaciones</h2><table><tr><th>ID</th><th>Aplicación</th><th>Capa</th><th>Estado</th><th>Req.</th><th>Findings</th><th>Iteración</th></tr>{rows}</table></main></html>""", encoding="utf-8")
    print(status); [print(c) for c in checks if c["result"] != "PASS"]

if __name__ == "__main__":
    main()
