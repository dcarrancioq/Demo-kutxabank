"""Genera SDD AS-IS (.docx real), informe HTML tecnológico y de seguridad por aplicación, landscape AS-IS y dashboard."""
import collections
from docx import Document
from docx.shared import Pt, RGBColor
from common import *

SEVCOL = {"CRITICAL": "#b00020", "HIGH": "#e65100", "MEDIUM": "#f9a825", "LOW": "#2e7d32", "INFO": "#607d8b"}

def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Light Grid Accent 1"
    for i, h in enumerate(headers): t.rows[0].cells[i].text = str(h)
    for r in rows:
        c = t.add_row().cells
        for i, v in enumerate(r): c[i].text = "" if v is None else str(v)[:1200]
    return t

def sdd_docx(a, R, F, I, E, chk, comps, ents, jobs, scr, path):
    d = Document(); st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(9.5)
    d.add_heading(f"SDD AS-IS — {a['id']} {a['name']}", 0)
    d.add_paragraph(f"Especificación AS-IS reconstruida por ingeniería inversa basada en evidencias. Repositorio {REPO_URL}, rama {BRANCH}, commit {COMMIT}. Fecha {TODAY}.")
    d.add_heading("Control del documento", 1)
    table(d, ["Campo", "Valor"], [["Aplicación", f"{a['id']} {a['name']}"], ["Capa (CMDB)", a["layer"]], ["Tecnología (CMDB)", a["cmdb_tech"]], ["Tier", a["tier"]],
          ["Runtime", a["runtime"]], ["Estado de análisis", a["analysis_status"]], ["Iteración de descubrimiento", f"{a['discovered_iteration']} — {a['discovery_reason']}"],
          ["Requisitos", len(R)], ["Findings", len(F)], ["Evidencias", len(E)]])
    d.add_heading("1. Resumen ejecutivo", 1)
    purpose = next((r["description"] for r in R if r["title"].startswith("Propósito declarado")), "UNKNOWN")
    d.add_paragraph(f"Propósito declarado (README, CONFIRMED): {purpose}")
    sev = collections.Counter(f["severity"] for f in F)
    d.add_paragraph(f"Código propio: {a['custom_files']} ficheros / {a['custom_lines']} líneas ({', '.join(a['custom_languages'])}). "
                    f"Componentes upstream embebidos: {', '.join(a['upstream_components']) or 'ninguno'} ({a['upstream_files']} ficheros, análisis funcional pendiente). "
                    f"Findings por severidad: {dict(sev)}.")
    d.add_heading("2. Alcance, fuentes y limitaciones", 1)
    d.add_paragraph("Fuentes analizadas al 100 %: código propio de la carpeta y documentación SDD de docs-arquitectura-funcional. Los componentes upstream se inventarían (manifiesto, versión, licencia, volumen) y su análisis funcional queda como lote pendiente; los requisitos documentales no confirmados en código propio se marcan con gap explícito.")
    d.add_heading("3. Componentes", 1)
    table(d, ["Componente", "Tipo", "Lenguaje", "Líneas", "Versión"], [[c["component"], c["type"], c["language"], c["lines"], c.get("version", "")] for c in comps])
    if scr:
        d.add_heading("4. Pantallas y navegación", 1)
        table(d, ["Componente", "Ruta", "Fuente"], [[s["component"], s["route"] or "—", f"{s['path']}:{s['line']}"] for s in scr])
    d.add_heading("5. Requisitos (detalle atómico)", 1)
    for tp, title in [("FR", "Funcionales"), ("UI", "Interfaz de usuario"), ("FLD", "Campos"), ("BR", "Reglas de negocio"), ("INT", "Integración"), ("DATA", "Datos"),
                      ("BAT", "Batch"), ("SEC", "Seguridad"), ("CFG", "Configuración"), ("NFR", "No funcionales")]:
        rs = [r for r in R if r["type"] == tp]
        if not rs: continue
        d.add_heading(f"5.{tp} Requisitos {title} ({len(rs)})", 2)
        for r in rs:
            d.add_heading(f"{r['id']} — {r['title']}", 3)
            rows = [["Descripción", r["description"]], ["Estado / confianza", f"{r['status']} / {r['confidence']} — fuente {r['evidence_source']}"], ["Ciclo de vida", r["lifecycle"]],
                    ["Capacidad", r["capability"]], ["Entradas", r["inputs"]], ["Disparador", r["trigger"]], ["Lógica observada", r["processing_logic"]],
                    ["Reglas", " | ".join(x for x in r["business_rules"] if x)], ["Operaciones de datos", r["data_operations"]], ["Salidas", r["outputs"]],
                    ["Gestión de errores", r["error_handling"]], ["Seguridad", r["security"]], ["Integraciones", ", ".join(r["integrations"])],
                    ["Criterios de aceptación", "\n".join(r["acceptance_criteria"])], ["Escenarios de prueba", "\n".join(r["test_scenarios"])],
                    ["Evidencias", ", ".join(r["evidence_ids"])], ["Fuente", r["source_refs"][0]["permalink"]], ["Gaps", "\n".join(r["gaps"])]]
            table(d, ["Atributo", "Valor"], [x for x in rows if x[1] not in ("", None, "UNKNOWN") or x[0] in ("Descripción", "Fuente")])
    d.add_heading("6. Integraciones", 1)
    table(d, ["ID", "Origen", "Destino", "Protocolo", "Mecanismo", "Estado", "Fuente"], [[i["id"], i["source"], i["target"], i["protocol"], i["mechanism"], i["status"], f"{i['evidence_path']}:{i['evidence_line']}"] for i in I])
    d.add_heading("7. Datos", 1)
    table(d, ["Entidad", "Atributo", "Tipo/operación", "Fuente"], [[x["entity"], x["attribute"] or "", x["type"], f"{x['path']}:{x['line']}"] for x in ents]) if ents else d.add_paragraph("No se han observado estructuras de datos en el código propio (UNKNOWN).")
    d.add_heading("8. Batch y planificación", 1)
    table(d, ["Job", "Tipo", "Planificación", "Fuente"], [[j["job"], j["kind"], j["schedule"], f"{j['path']}:{j['line']}"] for j in jobs]) if jobs else d.add_paragraph("No se han observado jobs en el código propio.")
    d.add_heading("9. Findings tecnológicos y de seguridad", 1)
    table(d, ["ID", "Severidad", "Título", "Impacto", "Recomendación", "Fuente"], [[f["id"], f["severity"], f["title"], f["impact"], f["recommendation"], f"{f['path']}:{f['line'] or ''}"] for f in F])
    d.add_heading("10. Checklist tecnológico (Anexo A, 341 puntos)", 1)
    c = collections.Counter(x["status"] for x in chk); d.add_paragraph(f"Resultado: {dict(c)}. Detalle completo en technology-checklist.csv.")
    table(d, ["Punto", "Estado", "Evidencia", "Observación"], [[x["check_id"], x["status"], x["evidence"], x["observation"]] for x in chk if x["status"] != "UNKNOWN"])
    d.add_heading("11. Gaps y preguntas abiertas", 1)
    for g in sorted({g for r in R for g in r["gaps"]}): d.add_paragraph(g, style="List Bullet")
    d.save(path)

def report_html(a, R, F, I, chk, comps):
    sev = collections.Counter(f["severity"] for f in F); cs = collections.Counter(x["status"] for x in chk)
    rows = "".join(f"<tr><td>{esc(f['id'])}</td><td><span class=s style='background:{SEVCOL.get(f['severity'],'#999')}'>{f['severity']}</span></td><td>{esc(f['category'])}</td><td>{esc(f['title'])}</td><td>{esc(f['impact'])}</td><td>{esc(f['recommendation'])}</td><td><a href='{f['permalink']}'>{esc(f['path'])}:{f['line'] or ''}</a></td></tr>" for f in sorted(F, key=lambda f: list(SEVCOL).index(f["severity"])))
    chkrows = "".join(f"<tr data-s='{x['status']}'><td>{x['check_id']}</td><td>{esc(x['check'])}</td><td>{x['status']}</td><td>{esc(x['evidence'])}</td><td>{esc(x['observation'])}</td></tr>" for x in chk)
    irows = "".join(f"<tr><td>{i['id']}</td><td>{esc(i['source'])}</td><td>{esc(i['target'])}</td><td>{esc(i['protocol'])}</td><td>{esc(i['mechanism'])}</td><td>{i['status']}</td></tr>" for i in I)
    crow = "".join(f"<tr><td>{esc(c['component'])}</td><td>{c['type']}</td><td>{esc(c['language'])}</td><td>{c['lines']}</td><td>{esc(c.get('version',''))}</td></tr>" for c in comps)
    bars = "".join(f"<div class=bar><span>{k}</span><i style='width:{min(100,v*8)}%;background:{SEVCOL[k]}'></i><b>{v}</b></div>" for k, v in sev.items())
    return f"""<!doctype html><html lang=es><meta charset=utf-8><title>{a['id']} {esc(a['name'])} — Informe tecnológico y de seguridad</title>
<style>body{{font:14px system-ui,Segoe UI,Arial;margin:0;background:#f5f7fa;color:#1f2937}}header{{background:#0b3d91;color:#fff;padding:18px 28px}}main{{padding:20px 28px}}
.k{{display:inline-block;background:#fff;border-radius:8px;padding:10px 16px;margin:4px;box-shadow:0 1px 3px #0002}}table{{border-collapse:collapse;width:100%;background:#fff;margin:8px 0 20px}}
td,th{{border:1px solid #e5e7eb;padding:5px 7px;vertical-align:top;font-size:12.5px}}th{{background:#eef2f7;text-align:left}}.s{{color:#fff;border-radius:4px;padding:1px 6px;font-size:11px}}
.bar{{display:flex;align-items:center;gap:8px;margin:3px 0}}.bar span{{width:80px}}.bar i{{height:12px;display:block;border-radius:3px}}input,select{{padding:5px;margin:4px}}</style>
<header><h1>{a['id']} · {esc(a['name'])}</h1><div>Informe tecnológico y de seguridad · capa {esc(a['layer'])} · {esc(a['cmdb_tech'])} · {esc(a['tier'])} · commit {COMMIT[:10]}</div></header><main>
<div class=k>Requisitos <b>{len(R)}</b></div><div class=k>Findings <b>{len(F)}</b></div><div class=k>Integraciones <b>{len(I)}</b></div><div class=k>Checklist: {', '.join(f'{k} {v}' for k,v in cs.items())}</div>
<div class=k>Estado <b>{a['analysis_status']}</b></div><p><a href='SDD-AS-IS-{a['id']}.docx'>SDD AS-IS (.docx)</a> · <a href='requirements.csv'>requisitos.csv</a> · <a href='technology-checklist.csv'>checklist.csv</a> · <a href='../as-is-landscape.html'>Landscape</a></p>
<h2>Findings por severidad</h2>{bars}<h2>Findings</h2><table><tr><th>ID</th><th>Sev.</th><th>Cat.</th><th>Título</th><th>Impacto</th><th>Recomendación</th><th>Evidencia</th></tr>{rows}</table>
<h2>Componentes</h2><table><tr><th>Componente</th><th>Tipo</th><th>Lenguajes</th><th>Líneas</th><th>Versión</th></tr>{crow}</table>
<h2>Integraciones</h2><table><tr><th>ID</th><th>Origen</th><th>Destino</th><th>Protocolo</th><th>Mecanismo</th><th>Estado</th></tr>{irows}</table>
<h2>Checklist Anexo A (341 puntos)</h2><select onchange="for(const r of document.querySelectorAll('tr[data-s]'))r.style.display=(!this.value||r.dataset.s==this.value)?'':'none'"><option value=''>Todos</option><option>CONFIRMED</option><option>INFERRED</option><option>UNKNOWN</option></select>
<table><tr><th>Punto</th><th>Descripción</th><th>Estado</th><th>Evidencia</th><th>Observación</th></tr>{chkrows}</table></main></html>"""

def main():
    apps = rjson(GEN / "_work/apps.json"); reqs = rjsonl(ASIS / "requirements-master.jsonl"); fnd = rjson(GEN / "_work/findings.json"); ints = rjson(GEN / "_work/integrations.json")
    evid = rjson(GEN / "_work/evidence.json"); ents = rjson(GEN / "_work/entities.json"); jobs = rjson(GEN / "_work/jobs.json"); scr = rjson(GEN / "_work/screens.json")
    import csv
    for a in apps:
        aid = a["id"]; d = app_folder(a)
        R = [r for r in reqs if r["app_id"] == aid]; F = [f for f in fnd if f["app_id"] == aid]; I = [i for i in ints if aid in (i["source_id"], i["target_id"])]
        E = [e for e in evid if e.get("app_id") == aid]; chk = list(csv.DictReader(open(d / "technology-checklist.csv", encoding="utf-8")))
        comps = list(csv.DictReader(open(d / "components.csv", encoding="utf-8")))
        sdd_docx(a, R, F, I, E, chk, comps, [x for x in ents if x["app_id"] == aid], [x for x in jobs if x["app_id"] == aid], [x for x in scr if x["app_id"] == aid], d / f"SDD-AS-IS-{aid}.docx")
        (d / "tech-security-report.html").write_text(report_html(a, R, F, I, chk, comps), encoding="utf-8")
    print("rendered", len(apps))

if __name__ == "__main__":
    main()
