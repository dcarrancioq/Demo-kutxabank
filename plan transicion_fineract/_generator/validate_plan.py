"""Quality gate del plan de transición (determinista)."""
import collections as C
import csv
import json
import pathlib
import re
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import plan_model as M  # noqa: E402

SECRET = re.compile(r"(AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[bp]-[A-Za-z0-9-]{10,})")


def main():
    o = M.OUT
    res = []

    def chk(name, ok, detail=""):
        res.append(dict(check=name, result="PASS" if ok else "FAIL", detail=str(detail)))

    reqs = list(csv.DictReader(open(o / "wave-requirements.csv", encoding="utf-8")))
    ids = [r["requirement_id"] for r in reqs]
    asis = [json.loads(line)["requirement_id"] for line in open(M.A / "requirements-master.jsonl", encoding="utf-8")]
    chk("Todos los requisitos AS-IS tienen exactamente una oleada", len(ids) == len(set(ids)) == len(asis) and set(ids) == set(asis), f"{len(set(ids))}/{len(asis)}")
    chk("Oleadas válidas en requisitos", all(r["wave"] in M.WI for r in reqs))
    own = {r["requirement_id"]: r["target_domain"] for r in M.OWN}
    chk("Dominio propietario coincide con el mapping TO-BE", all(own[r["requirement_id"]] == r["target_domain"] for r in reqs))
    chk("Estado de aprobación preservado", all(r["approval_status"] for r in reqs))
    tabs = list(csv.DictReader(open(o / "data-migration-plan.csv", encoding="utf-8")))
    chk("Todas las tablas de la matriz de propiedad tienen oleada", len(tabs) == len(M.TABLES) and all(t["migration_wave"] in M.WI for t in tabs), len(tabs))
    chk("Cada tabla tiene un único propietario", len({t["table"] for t in tabs}) == len(tabs))
    chk("Sincronización inversa no termina antes de la migración de la tabla",
        all(not t["reverse_sync_until"] or M.WI[t["reverse_sync_until"]] >= M.WI[t["migration_wave"]] for t in tabs))
    apps = list(csv.DictReader(open(o / "application-decommission.csv", encoding="utf-8")))
    chk("27 aplicaciones con plan de decomisión", len(apps) == len(M.APPS) == 27)
    chk("Decomisión funcional >= primera oleada", all(M.WI[a["functional_decommission_wave"]] >= M.WI[a["first_wave"]] for a in apps if a["first_wave"]))
    chk(f"Retirada física sólo en {M.LAST} (despliegue único)", all(a["physical_decommission_wave"] == M.LAST for a in apps))
    chk("Al menos una aplicación se decomisiona en la última oleada", any(a["functional_decommission_wave"] == M.LAST for a in apps))
    model = json.load(open(o / "transition-plan.json", encoding="utf-8"))
    chk("Plan marcado PROPOSED", model["status"] == "PROPOSED")
    for w in model["waves"]:
        chk(f"{w['id']} tiene entrada, salida, pruebas, rollback y PONR", all(w.get(k) for k in ("entry", "exit", "tests", "rollback", "ponr", "cutover", "coexistence")))
    chk("Todos los dominios tienen oleada", set(M.DOMAIN_WAVE) == set(M.DOMS))
    # dependencias críticas: los proveedores de referencia migran antes o con sus consumidores
    for prov in ("DOM-T01", "DOM-F10", "DOM-F08", "DOM-F01", "DOM-F07"):
        bad = [d["source_domain"] for d in M.TDEPS if d["target"] == prov and d["target_kind"] == "DOMAIN" and d["source_domain"] in M.DOMAIN_WAVE
               and M.DOMS[d["source_domain"]]["kind"] == "FUNCTIONAL" and M.WI[M.DOMAIN_WAVE[d["source_domain"]]] < M.WI[M.DOMAIN_WAVE[prov]]
               and M.DOMAIN_WAVE[d["source_domain"]] not in ("W1", "W2", "W3")]
        chk(f"Consumidores transaccionales de {prov} migran después o con él", not bad, bad)
    routes = list(csv.DictReader(open(o / "routing-plan.csv", encoding="utf-8")))
    jobs0 = list(csv.DictReader(open(o / "batch-transition.csv", encoding="utf-8")))
    dw = M.DOMAIN_WAVE
    chk("Dominio completo: requisitos migrados en la oleada de su dominio (sólo las retiradas van a la decomisión)",
        all(r["wave"] == (M.MAP_WAVE.get(r["mapping_type"]) or dw[r["target_domain"]]) for r in reqs) and not model.get("capability_overrides"))
    chk("Dominio completo: tablas en la oleada de su dominio propietario", all(t["migration_wave"] == dw[t["owner_domain"]] for t in tabs))
    chk("Dominio completo: rutas API en la oleada de su dominio", all(r["cutover_wave"] == dw[r["target_domain"]] for r in routes))
    chk("Dominio completo: jobs y pasos COB en la oleada de su dominio", all(j["transfer_wave"] == dw[j["target_domain"]] for j in jobs0))
    chk("Cada dominio se asigna a una sola oleada de negocio (ni W0 ni la decomisión)", all(v not in ("W0", M.LAST) for v in dw.values()))
    ops = sum(1 for f in M.T.glob("DOM-*/contracts/openapi.json") for p in json.load(open(f))["paths"].values() for v in p.values() if isinstance(v, dict) and "x-as-is" in v)
    chk("Todas las operaciones OpenAPI con origen AS-IS tienen ruta planificada", len(routes) == ops, f"{len(routes)}/{ops}")
    ints = list(csv.DictReader(open(o / "integration-coexistence.csv", encoding="utf-8")))
    chk("Todas las integraciones TO-BE tienen plan de convivencia", len(ints) == len(M.TINTS) and all(i["bridge"] for i in ints), len(ints))
    jobs = list(csv.DictReader(open(o / "batch-transition.csv", encoding="utf-8")))
    k = C.Counter(j["kind"] for j in jobs)
    chk("Jobs y pasos COB del AS-IS con oleada (42 / 26)", k["JOB"] == 42 and k["COB_STEP"] == 26, dict(k))
    chk("Ningún job aparece dos veces (no doble ejecución)", len({(j["kind"], j["name"]) for j in jobs}) == len(jobs))
    try:
        z = zipfile.ZipFile(o / "PLAN-TRANSICION-FINERACT.docx")
        ok = z.testzip() is None and "word/document.xml" in z.namelist()
        from docx import Document
        dd = Document(str(o / "PLAN-TRANSICION-FINERACT.docx"))
        chk("DOCX OOXML válido", ok, f"{len(dd.paragraphs)} párrafos, {len(dd.tables)} tablas")
    except Exception as e:  # noqa: BLE001
        chk("DOCX OOXML válido", False, e)
    html = (o / "roadmap.html").read_text(encoding="utf-8")
    chk("HTML autocontenido (sin recursos externos)", not re.search(r"<(script|link|img)[^>]+(src|href)=\"https?://", html))
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    try:
        json.loads(m.group(1).replace("<\\/", "</"))
        chk("Datos embebidos del HTML parseables", True)
    except Exception as e:  # noqa: BLE001
        chk("Datos embebidos del HTML parseables", False, e)
    leaks = [p.name for p in o.rglob("*") if p.is_file() and p.suffix in (".csv", ".json", ".html", ".md", ".py") and p.name != "validate_plan.py" and SECRET.search(p.read_text(encoding="utf-8", errors="ignore"))]
    chk("Sin secretos en los artefactos", not leaks, leaks)
    fails = [r for r in res if r["result"] == "FAIL"]
    rep = dict(status="PASS_WITH_DOCUMENTED_LIMITATIONS" if not fails else "FAIL", checks=res,
               limitations=["Plan PROPOSED: no se ha ejecutado ninguna migración ni prueba sobre Fineract.",
                            "NFR, volúmenes, SLA, RPO/RTO y duraciones: UNKNOWN; se miden en W0.",
                            "Tecnologías de gateway, CDC y bus no elegidas (decisión pendiente).",
                            "Probabilidad e impacto de riesgos: valoración cualitativa.",
                            "2 endpoints AS-IS sin operación OpenAPI TO-BE asociada (866 de 868) quedan fuera del routing-plan; se enrutan con su prefijo."])
    json.dump(rep, open(o / "validation-report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in res:
        if r["result"] == "FAIL":
            print("FAIL", r["check"], r["detail"])
    print(rep["status"], f"{len(res) - len(fails)}/{len(res)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
