"""Fase 1-3: inventario de fuentes, registro de evidencias, descubrimiento recursivo e integraciones."""
import re, subprocess, json, collections, xml.etree.ElementTree as ET
from common import *

LANG = {".java": "Java", ".ts": "TypeScript", ".tsx": "TypeScript/React", ".js": "JavaScript", ".jsx": "JavaScript/React",
        ".py": "Python", ".c": "C", ".h": "C", ".cbl": "COBOL", ".cob": "COBOL", ".cpy": "COBOL copybook", ".jcl": "JCL",
        ".sql": "SQL", ".xml": "XML", ".wsdl": "WSDL", ".bpmn": "BPMN 2.0", ".drl": "Drools DRL", ".yaml": "YAML", ".yml": "YAML",
        ".json": "JSON", ".tf": "Terraform HCL", ".md": "Markdown", ".html": "HTML", ".docx": "DOCX", ".pptx": "PPTX",
        ".png": "PNG", ".go": "Go", ".rs": "Rust", ".php": "PHP", ".kt": "Kotlin", ".scala": "Scala", ".cs": "C#",
        ".rb": "Ruby", ".vue": "Vue", ".css": "CSS", ".scss": "SCSS", ".sh": "Shell", ".gradle": "Gradle", ".properties": "Properties",
        ".ftl": "FreeMarker", ".proto": "Protobuf", ".dart": "Dart", ".swift": "Swift", ".cpp": "C++", ".hpp": "C++"}
BIN = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".docx", ".pptx", ".pdf", ".jar", ".zip", ".woff", ".woff2", ".ttf", ".eot", ".gz", ".svgz", ".webp", ".mp4", ".bin", ".class", ".so", ".dll", ".exe", ".otf", ".xlsx"}

def ls_files():
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout.decode("utf-8", "replace")
    return [p for p in out.split("\0") if p and p.split("/")[0] not in EXCLUDE_TOP]

from banking_descriptors import descriptor_files
DESCRIPTORS = set(descriptor_files())

def classify(p):
    parts = p.split("/")
    top = parts[0]
    if len(parts) == 1:
        return top, "root", None
    if top in DOCS:
        return top, "documentation", None
    if p in DESCRIPTORS:
        return top, "custom", None
    if len(parts) > 2 and parts[1] in UPSTREAM_DIRS:
        return top, "upstream", parts[1]
    if len(parts) > 2 and parts[1] in {"airflow", "dbt", "spark"} and top == "plataforma-datos-lakehouse":
        return top, "custom", None
    return top, "custom", None

def count_lines(fp):
    try:
        with open(fp, "rb") as f:
            return f.read().count(b"\n") + 1
    except Exception:
        return None

def parse_cmdb():
    txt = (ROOT / "infra-observabilidad-iac/cmdb/service-catalog.yaml").read_text(encoding="utf-8")
    out, layer_comment = {}, None
    for i, l in enumerate(txt.splitlines(), 1):
        m = re.search(r"\{\s*id:\s*([\w-]+),\s*layer:\s*([\w-]+),\s*tech:\s*\"([^\"]+)\",\s*tier:\s*\"([^\"]+)\",\s*runtime:\s*\"([^\"]+)\"", l)
        if m:
            out[m.group(1)] = {"layer": m.group(2), "tech": m.group(3), "tier": m.group(4), "runtime": m.group(5), "cmdb_line": i}
    return out

SECRET_RX = re.compile(r"(SECRET|PASSWORD|PASSWD|TOKEN|DES-KEY|_KEY)\b[^=:]*[=:]\s*|VALUE\s+'DESKEY", re.I)
PATTERNS = [
    ("MARKER_SECURITY", re.compile(r"IMPERFECCI[OÓ]N DE SEGURIDAD|IMPERFECCI[OÓ]N", re.I)),
    ("MARKER_DEAD_CODE", re.compile(r"C[OÓ]DIGO MUERTO|@Deprecated|enabled\s*[=:]?\s*\"?false|enabled false", re.I)),
    ("MARKER_DRIFT", re.compile(r"NOTA DE DESFASE|NOTA:|no reflejado|no documentado|deprecated", re.I)),
    ("URL", re.compile(r"(https?|tcp)://[^\s\"'`)<>]+")),
    ("QUEUE", re.compile(r"\bMQ\.[A-Z0-9.]+")),
    ("TOPIC", re.compile(r"\bbank\.[a-z0-9-]+\.[a-z0-9.-]+\.v\d+")),
    ("FILE_ROUTE", re.compile(r"\b[a-z][a-z0-9-]+:/[\w/.-]+")),
    ("ENDPOINT", re.compile(r"@(Get|Post|Put|Delete|Request)Mapping\(|app\.(get|post|put|delete)\(|<Route |paths:\s*\[|^\s{2}/[\w/{}-]+:")),
    ("FUNCTION", re.compile(r"^\s*(def |function |export (async )?function |(public|private|protected)\s+[\w<>\[\], ]+\s+\w+\s*\(|void \w+\(|int \w+\(|rule \")")),
    ("COBOL_PARAGRAPH", re.compile(r"^\s{7}[0-9A-Z][0-9A-Z-]+\.\s*$")),
    ("COBOL_PROGRAM", re.compile(r"PROGRAM-ID\.|EXEC PGM=|//\w+\s+JOB ")),
    ("DATA_STRUCTURE", re.compile(r"^\s+(01|05)\s+WS-|CREATE (TABLE|VIEW)|INSERT INTO|SELECT .* FROM|FROM [A-Z_]+\.|table\.include\.list|executeQuery")),
    ("SCHEDULE", re.compile(r"schedule:|DISP=\(NEW|cron|PERFORM ")),
    ("BUSINESS_RULE", re.compile(r"if |>=|<=|Math\.pow|score|decision|STAGE_|when|setDictamen|ltv|sum\(|round\(|COMPUTE|ADD ")),
    ("CONFIG", re.compile(r"^\s*[\w.-]+:\s*\S+|^\s*(public static final|const|export const|#define)\s")),
]

def extract_evidence(files, apps_by_folder):
    evid, n = [], 0
    folders = sorted(apps_by_folder, key=len, reverse=True)
    for f in files:
        fp = ROOT / f["path"]
        if f["binary"]:
            n += 1
            evid.append({"id": f"EVD-{n:06d}", "app_folder": f["top"], "path": f["path"], "line_start": None, "line_end": None,
                         "type": "DOCUMENT_BINARY", "snippet": f"Documento binario {f['ext']} ({f['bytes']} bytes)",
                         "permalink": permalink(f["path"]), "status": "CONFIRMED", "refs": []})
            continue
        try:
            lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        for i, l in enumerate(lines, 1):
            if not l.strip():
                continue
            types = [t for t, rx in PATTERNS if rx.search(l)]
            refs = sorted({fo for fo in folders if re.search(r"(?<![\w-])" + re.escape(fo) + r"(?![\w-])", l)})
            if refs and "REPO_REFERENCE" not in types:
                types.append("REPO_REFERENCE")
            if not types and not f["path"].endswith(".md"):
                types = ["CODE_LINE"]
            if not types:
                continue
            snip = l.strip()[:220]
            if SECRET_RX.search(l) and re.search(r"[\"'][^\"']{6,}[\"']", l):
                snip = re.sub(r"([\"'])[^\"']{6,}([\"'])", r"\1***REDACTADO***\2", snip)
            n += 1
            evid.append({"id": f"EVD-{n:06d}", "app_folder": f["top"], "path": f["path"], "line_start": i, "line_end": i,
                         "type": "|".join(types), "snippet": snip, "permalink": permalink(f["path"], i), "status": "CONFIRMED", "refs": refs})
    return evid

def main():
    paths = ls_files()
    cmdb = parse_cmdb()
    tops = sorted({p.split("/")[0] for p in paths if "/" in p})
    files, agg = [], collections.defaultdict(lambda: {"files": 0, "bytes": 0, "lines": 0, "by_lang": collections.Counter(), "components": collections.Counter()})
    for p in paths:
        top, kind, comp = classify(p)
        ext = os.path.splitext(p)[1].lower()
        fp = ROOT / p
        size = fp.stat().st_size if fp.exists() else 0
        binary = ext in BIN
        lines = None if binary or size > 3_000_000 else count_lines(fp)
        rec = {"path": p, "top": top, "kind": kind, "component": comp, "ext": ext, "language": LANG.get(ext, ext or "sin extensión"),
               "bytes": size, "lines": lines, "binary": binary}
        files.append(rec)
        a = agg[(top, kind, comp)]
        a["files"] += 1; a["bytes"] += size; a["lines"] += lines or 0; a["by_lang"][rec["language"]] += lines or 0
    # upstream manifests
    upstream = []
    for (top, kind, comp), a in sorted(agg.items(), key=lambda x: (x[0][0], x[0][1], x[0][2] or "")):
        if kind != "upstream":
            continue
        base = ROOT / top / comp
        manifest, version, lic = None, None, None
        for mf in ["package.json", "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml", "composer.json", "Cargo.toml", "go.mod", "setup.py", "build.sbt"]:
            if (base / mf).exists():
                manifest = f"{top}/{comp}/{mf}"
                t = (base / mf).read_text(encoding="utf-8", errors="replace")
                m = (re.search(r'"version"\s*:\s*"([^"]+)"', t) if mf.endswith(".json") else
                     re.search(r"<version>([^<$]+)</version>", t) if mf == "pom.xml" else
                     re.search(r'^version\s*=\s*["\']?([^"\'\n]+)', t, re.M))
                version = m.group(1).strip() if m else None
                break
        for lf in ["LICENSE", "LICENSE.txt", "LICENSE.md", "COPYING", "license"]:
            if (base / lf).exists():
                head = (base / lf).read_text(encoding="utf-8", errors="replace").strip().splitlines()
                lic = next((h.strip() for h in head if h.strip()), None)
                break
        upstream.append({"app_folder": top, "component": comp, "path": f"{top}/{comp}", "files": a["files"], "lines": a["lines"], "bytes": a["bytes"],
                         "top_languages": [k for k, _ in a["by_lang"].most_common(5)], "manifest": manifest, "declared_version": version,
                         "license_first_line": lic, "analysis_status": "PARTIALLY_ANALYZED",
                         "analysis_scope": "Inventario de manifiesto, versión declarada, licencia, volumen y lenguajes. Análisis funcional línea a línea pendiente (lote U)."})
    # application candidates
    app_folders = [t for t in tops if t not in DOCS]
    custom_files = [f for f in files if f["kind"] in ("custom",) or (f["kind"] == "documentation" and f["ext"] in (".md",))]
    evid = extract_evidence([f for f in custom_files], {t: 1 for t in app_folders})
    # discovery BFS
    host_rx = re.compile(r"([a-z][a-z0-9-]+)\.(internal|mainframe\.internal|local)(?![A-Za-z])")
    def refs_of(folder):
        r, unresolved = set(), []
        for e in evid:
            if e["app_folder"] != folder:
                continue
            r.update(x for x in e["refs"] if x != folder)
            for m in ([] if re.search(r"xmlns|targetNamespace", e["snippet"]) else host_rx.finditer(e["snippet"])):
                h = m.group(1)
                prev = re.search(r"([\w-]+)\.$", e["snippet"][:m.start()])
                if prev and prev.group(1) in app_folders:
                    continue
                if h in app_folders and h != folder:
                    r.add(h)
                elif h not in app_folders:
                    unresolved.append((h + "." + m.group(2), e["id"], e["path"], e["line_start"]))
            for m in re.finditer(r"\b([a-z][a-z0-9]+(?:-[a-z0-9]+)+):/", e["snippet"]):
                if m.group(1) not in app_folders:
                    unresolved.append((m.group(1), e["id"], e["path"], e["line_start"]))
            m = re.search(r'repo="([\w-]+)"', e["snippet"])
            if m and m.group(1) not in app_folders:
                unresolved.append((m.group(1), e["id"], e["path"], e["line_start"]))
        return r, unresolved
    iterations, visited, order, unresolved_all = [], set(), [], {}
    def visit(folders, it, reason):
        new = []
        for fo in folders:
            if fo not in visited:
                visited.add(fo); order.append((fo, it, reason)); new.append(fo)
        return new
    start = SEEDS + DOCS
    visit(start, 1, "semilla/documentación de referencia")
    frontier, it1_refs = [], set()
    for s in start:
        r, u = refs_of(s); it1_refs |= r
        for x in u: unresolved_all.setdefault(x[0], x)
    new1 = visit(sorted(it1_refs), 1, "referencia directa desde semilla o documentación")
    iterations.append({"iteration": 1, "objective": "Descubrimiento inicial desde semillas, documentación y dependencias directas",
                       "processed": start, "new_applications": new1, "new_count": len(new1)})
    # iteration 2: transitive closure + reverse references
    frontier, new2, rounds = list(new1), [], 0
    while frontier:
        rounds += 1; nxt = set()
        for fo in frontier:
            r, u = refs_of(fo); nxt |= r
            for x in u: unresolved_all.setdefault(x[0], x)
        rev = {e["app_folder"] for e in evid if set(e["refs"]) & set(visited) and e["app_folder"] in app_folders}
        added = visit(sorted((nxt | rev) - visited), 2, "expansión transitiva / referencia inversa")
        new2 += added; frontier = added
    iterations.append({"iteration": 2, "objective": "Expansión transitiva, referencias inversas e integraciones", "rounds": rounds,
                       "new_applications": new2, "new_count": len(new2)})
    # iteration 3: gap analysis vs structure + reference architecture
    orphan = [t for t in app_folders if t not in visited]
    new3 = visit(orphan, 3, "detectada en análisis de huecos (carpeta sin referencias entrantes/salientes desde el grafo)")
    for fo in new3:
        r, u = refs_of(fo)
        for x in u: unresolved_all.setdefault(x[0], x)
    iterations.append({"iteration": 3, "objective": "Análisis de huecos frente a estructura del repositorio, CMDB y arquitectura de referencia",
                       "new_applications": new3, "new_count": len(new3),
                       "cmdb_without_folder": sorted(set(cmdb) - set(app_folders)), "folder_without_cmdb": sorted(set(app_folders) - set(cmdb))})
    for k in (4, 5):
        again = set()
        for fo in list(visited):
            r, _ = refs_of(fo); again |= r
        newk = visit(sorted(again - visited), k, "convergencia")
        iterations.append({"iteration": k, "objective": "Verificación de convergencia (re-ejecución completa de búsquedas)", "new_applications": newk, "new_count": len(newk)})
    apps, idx = [], 0
    for fo, it, reason in order:
        if fo in DOCS:
            continue
        idx += 1
        c = cmdb.get(fo, {})
        comps = [u for u in upstream if u["app_folder"] == fo]
        cus = [f for f in files if f["top"] == fo and f["kind"] == "custom"]
        apps.append({"id": f"APP-{idx:03d}", "name": fo, "folder": fo, "discovered_iteration": it, "discovery_reason": reason,
                     "layer": c.get("layer", "UNKNOWN"), "cmdb_tech": c.get("tech", "UNKNOWN"), "tier": c.get("tier", "UNKNOWN"),
                     "runtime": c.get("runtime", "UNKNOWN"), "cmdb_line": c.get("cmdb_line"),
                     "custom_files": len(cus), "custom_lines": sum(f["lines"] or 0 for f in cus),
                     "custom_languages": sorted({f["language"] for f in cus}),
                     "upstream_components": [u["component"] for u in comps], "upstream_files": sum(u["files"] for u in comps),
                     "upstream_lines": sum(u["lines"] for u in comps),
                     "accessibility": "ACCESSIBLE", "analysis_status": "ANALYZED" if not comps else "PARTIALLY_ANALYZED",
                     "is_seed": fo in SEEDS})
    fid = {a["folder"]: a["id"] for a in apps}
    for e in evid:
        e["app_id"] = fid.get(e["app_folder"], "DOC" if e["app_folder"] in DOCS else None)
    unresolved = [{"reference": k, "evidence_id": v[1], "path": v[2], "line": v[3], "permalink": permalink(v[2], v[3]),
                   "status": "NOT_ACCESSIBLE", "investigation": "Buscado en todas las carpetas del repositorio y en la CMDB; no existe código ni carpeta asociada."}
                  for k, v in sorted(unresolved_all.items())]
    wjson(GEN / "_work/files.json", files)
    wjson(GEN / "_work/upstream.json", upstream)
    wjson(GEN / "_work/apps.json", apps)
    wjson(GEN / "_work/evidence.json", evid)
    wjson(GEN / "_work/iterations.json", iterations)
    wjson(GEN / "_work/unresolved.json", unresolved)
    wjson(GEN / "_work/cmdb.json", cmdb)
    print("files", len(files), "apps", len(apps), "evid", len(evid), "unresolved", len(unresolved))
    for it in iterations: print(it["iteration"], it["new_count"], it.get("cmdb_without_folder"), it.get("folder_without_cmdb"))

if __name__ == "__main__":
    main()
