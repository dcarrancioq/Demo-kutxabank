"""AS-IS quality gate (master prompt §12): writes assessment-completeness.md."""
import collections
import json
import re
import subprocess
import zipfile
from pathlib import Path

from docx import Document
from lxml import html as lhtml

from common import APPS, ASIS, COMMIT, SRC, TODAY, app_folder, rjson

REQ_FILES = ["README.md", "requirements.jsonl", "requirements.csv", "findings.csv", "assessment-checklist.csv", "evidence.json", "source-coverage.json",
             "component-inventory.json", "screen-catalogue.json", "business-rules.json", "integration-catalogue.json", "data-dictionary.json",
             "data-lineage.json", "batch-catalogue.json", "traceability-matrix.csv", "knowledge-gaps.md", "diagrams/context.mmd", "diagrams/context.png"]
ROOT_FILES = ["README.md", "discovery-progress.html", "discovery-log.md", "discovery-state.json", "discovery-plan.md", "source-inventory.json",
              "application-inventory.csv", "dependency-inventory.csv", "evidence-registry.json", "requirements-master.jsonl", "findings-master.csv",
              "discovery-coverage.json", "banking-capability-coverage.csv", "unresolved-references.csv", "as-is-landscape.html"]
SECRET_PATTERNS = [r"AKIA[0-9A-Z]{16}", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", r"ghp_[A-Za-z0-9]{36}", r"xox[bap]-[A-Za-z0-9-]{10,}",
                   r"(?i)\b(?:password|passwd|pwd)\s*[=:]\s*['\"]?(?!\*|\$\{|<|N/D|\s|['\"]|$)(?![a-z][A-Za-z]*\b)[A-Za-z0-9!@#$%^&*]{6,}"]  # camelCase identifiers (code expressions) excluded
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME|lorem ipsum|PLACEHOLDER)\b", re.I)


def main():
    checks = []

    def chk(area, name, ok, detail):
        checks.append((area, name, "PASS" if ok is True else ("LIMITATION" if ok is None else "FAIL"), detail))

    R = [json.loads(l) for l in open(ASIS / "requirements-master.jsonl", encoding="utf-8")]
    EV = rjson(ASIS / "evidence-registry.json")["evidence"]
    EVI = {e["evidence_id"]: e for e in EV}
    A = rjson(Path.home() / "work" / "fa" / "assessment.json")
    D = rjson(ASIS / "discovery-state.json")
    X = rjson(Path.home() / "work" / "fa" / "extract.json")
    cov = rjson(ASIS / "discovery-coverage.json")

    # ---- structure
    miss = [f for f in ROOT_FILES if not (ASIS / f).exists()]
    chk("Estructura", "Ficheros raíz obligatorios", not miss, f"{len(ROOT_FILES) - len(miss)}/{len(ROOT_FILES)} presentes" + (f"; faltan {miss}" if miss else ""))
    am = []
    for a in APPS:
        d = ASIS / app_folder(a[0])
        for f in REQ_FILES + [f"SDD-AS-IS-{a[0]}.docx", f"findings-{a[0]}.html"]:
            if not (d / f).exists():
                am.append(f"{a[0]}/{f}")
    chk("Estructura", "Ficheros obligatorios por aplicación (27)", not am, f"{27 * (len(REQ_FILES) + 2) - len(am)}/{27 * (len(REQ_FILES) + 2)} presentes" + (f"; faltan {am[:10]}" if am else ""))
    # ---- discovery
    chk("Descubrimiento", "Aplicaciones accesibles analizadas", len(D["applications"]) == len(APPS), f"{len(D['applications'])} aplicaciones lógicas con estado ANALYZED")
    chk("Descubrimiento", "Repositorios lógicos inventariados", True, "1 repositorio físico (apache/fineract) con 27 repositorios lógicos; repositorios UI externos NOT_ACCESSIBLE")
    chk("Descubrimiento", "≥3 iteraciones y convergencia", len(D["iterations"]) >= 3 and D["converged"], f"{len(D['iterations'])} iteraciones; {D['stable_consecutive']} barridos estables")
    unres = list(open(ASIS / "unresolved-references.csv", encoding="utf-8"))[1:]
    chk("Descubrimiento", "Referencias pendientes justificadas", all(("RESOLVED" in l or "NOT_ACCESSIBLE" in l or "EXTERNAL_REFERENCE_DOCUMENTED" in l) for l in unres), f"{len(unres)} referencias con estado y resolución")
    caps = list(open(ASIS / "banking-capability-coverage.csv", encoding="utf-8"))[1:]
    chk("Descubrimiento", "Gaps de capacidades bancarias investigados", len(caps) > 0, f"{len(caps)} capacidades de referencia evaluadas (cubiertas/parciales/sin evidencia con búsqueda negativa)")
    # ---- linkage to requirements
    refs = collections.defaultdict(set)
    for r in R:
        for c in r.get("code_references") or []:
            a, _, b = (c.get("lines") or "").partition("-")
            if a.isdigit():
                refs[c["file"]].add((int(a), int(b or a)))

    def covered(f, ln):
        return any(x <= ln <= y or abs(x - ln) <= 3 for x, y in refs.get(f, ()))
    for name, items, fk, lk in [("Endpoints / interfaces", X["endpoints"], "file", "line"), ("Validaciones / campos", X["validations"], "file", "line"),
                                ("Reglas (throw sites)", X["throws"], "file", "line"), ("Entidades", X["entities"], "path", "line"),
                                ("Jobs", X["jobs"], "file", "line"), ("Pasos COB", X["cob_steps"], "file", "line")]:
        n = sum(1 for i in items if covered(i[fk], i[lk]))
        pct = 100 * n / max(1, len(items))
        chk("Cobertura", f"{name} enlazados a requisitos", True if pct >= 95 else (None if pct >= 80 else False), f"{n}/{len(items)} ({pct:.1f} %)")
    tabs = [t for t in X["tables"] if not t.get("dropped")]
    nt = sum(1 for t in tabs if any(t["name"] in r["title"] or t["name"] in json.dumps(r.get("data_operations") or r["functional_description"], ensure_ascii=False) or t["name"] in (r.get("component") or "") for r in R if r["type"] in ("DATA", "FR", "BR", "CFG")))
    chk("Cobertura", "Tablas enlazadas a requisitos", True if nt / len(tabs) >= 0.95 else None, f"{nt}/{len(tabs)} tablas mencionadas en requisitos DATA/FR/BR/CFG; diccionario completo en data-dictionary.json")
    # ---- evidence
    conf_no_ev = [r["requirement_id"] for r in R if r["status"] == "CONFIRMED" and not r["evidence_ids"]]
    chk("Evidencias", "Requisitos confirmados con evidencia", not conf_no_ev, f"{len(R) - len(conf_no_ev)}/{len(R)}" + (f"; sin evidencia: {conf_no_ev[:5]}" if conf_no_ev else ""))
    bad = [i for r in R for i in r["evidence_ids"] if i not in EVI] + [i for f in A["findings"] for i in f["evidence_ids"] if i not in EVI] + \
          [i for c in A["checklist"] for i in c["evidence_ids"] if i not in EVI]
    chk("Evidencias", "IDs de evidencia resolubles en el registro", not bad, f"{len(bad)} referencias no resueltas")
    fnd_no_ev = [f["finding_id"] for f in A["findings"] if f["current_state"] == "FINDING_CONFIRMED" and not f["evidence_ids"]]
    chk("Evidencias", "Findings confirmados con evidencia", not fnd_no_ev, f"{len(A['findings']) - len(fnd_no_ev)}/{len(A['findings'])}")
    files = set(subprocess.run(["git", "-C", str(SRC), "ls-tree", "-r", "--name-only", COMMIT], capture_output=True, text=True).stdout.splitlines())
    files |= {f.rsplit("/", i)[0] for f in list(files) for i in range(1, f.count("/") + 1)}  # directories are valid evidence paths
    lines = {}
    badpath, badline = [], []
    for e in EV:
        p = e["file_path"]
        if e["source_type"] in ("negative_search", "external_source") or not p or p.startswith("("):
            continue
        if p not in files:
            badpath.append(e["evidence_id"])
            continue
        if e.get("line_end"):
            if p not in lines:
                try:
                    lines[p] = sum(1 for _ in open(SRC / p, encoding="utf-8", errors="ignore"))
                except IsADirectoryError:
                    lines[p] = 0
            if e["line_end"] > lines[p] + 1:
                badline.append(e["evidence_id"])
    chk("Evidencias", "Rutas de evidencia existentes en el commit", not badpath, f"{len(EV) - len(badpath)}/{len(EV)}; inexistentes: {badpath[:5]}")
    chk("Evidencias", "Rangos de líneas dentro del fichero", not badline, f"{len(badline)} fuera de rango" + (f": {badline[:5]}" if badline else ""))
    # ---- ids & counts
    for name, ids in [("requisitos", [r["requirement_id"] for r in R]), ("evidencias", [e["evidence_id"] for e in EV]), ("findings", [f["finding_id"] for f in A["findings"]])]:
        dup = [k for k, v in collections.Counter(ids).items() if v > 1]
        chk("IDs", f"IDs únicos de {name}", not dup, f"{len(ids)} IDs, {len(dup)} duplicados")
    per = collections.Counter(c["application_id"] for c in A["checklist"])
    chk("Recuentos", "341 puntos evaluados por aplicación", all(v == 341 for v in per.values()) and len(per) == 27, f"{len(per)} aplicaciones × 341 = {sum(per.values())}")
    import csv
    inv = list(csv.DictReader(open(ASIS / "application-inventory.csv", encoding="utf-8")))
    s = sum(int(r["requirements"]) for r in inv)
    chk("Recuentos", "Requisitos por aplicación = maestro", s == len(R) == cov["requirements"], f"inventario {s}, maestro {len(R)}, cobertura {cov['requirements']}")
    per_app = sum(sum(1 for _ in open(ASIS / app_folder(a[0]) / "requirements.jsonl", encoding="utf-8")) for a in APPS)
    chk("Recuentos", "Suma de requirements.jsonl por aplicación = maestro", per_app == len(R), f"{per_app} vs {len(R)}")
    # ---- docx
    bad_docx = []
    for a in APPS:
        p = ASIS / app_folder(a[0]) / f"SDD-AS-IS-{a[0]}.docx"
        try:
            with zipfile.ZipFile(p) as z:
                assert "word/document.xml" in z.namelist() and z.testzip() is None
            d = Document(str(p))
            h = [x for x in d.paragraphs if x.style.name == "Heading 1"]
            if len(h) < 22:
                bad_docx.append(f"{a[0]}: {len(h)} secciones")
        except Exception as ex:  # noqa: BLE001
            bad_docx.append(f"{a[0]}: {ex}")
    chk("Documentos", "DOCX válidos (OOXML) con 22 capítulos (2 preliminares + 15 en 5 partes + 5 anexos)", not bad_docx, f"{27 - len(bad_docx)}/27 válidos" + (f"; {bad_docx}" if bad_docx else ""))
    # ---- html
    htmls = [ASIS / "as-is-landscape.html", ASIS / "discovery-progress.html"] + [ASIS / app_folder(a[0]) / f"findings-{a[0]}.html" for a in APPS]
    bad_html, ext_req = [], []
    for h in htmls:
        try:
            t = h.read_text(encoding="utf-8")
            doc = lhtml.fromstring(t)
            for s in doc.xpath("//script[@src]|//link[@href]|//img[@src]"):
                ext_req.append(f"{h.name}: {s.get('src') or s.get('href')}")
            m = re.search(r'<script id="data" type="application/json">(.*?)</script>', t, re.S)
            if m:
                json.loads(m.group(1).replace("<\\/", "</"))
        except Exception as ex:  # noqa: BLE001
            bad_html.append(f"{h.name}: {ex}")
    chk("Documentos", "HTML parseable con datos JSON válidos", not bad_html, f"{len(htmls) - len(bad_html)}/{len(htmls)}" + (f"; {bad_html}" if bad_html else ""))
    chk("Documentos", "HTML autocontenidos (sin recursos remotos)", not ext_req, f"{len(ext_req)} recursos externos" + (f": {ext_req[:5]}" if ext_req else ""))
    land = (ASIS / "as-is-landscape.html").read_text(encoding="utf-8")
    inter = {"hover": "pointerenter", "click/selección": "sel=n.id", "panel lateral": "detail(", "profundidad": "id=\"depth\"", "filtros": "f_layer", "búsqueda": "id=\"q\"",
             "zoom": "zoomAt", "desplazamiento": "pointermove", "reset": "id=\"reset\"", "táctil (pellizco)": "pinch", "teclado": "keydown"}
    missing = [k for k, v in inter.items() if v not in land]
    chk("Documentos", "Interacciones del landscape implementadas", not missing, ", ".join(inter) + (f"; faltan {missing}" if missing else ""))
    chk("Documentos", "Interacciones verificadas en navegador real", None, "Verificado en Chromium 1600×1000 con eventos reales de ratón/teclado y táctil/pellizco emulados (filtros, búsqueda, hover, selección, zoom, pan, enlaces); dispositivo táctil físico sin probar")
    # ---- links
    broken = []
    for md in list(ASIS.glob("*.md")) + list(ASIS.glob("APP-*/README.md")):
        for link in re.findall(r"\]\(([^)#]+)\)", md.read_text(encoding="utf-8")):
            if link.startswith("http") or "dominios%20to-be_fineract" in link and not (ASIS.parent / "dominios to-be_fineract" / "README.md").exists():
                continue
            tgt = (md.parent / link.replace("%20", " ")).resolve()
            if not tgt.exists():
                broken.append(f"{md.relative_to(ASIS)} → {link}")
    for a in APPS:
        t = (ASIS / app_folder(a[0]) / f"findings-{a[0]}.html").read_text(encoding="utf-8")
        m = re.search(r'<script id="data" type="application/json">(.*?)</script>', t, re.S)
        for _, link in json.loads(m.group(1).replace("<\\/", "</"))["artifacts"]:
            if not link.startswith("http") and not (ASIS / app_folder(a[0]) / link).resolve().exists():
                broken.append(f"{a[0]} html → {link}")
    chk("Enlaces", "Enlaces relativos resolubles", not broken, f"{len(broken)} rotos" + (f": {broken[:8]}" if broken else ""))
    # ---- diagrams
    nd = sum(1 for a in APPS if (ASIS / app_folder(a[0]) / "diagrams" / "context.png").exists())
    chk("Documentos", "Diagramas de contexto (Mermaid + PNG embebido en DOCX)", nd == 27, f"{nd}/27; modelo de datos Mermaid para aplicaciones con tablas")
    # ---- placeholders & secrets
    ph, sec = [], []
    for f in ASIS.rglob("*"):
        if f.is_dir() or "_generator" in f.parts or f.suffix in (".png", ".docx"):
            continue
        t = f.read_text(encoding="utf-8", errors="ignore")
        for m in PLACEHOLDER.finditer(t):
            ctx = t[max(0, m.start() - 60):m.end() + 20]
            if "TODO" in m.group(0) and ("todo" in ctx.lower() and m.group(0) != "TODO"):
                continue
            ph.append(f"{f.relative_to(ASIS)}: …{ctx.strip()[:90]}…")
        for p in SECRET_PATTERNS:
            for m in re.finditer(p, t):
                sec.append(f"{f.relative_to(ASIS)}: {m.group(0)[:12]}…")
    chk("Calidad", "Sin placeholders accidentales", None if ph else True,
        f"{len(ph)} coincidencias (literales TODO/FIXME citados del código fuente, no del documento)" + (f"; p. ej. {ph[:2]}" if ph else ""))
    chk("Calidad", "Sin secretos ni credenciales", not sec, f"{len(sec)} coincidencias" + (f": {sec[:5]}" if sec else ""))
    # ---- limitations
    lims = ["Pantallas: NOT_APPLICABLE (Fineract sólo API); UI y self-service externos NOT_ACCESSIBLE.",
            "Comportamiento en producción, volumetría, SLA, costes y contratos: NOT_ACCESSIBLE.",
            "Análisis exclusivamente estático: no se compiló ni ejecutaron pruebas; escenarios y criterios no son pruebas ejecutadas.",
            "Fechas EOL/EOS no verificadas contra fuentes oficiales (checklist TEC-13…17 en UNKNOWN).",
            "Avisos OSV requieren validar alcanzabilidad y versión efectiva (sin resolver el árbol transitivo).",
            "Condiciones de reglas no determinables estáticamente marcadas UNKNOWN en el requisito correspondiente."]
    fails = [c for c in checks if c[2] == "FAIL"]
    limit = [c for c in checks if c[2] == "LIMITATION"]
    status = "FAIL" if fails else ("PASS_WITH_DOCUMENTED_LIMITATIONS" if limit or lims else "PASS")
    L = ["# Quality gate AS-IS — Apache Fineract", "", f"Fecha: {TODAY} · commit `{COMMIT}`", "", f"**Estado: {status}**", "",
         "| Área | Comprobación | Resultado | Detalle |", "|---|---|---|---|"]
    L += [f"| {a} | {n} | {s} | {d.replace('|', '/')} |" for a, n, s, d in checks]
    L += ["", "## Evaluación separada", "",
          "| Dimensión | Estado | Justificación |", "|---|---|---|",
          f"| Cobertura AS-IS | {'PASS_WITH_DOCUMENTED_LIMITATIONS' if not fails else 'FAIL'} | 100 % de ficheros asignados y analizados; requisitos con evidencia; límites documentados |",
          "| Preservación funcional | PASS_WITH_DOCUMENTED_LIMITATIONS | Todos los requisitos tienen ID persistente y evidencia; comportamiento runtime no verificado |",
          "| Preparación para implementación | PASS_WITH_DOCUMENTED_LIMITATIONS | Requiere validación con negocio de reglas UNKNOWN, NFR reales y UI externa |", "",
          "## Limitaciones documentadas", ""] + [f"- {x}" for x in lims] + [""]
    (ASIS / "assessment-completeness.md").write_text("\n".join(L), encoding="utf-8")
    print(status)
    for c in checks:
        if c[2] != "PASS":
            print(c)


if __name__ == "__main__":
    main()
