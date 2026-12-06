"""Landscape AS-IS interactivo autocontenido + dashboard de progreso, generado desde los registros."""
import collections, csv
from common import *

LAYERS = ["canales", "comercial-procesos", "middleware", "backend-productos", "pagos-mercados", "control-backoffice", "datos-inteligencia", "transversal-seguridad", "transversal-infra", "UNKNOWN", "EXTERNAL"]

def main():
    apps = rjson(GEN / "_work/apps.json"); deps = rjson(GEN / "_work/dependencies.json"); fnd = rjson(GEN / "_work/findings.json")
    ents = rjson(GEN / "_work/entities.json"); reqs = rjsonl(ASIS / "requirements-master.jsonl"); unres = rjson(GEN / "_work/unresolved.json")
    sevorder = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
    nodes = []
    for a in apps:
        F = [f for f in fnd if f["app_id"] == a["id"]]
        top = next((s for s in sevorder if any(f["severity"] == s for f in F)), "NONE")
        nodes.append({"id": a["name"], "aid": a["id"], "layer": a["layer"], "tech": a["cmdb_tech"], "tier": a["tier"], "runtime": a["runtime"], "status": a["analysis_status"],
                      "sev": top, "nf": len(F), "nr": sum(r["app_id"] == a["id"] for r in reqs), "langs": a["custom_languages"], "ups": a["upstream_components"],
                      "dbs": sorted({e["entity"] for e in ents if e["app_id"] == a["id"]}), "folder": f"{a['id']}-{slug(a['name'])}",
                      "obs": any(f["category"] == "DEP" or "obsolet" in f["title"].lower() for f in F)})
    names = {n["id"] for n in nodes}
    for d in deps:
        for x in (d["source"], d["target"]):
            if x not in names:
                names.add(x); nodes.append({"id": x, "aid": "EXT", "layer": "EXTERNAL", "tech": "UNKNOWN", "tier": "UNKNOWN", "runtime": "UNKNOWN", "status": "NOT_ACCESSIBLE", "sev": "NONE", "nf": 0, "nr": 0, "langs": [], "ups": [], "dbs": [], "folder": None, "obs": False})
    for u in unres:
        if u["reference"] not in names:
            names.add(u["reference"]); nodes.append({"id": u["reference"], "aid": "EXT", "layer": "EXTERNAL", "tech": "UNKNOWN", "tier": "UNKNOWN", "runtime": "UNKNOWN", "status": u["status"], "sev": "NONE", "nf": 0, "nr": 0, "langs": [], "ups": [], "dbs": [], "folder": None, "obs": False, "ref": f"{u['path']}:{u['line']}"})
    edges = [{"s": d["source"], "t": d["target"], "p": d["protocols"], "st": d["status"], "ids": d["integration_ids"][:8]} for d in deps if d["source"] != d["target"]]
    for u in unres:
        src = u["path"].split("/")[0]
        if src in names and not any(e["s"] == src and e["t"] == u["reference"] for e in edges):
            edges.append({"s": src, "t": u["reference"], "p": ["referencia no resuelta"], "st": u["status"], "ids": [u["evidence_id"]]})
    LAYERS.extend(sorted({n["layer"] for n in nodes} - set(LAYERS)))
    SUB = {"core-bancario-cobol": 1, "gestion-hipotecaria-core": 1, "financiacion-consumo-pos": 1, "banca-empresas-instituciones": 1}
    PLATFORM = {"orquestacion-bpm-reglas", "gestion-documental-ecm"}
    for n in nodes:
        n["sub"] = ("Core bancario transaccional y financiación" if n["id"] in SUB else "Medios de pago, gestión de activos y seguros") if n["layer"] == "backend-productos" else ""
        n["platform"] = n["layer"] in ("middleware", "datos-inteligencia") or n["id"] in PLATFORM or n["aid"] == "EXT"
    data = json.dumps({"nodes": nodes, "edges": edges, "layers": LAYERS, "commit": COMMIT}, ensure_ascii=False)
    tpl = (GEN / "as_is_landscape_template.html").read_text(encoding="utf-8")
    html = tpl
    (ASIS / "as-is-landscape.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
    print("landscape nodes", len(nodes), "edges", len(edges))

if __name__ == "__main__":
    main()
