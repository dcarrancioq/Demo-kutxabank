"""Modelo funcional por aplicación para el SDD AS-IS: actores, procesos BPMN (pasos de usuario y de sistema),
entidades y estados, escenarios Gherkin y comportamiento implementado en código, enlazados a los requisitos atómicos."""
import re, html as H, collections, unicodedata
from common import *

SDD_DIR = ROOT / "docs-arquitectura-funcional/sdd"
BPMN_DIR = ROOT / "docs-arquitectura-funcional/bpmn"
HUMAN = re.compile(r"cliente|gestor|usuario|ordenante|mesa\b|prospecto|solicitante|titular|analista|equipo|oficina|empleado|operador|agente|cumplimiento 4-eyes|4-eyes|control financiero|notar|tpp|comercial\b|asesor|tramitador|supervisor humano", re.I)
USER_EL = re.compile(r"Evento Inicio|Tarea de Entrada|Tarea de Usuario", re.I)
STOP = set("para como sobre entre desde hasta cada todo toda todos todas este esta estos estas pero tras ante bajo segun cuando donde sistema motor datos dato gestion proceso procesos entidad mediante tiene debe deben puede cualquier otros otras mismo misma nuevo nueva hacia caso tipo modo base nivel real tiempo function funcion string public return const void with from that this into async await self none true false".split())

def cl(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def toks(s):
    s = unicodedata.normalize("NFKD", re.sub(r"([a-z])([A-Z])", r"\1 \2", s or "")).encode("ascii", "ignore").decode().lower()
    return {w[:6] for w in re.findall(r"[a-z]{4,}", s) if w not in STOP}

def lineof(lines, needle):
    for i, l in enumerate(lines, 1):
        if needle and needle in l: return i
    return 1

def tables(t):
    for tb in re.findall(r"<table.*?</table>", t, re.S):
        rows = re.findall(r"<tr.*?</tr>", tb, re.S)
        if not rows: continue
        yield [cl(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", rows[0], re.S)], [re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S) for r in rows[1:]]

def parse_sdd(folder):
    out = {"meta": {}, "context": [], "actors": [], "regulation": [], "entities": [], "states": [], "scenarios": [], "sources": []}
    for p in sorted(x for x in SDD_DIR.glob("*.html") if x.name == f"{folder}-sdd.html" or x.name.startswith(f"SDD-{folder}")):
        rel = str(p.relative_to(ROOT)); t = p.read_text(encoding="utf-8"); L = t.splitlines(); out["sources"].append(rel)
        for k, v in re.findall(r'<div class="docmeta"><b>(.*?)</b><span>(.*?)</span>', t): out["meta"].setdefault(cl(k), cl(v))
        m = re.search(r"<h2>1\. Contexto.*?</h2>\s*<p>(.*?)</p>", t, re.S)
        if m: out["context"].append((cl(m.group(1)), rel, lineof(L, "1. Contexto")))
        for key, dest in (("Actores", "actors"), ("Normativa", "regulation")):
            m = re.search(rf"<b>{key}:</b>(.*?)</li>", t, re.S)
            if m: out[dest] += [(x.strip(), rel, lineof(L, f"{key}:")) for x in re.split(r",\s*(?![^()]*\))", cl(m.group(1))) if x.strip()]
        m = re.search(r"<b>Entidades:</b>(.*?)</p>", t, re.S)
        if m:
            for name, attrs in re.findall(r"([A-Z][A-Z0-9_]+)\s*\(([^)]*)\)", cl(m.group(1))):
                out["entities"].append({"entity": name, "attributes": [a.strip() for a in attrs.split(",") if a.strip()], "path": rel, "line": lineof(L, name)})
        m = re.search(r"<b>Estados:</b>(.*?)</p>", t, re.S)
        if m:
            txt = cl(m.group(1)); name, _, flow = txt.partition(":") if ":" in txt else ("Ciclo de vida", "", txt)
            out["states"].append({"object": name.strip(), "states": [s.strip() for s in flow.split("->") if s.strip()], "path": rel, "line": lineof(L, "Estados:")})
        for n, (title, body) in enumerate(re.findall(r'<div class="gherkin"><span class="sc">(.*?)</span>(.*?)</div>', t, re.S), 1):
            g = re.findall(r'<span class="kw">(Given|When|Then|And)</span>(.*?)(?=<span class="kw">|$)', body, re.S)
            out["scenarios"].append({"title": cl(title).rstrip(":") + " " + cl(body.split("<span", 1)[0]), "steps": [(k, cl(v)) for k, v in g], "refs": [], "path": rel, "line": lineof(L, cl(title))})
        for bid, title, refs, pre in re.findall(r'<span class="mono idcol">(BDD-\d+)</span><strong>(.*?)</strong><span class="tag-dom">(.*?)</span></div><pre>(.*?)</pre>', t, re.S):
            g = re.findall(r"(Given|When|Then|And)\s+(.*?)(?=\n\s*(?:Given|When|Then|And)\s|$)", H.unescape(pre), re.S)
            out["scenarios"].append({"title": f"{bid} {cl(title)}", "steps": [(k, cl(v)) for k, v in g], "refs": re.findall(r"RF-\d+", refs), "path": rel, "line": lineof(L, bid)})
    return out

def parse_bpmn(folder):
    p = BPMN_DIR / f"{folder}-bpmn.html"
    out = {"processes": [], "steps": [], "evolution": [], "source": None}
    if not p.exists(): return out
    rel = str(p.relative_to(ROOT)); t = p.read_text(encoding="utf-8"); L = t.splitlines(); out["source"] = rel
    for hdr, rows in tables(t):
        cells = [[cl(c) for c in r] for r in rows]
        if hdr[:1] == ["Proceso"]:
            out["processes"] = [dict(zip(["process", "trigger", "volume", "sla", "result"], c)) | {"path": rel, "line": lineof(L, c[0][:30])} for c in cells]
        elif hdr[:1] == ["ID"]:
            for c in cells:
                st = dict(zip(["id", "element", "lane", "description", "data", "exception", "sla"], c))
                st["actor_kind"] = "USUARIO" if HUMAN.search(st["lane"]) and (USER_EL.search(st["element"]) or "Control" in st["element"] or "Usuario" in st["element"]) else "SISTEMA"
                st["path"], st["line"] = rel, lineof(L, f"<b>{st['id']}</b>")
                out["steps"].append(st)
    out["evolution"] = [cl(x) for x in re.findall(r"<li>(.*?)</li>", t.split("3. Evolución", 1)[-1], re.S)] if "3. Evolución" in t else []
    return out

def best(item_toks, cands, minscore=2):
    sc = [(len(item_toks & c["_t"]), c) for c in cands]
    sc = [x for x in sc if x[0] >= minscore]
    return max(sc, key=lambda x: x[0])[1] if sc else None

CALL = re.compile(r"(fetch|axios\.\w+|requests\.\w+|urlopen|Request|http\.\w+|RestTemplate|getForObject|postForObject|EXEC CICS[^.]*|CALL\s+'[^']+')\s*\(?\s*[`'\"]?([^`'\")\s,]*)", re.I)

def code_behaviour(r):
    logic = r["processing_logic"] if r["processing_logic"] not in ("UNKNOWN", None) else ""
    calls = sorted({f"{a} {b}".strip() for a, b in CALL.findall(logic)})[:6]
    rets = [x.strip() for x in re.findall(r"return\s+([^;\n]+)", logic)][:3]
    name = re.sub(r"^(Función|Pantalla|Párrafo COBOL)\s+", "", r["title"])
    return {"req": r["id"], "name": name, "kind": r["type"], "file": r["source_refs"][0]["path"], "line": r["source_refs"][0]["line_start"],
            "permalink": r["source_refs"][0]["permalink"], "inputs": r["inputs"], "logic": logic, "calls": calls, "returns": rets,
            "rules": [x for x in r["business_rules"] if x], "lifecycle": r["lifecycle"], "summary": r["description"]}

def screens(R):
    by = collections.defaultdict(lambda: {"fields": [], "actions": [], "functions": [], "routes": [], "title": None})
    for r in R:
        f = r["source_refs"][0]["path"]
        if r["type"] == "UI" and r["title"].startswith("Pantalla "): by[f]["screen"] = r
        elif r["type"] == "UI" and r["title"].startswith("Título de pantalla"): by[f]["title"] = r["title"].split(":", 1)[1].strip()
        elif r["type"] == "UI" and r["title"].startswith("Acción "):
            lab = r["title"][7:].strip()
            if re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3}", lab) and not re.search(r"[{}();/*]", lab):
                fn = re.search(r"invoca `([^`]+)`", r["description"]); by[f]["actions"].append((lab, fn.group(1) if fn and fn.group(1) != "UNKNOWN" else None, r["id"]))
        elif r["type"] == "FLD": by[f]["fields"].append((r["title"][6:], re.search(r"tipo=(\w+)", r["description"]).group(1) if "tipo=" in r["description"] else "", r["id"]))
        elif r["type"] == "FR" and r["evidence_source"] == "CODE": by[f]["functions"].append(r)
    routes = {}
    for r in R:
        m = re.match(r"La ruta `([^`]+)` muestra el componente `([^`]+)`", r["description"])
        if m: routes[m.group(2)] = (m.group(1), r["id"])
    out = []
    for f, s in by.items():
        if "screen" not in s: continue
        comp = re.sub(r"^Pantalla\s+", "", s["screen"]["title"])
        out.append({"req": s["screen"]["id"], "component": comp, "file": f, "line": s["screen"]["source_refs"][0]["line_start"], "permalink": s["screen"]["source_refs"][0]["permalink"],
                    "route": routes.get(comp, (None, None))[0], "route_req": routes.get(comp, (None, None))[1], "title": s["title"] or comp, "fields": s["fields"], "actions": s["actions"],
                    "functions": [code_behaviour(x) for x in s["functions"]], "lifecycle": s["screen"]["lifecycle"], "summary": s["screen"]["description"]})
    return out

def build(app, R, I):
    fo = app["folder"]; sdd = parse_sdd(fo); bp = parse_bpmn(fo)
    rfs = [r for r in R if r["type"] == "FR" and r["evidence_source"] == "DOCUMENTATION_SDD"]
    for r in rfs: r["_t"] = toks(r["title"] + " " + r["description"])
    links = collections.defaultdict(lambda: {"user_steps": [], "system_steps": [], "scenarios": [], "code": [], "screens": []})
    for st in bp["steps"]:
        st["_t"] = toks(st["description"] + " " + st["data"]); b = best(st["_t"], rfs)
        st["linked_req"] = b["id"] if b else None
        if b: links[b["id"]]["user_steps" if st["actor_kind"] == "USUARIO" else "system_steps"].append(st["id"])
    for n, sc in enumerate(sdd["scenarios"], 1):
        sc["id"] = f"AC-{app['id'][4:]}-{n:02d}"
        ref = [r for r in rfs if any(f"[Doc {x}" in r["title"] or f"[Doc {x} " in r["title"] for x in sc["refs"])]
        b = ref[0] if ref else best(toks(sc["title"] + " " + " ".join(v for _, v in sc["steps"])), rfs)
        sc["linked_req"] = b["id"] if b else None
        if b: links[b["id"]]["scenarios"].append(sc["id"])
    code = [code_behaviour(r) for r in R if r["evidence_source"] == "CODE" and r["type"] in ("FR", "BR", "BAT")
            and not re.match(r"Función (OutboundDependency|InboundConsumer)$", r["title"])]
    scr = screens(R)
    for c in code:
        b = best(toks(c["name"] + " " + c["summary"] + " " + " ".join(c["rules"])), rfs); c["linked_req"] = b["id"] if b else None
        if b: links[b["id"]]["code"].append(c["req"])
    for s in scr:
        b = best(toks(s["title"] + " " + s["component"] + " " + " ".join(f[0] for f in s["fields"]) + " " + " ".join(a[0] for a in s["actions"])), rfs, 1)
        s["linked_req"] = b["id"] if b else None
        if b: links[b["id"]]["screens"].append(s["req"])
    for r in rfs: r.pop("_t", None)
    for st in bp["steps"]: st.pop("_t", None)
    out_i = [i for i in I if i["source_id"] == app["id"] and i["mechanism"].startswith("Descriptor") and i["declared_in"] == fo]
    in_i = [i for i in I if i["target_id"] == app["id"] and i["mechanism"].startswith("Descriptor") and i["declared_in"] == fo]
    other = [i for i in I if not i["mechanism"].startswith(("Descriptor", "Registro CMDB"))]
    actors = []
    seen = set()
    for a, p, l in sdd["actors"]:
        if a in seen: continue
        seen.add(a); at = toks(a)
        steps = [s for s in bp["steps"] if at & toks(s["lane"])]
        cons = [i for i in in_i + out_i if at & toks(i["source"] + " " + i["target"])]
        kind = "Humano" if HUMAN.search(a) or re.search(r"notar|gestor[ií]a|regulador|supervisor|sepblac|tpp", a, re.I) else "Sistema"
        actors.append({"actor": a, "kind": kind, "steps": [s["id"] for s in steps], "need": "; ".join(dict.fromkeys(s["description"] for s in steps[:3])) or "; ".join(dict.fromkeys(i["purpose"] for i in cons[:3])), "path": p, "line": l})
    for i in in_i:
        if i["source"] not in seen:
            seen.add(i["source"]); actors.append({"actor": i["source"], "kind": "Sistema consumidor", "steps": [], "need": f"Consume {i['protocol']}: {i['purpose']}", "path": i["evidence_path"], "line": i["evidence_line"]})
    return {"app_id": app["id"], "folder": fo, "sdd": sdd, "bpmn": bp, "actors": actors, "links": links, "code": code, "screens": scr,
            "outbound": out_i, "inbound": in_i, "other_integrations": [i for i in other if app["id"] in (i["source_id"], i["target_id"])]}

def main():
    apps = rjson(GEN / "_work/apps.json"); reqs = rjsonl(ASIS / "requirements-master.jsonl"); ints = rjson(GEN / "_work/integrations.json")
    spec = {a["id"]: build(a, [r for r in reqs if r["app_id"] == a["id"]], ints) for a in apps}
    wjson(GEN / "_work/functional_spec.json", spec)
    tot = collections.Counter()
    for s in spec.values():
        tot["actors"] += len(s["actors"]); tot["steps"] += len(s["bpmn"]["steps"]); tot["scenarios"] += len(s["sdd"]["scenarios"]); tot["screens"] += len(s["screens"])
        tot["code"] += len(s["code"]); tot["entities"] += len(s["sdd"]["entities"])
        tot["linked_steps"] += sum(1 for x in s["bpmn"]["steps"] if x["linked_req"]); tot["linked_sc"] += sum(1 for x in s["sdd"]["scenarios"] if x["linked_req"])
        tot["linked_code"] += sum(1 for x in s["code"] if x["linked_req"])
    print("functional spec", dict(tot))

if __name__ == "__main__":
    main()
