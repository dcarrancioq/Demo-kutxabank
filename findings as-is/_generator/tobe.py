"""Fase 7-12: mapping requisito a requisito AS-IS→TO-BE, requisitos de dominio, integraciones, ownership, SDD DOCX y contratos PROPOSED."""
import re, collections
from docx import Document
from docx.shared import Pt
from common import *
from tobe_model import DOMAINS, APP_DOMAIN, KEYWORD_DOMAIN

DN = {d[0]: d for d in DOMAINS}
def dfolder(did): return TOBE / f"{did}-{DN[did][1]}"

def disposition(r, fnd_req):
    if r["title"].startswith("Propósito declarado"): return "CONTEXT", "Descripción de contexto; se reparte implícitamente en los requisitos atómicos."
    if r["lifecycle"] != "ACTIVE": return "RETIRE_CANDIDATE", "Código muerto/obsoleto o regla deshabilitada en el AS-IS; retirar tras confirmar ausencia de uso."
    if r["id"] in fnd_req or r["type"] == "SEC": return "TRANSFORM", "Comportamiento AS-IS con finding asociado: se preserva la función y se corrige el defecto."
    if r["evidence_source"] == "DOCUMENTATION_SDD": return "PRESERVE_PENDING_VALIDATION", "Requisito documental sin implementación localizada en código propio; validar con negocio/upstream."
    if APP_DOMAIN.get(r["application"]) == "DOM-013" and r["type"] in ("CFG", "INT"): return "PLATFORM_CAPABILITY", "Capacidad técnica de integración; se provee como capacidad de plataforma sin presuponer tecnología."
    return "PRESERVE", "Comportamiento confirmado en código; debe preservarse funcionalmente."

def main():
    reqs = rjsonl(ASIS / "requirements-master.jsonl"); fnd = rjson(GEN / "_work/findings.json"); deps = rjson(GEN / "_work/dependencies.json")
    ints = rjson(GEN / "_work/integrations.json"); ents = rjson(GEN / "_work/entities.json"); apps = rjson(GEN / "_work/apps.json")
    fnd_req = {x: f for f in fnd for x in f["related_requirements"]}
    mapping, tobe_reqs, seq = [], [], collections.Counter()
    for r in reqs:
        prim = APP_DOMAIN.get(r["application"])
        text = (r["title"] + " " + r["description"]).lower()
        doms = [prim] + [d for rx, d in KEYWORD_DOMAIN if re.search(rx, text) and d != prim]
        if r["type"] in ("SEC", "AUTH") and "DOM-012" not in doms and r["application"] not in ("iam-autenticacion-sca",): pass
        doms = list(dict.fromkeys(doms))[:3]
        disp, why = disposition(r, fnd_req)
        dt = re.search(r"\bD\d{2}\b", " ".join(map(str, r.get("business_rules", []))) + " " + (r.get("doc_reference") or ""))
        tids = []
        if disp != "CONTEXT":
            for i, d in enumerate(doms):
                kind = "TR" if r["type"] in ("CFG", "NFR", "SEC") or disp == "PLATFORM_CAPABILITY" else "FR"
                seq[(d, kind)] += 1; tid = f"{d}-{kind}-{seq[(d, kind)]:06d}"; tids.append(tid)
                f = fnd_req.get(r["id"])
                stmt = (f"El dominio {DN[d][2]} debe {'retirar (tras validación)' if disp == 'RETIRE_CANDIDATE' else 'proporcionar'}: {r['description']}" +
                        (f" Corrección obligatoria: {f['recommendation']}" if f and disp == "TRANSFORM" else ""))
                tobe_reqs.append({"id": tid, "domain": d, "kind": kind, "status": "PROPOSED", "role": "PRIMARY" if i == 0 else "SHARED",
                    "statement": stmt, "type": r["type"], "disposition": disp, "rationale": why, "inherited_from": [r["id"]], "source_application": r["application"],
                    "acceptance_criteria": r["acceptance_criteria"] + ([f"El defecto {f['id']} ({f['title']}) no es reproducible."] if f and disp == "TRANSFORM" else []) +
                        (["Equivalencia funcional verificada contra el comportamiento AS-IS referenciado (prueba de caracterización)."] if disp in ("PRESERVE", "TRANSFORM") else []),
                    "business_rules": r["business_rules"], "evidence_ids": r["evidence_ids"], "source_refs": r["source_refs"],
                    "readiness": "READY" if disp in ("PRESERVE", "TRANSFORM", "PLATFORM_CAPABILITY") and r["status"] == "CONFIRMED" else "NEEDS_VALIDATION"})
        mapping.append({"asis_requirement": r["id"], "application": r["application"], "asis_type": r["type"], "disposition": disp, "domains": "; ".join(doms),
                        "primary_domain": prim, "tobe_requirements": "; ".join(tids), "documented_target": dt.group(0) if dt else "", "rationale": why, "status": "PROPOSED",
                        "confidence": "HIGH" if len(doms) == 1 else "MEDIUM"})
    # findings -> requisitos técnicos adicionales por dominio
    for f in fnd:
        if f["severity"] in ("CRITICAL", "HIGH"):
            d = APP_DOMAIN[f["application"]]; seq[(d, "TR")] += 1; tid = f"{d}-TR-{seq[(d, 'TR')]:06d}"
            tobe_reqs.append({"id": tid, "domain": d, "kind": "TR", "status": "PROPOSED", "role": "PRIMARY", "statement": f"Requisito técnico de remediación: {f['recommendation']} (origen {f['id']}: {f['title']}).",
                "type": "SEC", "disposition": "TRANSFORM", "rationale": "Derivado de finding AS-IS de severidad " + f["severity"], "inherited_from": f["related_requirements"], "source_application": f["application"],
                "acceptance_criteria": [f"Verificación automatizada de que {f['title'].lower()} no está presente."], "business_rules": [], "evidence_ids": f["evidence_ids"],
                "source_refs": [{"path": f["path"], "line_start": f["line"], "permalink": f["permalink"]}], "readiness": "READY", "origin_finding": f["id"]})
    # integraciones TO-BE
    tifs, dd = [], collections.defaultdict(lambda: {"count": 0, "protocols": set(), "asis": []})
    for d in deps:
        s, t = APP_DOMAIN.get(d["source"]), APP_DOMAIN.get(d["target"])
        if not s or not t or s == t: continue
        k = dd[(s, t)]; k["count"] += 1; k["protocols"] |= set(d["protocols"]); k["asis"] += d["integration_ids"]
    for n, ((s, t), v) in enumerate(sorted(dd.items()), 1):
        sync = "ASYNC_EVENT" if v["protocols"] & {"Kafka", "CDC (Debezium DB2)"} else "BATCH_FILE" if v["protocols"] & {"MFT", "SFTP-KEY", "MFT/fichero"} else "SYNC_REQUEST"
        tifs.append({"id": f"TIF-{n:04d}", "provider" if sync == "SYNC_REQUEST" else "producer": t if sync == "SYNC_REQUEST" else s, "consumer": s if sync == "SYNC_REQUEST" else t,
                     "source_domain": s, "target_domain": t, "interaction_style": sync, "asis_protocols": sorted(v["protocols"]), "asis_integrations": v["asis"][:30],
                     "asis_dependency_count": v["count"], "status": "PROPOSED", "note": "Estilo de interacción derivado del AS-IS; la tecnología concreta queda abierta (no especificada por el usuario)."})
    owner = []
    for e in sorted({(x["entity"], x["app_id"]) for x in ents}):
        app = next(a for a in apps if a["id"] == e[1]); owner.append({"entity": e[0], "asis_application": app["name"], "owner_domain": APP_DOMAIN[app["name"]], "status": "PROPOSED",
            "rule": "Autoridad única de escritura en el dominio propietario; el resto consume por interfaz o evento."})
    wcsv(TOBE / "domain-inventory.csv", [{"id": d[0], "name": d[2], "folder": f"{d[0]}-{d[1]}", "kind": d[3], "bian_service_domains": "; ".join(d[4]), "purpose": d[5],
        "asis_applications": "; ".join(sorted(a for a, x in APP_DOMAIN.items() if x == d[0])), "requirements": sum(t["domain"] == d[0] for t in tobe_reqs), "status": "PROPOSED"} for d in DOMAINS])
    wcsv(TOBE / "domain-mapping.csv", [{"application": a["name"], "app_id": a["id"], "primary_domain": APP_DOMAIN[a["name"]],
        "all_domains": "; ".join(sorted({d for m in mapping if m["application"] == a["name"] for d in m["domains"].split("; ")})), "status": "PROPOSED"} for a in apps])
    wcsv(TOBE / "as-is-to-to-be-traceability.csv", mapping); wjsonl(TOBE / "requirements-master.jsonl", tobe_reqs)
    wjson(TOBE / "integration-master.json", tifs); wcsv(TOBE / "data-ownership-matrix.csv", owner)
    wjson(TOBE / "domain-dependencies.json", [{"source": x["source_domain"], "target": x["target_domain"], "style": x["interaction_style"], "tif": x["id"]} for x in tifs])
    wcsv(TOBE / "unassigned-requirements.csv", [m for m in mapping if not m["tobe_requirements"] and m["disposition"] != "CONTEXT"],
         ["asis_requirement", "application", "disposition", "rationale"])
    for did, *_ in DOMAINS:
        fo = dfolder(did); fo.mkdir(parents=True, exist_ok=True); T = [t for t in tobe_reqs if t["domain"] == did]
        wjsonl(fo / "requirements.jsonl", [t for t in T if t["kind"] == "FR"]); wjsonl(fo / "technical-requirements.jsonl", [t for t in T if t["kind"] == "TR"])
        wcsv(fo / "inherited-requirements.csv", [m for m in mapping if did in m["domains"].split("; ")])
        wcsv(fo / "traceability.csv", [{"tobe_requirement": t["id"], "asis_requirement": x, "disposition": t["disposition"], "evidence": "; ".join(t["evidence_ids"]), "source": t["source_refs"][0]["permalink"]} for t in T for x in (t["inherited_from"] or [""])])
        wjson(fo / "integrations.json", [x for x in tifs if did in (x["source_domain"], x["target_domain"])])
        wcsv(fo / "data-model.csv", [o for o in owner if o["owner_domain"] == did], ["entity", "asis_application", "owner_domain", "status", "rule"])
        wcsv(fo / "ownership.csv", [{"application": a, "role": "Absorbida (primaria)"} for a, x in APP_DOMAIN.items() if x == did] +
             [{"application": a, "role": "Contribuye requisitos (secundaria)"} for a in sorted({m["application"] for m in mapping if did in m["domains"].split("; ")[1:]})], ["application", "role"])
    wjson(GEN / "_work/tobe_state.json", {"tobe": len(tobe_reqs), "map": len(mapping), "tif": len(tifs)})
    print("tobe reqs", len(tobe_reqs), "mapping", len(mapping), collections.Counter(m["disposition"] for m in mapping), "tifs", len(tifs))

if __name__ == "__main__":
    main()
