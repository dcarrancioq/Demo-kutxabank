"""TO-BE landscape (interactive, self-contained) and modernization progress page."""
import collections

import tobe_publish as TP
import html_landscape as HL
from tobe_model import DOM, DOMAINS, P, BIAN, BIAN_VERSION, domain_folder
from common import APP_BY_ID, APPS, COMMIT, TOBE, TODAY, esc
from html_common import CSS, page

DETAIL = r"""function detail(id){const n=N[id];if(!n)return;let h;if(n.w){h=`<h3>${esc(n.id)}</h3><p>${esc(n.name)}</p><dl><dt>Tipo</dt><dd>${esc(n.kind)}</dd><dt>Estado</dt><dd>${esc(n.status)}</dd><dt>Dominios relacionados</dt><dd>${(n.apps||[]).map(a=>`<a href="#" data-go="${a}">${a}</a>`).join(', ')}</dd>${n.link?`<dt>Artefactos</dt><dd><a href="${n.link}">Carpeta AS-IS</a></dd>`:''}</dl>`}
else{const o=(OUT[id]||[]).map(e=>`<a href="#" data-go="${e.t}">${esc(e.t)}</a> <span class="pill">${esc(e.type)} ×${e.n}</span>`).join('<br>'),i=(IN[id]||[]).map(e=>`<a href="#" data-go="${e.s}">${esc(e.s)}</a> <span class="pill">${esc(e.type)} ×${e.n}</span>`).join('<br>');
h=`<h3>${esc(n.id)} ${esc(n.name)}</h3><p class="muted">${esc(n.desc)}</p><dl><dt>Tipo</dt><dd>${esc(n.techkey)}</dd><dt>BIAN Business Area</dt><dd>${esc(n.layer)}</dd><dt>Service Domains BIAN</dt><dd>${n.sds.map(s=>`${esc(s[0])} <span class="pill">${esc(s[1])}</span>`).join('<br>')}</dd>
<dt>Estado</dt><dd>PROPOSED</dd><dt>Requisitos heredados</dt><dd>${n.reqs} propietario · ${n.support} soporte</dd><dt>Tipos de mapping</dt><dd>${esc(n.mtypes)}</dd><dt>Pendientes de aprobación</dt><dd>${n.pending}</dd>
<dt>FR / TR</dt><dd>${n.fr} / ${n.tr}</dd><dt>APIs / eventos / tablas</dt><dd>${n.endpoints} / ${n.events} / ${n.tables}</dd><dt>Aplicaciones AS-IS</dt><dd>${n.asis.map(a=>`<a href="#" data-go="${a}">${a}</a>`).join(', ')}</dd>
<dt>Findings heredados</dt><dd>${esc(n.sevs)}</dd><dt>Salientes</dt><dd>${o||'—'}</dd><dt>Entrantes</dt><dd>${i||'—'}</dd>
<dt>Artefactos</dt><dd><a href="${n.dir}/README.md">README</a> · <a href="${n.dir}/SDD-FUNCIONAL-${n.id}.docx">SDD funcional</a> · <a href="${n.dir}/SDD-TECNICO-${n.id}.docx">SDD técnico</a> · <a href="${n.dir}/ESPEC-INTEGRACION-${n.id}.docx">Integración</a> · <a href="${n.dir}/contracts/openapi.json">OpenAPI</a> · <a href="${n.dir}/inherited-requirements.csv">Heredados</a></dd></dl>`}
dbody.innerHTML=h;detailEl.classList.add('on')}
"""


CARD_JS = r"""function cardLines(a){return [[a.name,'t2'],[a.tech,'t3'],[a.layer,'t3'],[`Req ${a.reqs} · Soporte ${a.support} · APIs ${a.endpoints}`,'t3m'],[`Pend. aprob. ${a.pending} · FR ${a.fr} · TR ${a.tr}`,'t3m']]}
function cardChip(a){return [a.type==='BUSINESS'?'DOMINIO FUNCIONAL':'DOMINIO TRANSVERSAL','rgba(15,23,42,.38)']}"""
TOBE_CSS = (
    "header{background:linear-gradient(115deg,#0b1220 0%,#3b0764 45%,#0f766e 100%)}"
    ".card.dom rect.bg{stroke-width:2.2;filter:drop-shadow(0 4px 6px rgba(15,23,42,.12)) drop-shadow(0 14px 24px rgba(79,70,229,.16))}"
    ".card.dom.CROSS_CUTTING rect.bg{stroke-dasharray:7 3}"
    ".ext.asis rect{fill:#f8fafc;stroke-dasharray:5 3}.ext.asis .e1{fill:#475569}.ext.asis .e2{fill:#64748b}"
    ".edge.SYNC_API{stroke:#4f46e5}.edge.ASYNC_EVENT{stroke:#7c3aed;stroke-dasharray:1 3}.edge.DATA_REFERENCE{stroke:#d97706;stroke-dasharray:4 3}"
    ".edge.ADAPTER{stroke:#059669;stroke-dasharray:6 2}.edge.TRACE{stroke:#94a3b8;stroke-dasharray:2 3}"
)
LEGEND = [["SYNC_API", "API síncrona", "#4f46e5", ""], ["ASYNC_EVENT", "evento", "#7c3aed", "1 3"], ["DATA_REFERENCE", "referencia de datos", "#d97706", "4 3"],
          ["ADAPTER", "adaptador externo", "#059669", "6 2"], ["TRACE", "traza desde AS-IS", "#94a3b8", "2 3"]]


def build():
    s = HL.SCRIPT
    a, b = s.index("function detail(id)"), s.index("const detailEl=")
    s = s[:a] + DETAIL + s[b:]
    s = s.replace("const groups=[['db','Bases de datos'],['mw','Middleware, mensajería y plataforma'],['ext','Sistemas externos y repositorios']];",
                  "const groups=[['asis','Aplicaciones AS-IS de origen (trazabilidad)'],['ext','Sistemas externos y plataforma']];")
    i0 = s.index("function cardLines(a){")
    s = s[:i0] + CARD_JS + s[s.index("\n", s.index("function cardChip(a){")):]
    body = HL.BODY.replace("Buscar aplicación, sistema o tecnología", "Buscar dominio, Service Domain BIAN o aplicación") \
        .replace("<label>Capa bancaria</label>", "<label>BIAN Business Area</label>").replace("<label>Aplicación</label>", "<label>Dominio</label>") \
        .replace("<label>Tecnología</label>", "<label>Tipo de dominio</label>").replace("<label>Tipo de integración (aristas)</label>", "<label>Tipo de relación (aristas)</label>") \
        .replace("<label>Estado de descubrimiento / evidencia</label>", "<label>Mapping predominante</label>") \
        .replace("<label>Severidad mínima de findings</label>", "<label>Severidad mínima de findings heredados</label>") \
        .replace("<label>Obsolescencia / dependencias vulnerables</label>", "<label>Aprobaciones pendientes</label>") \
        .replace('<option value="1">Con findings TEC/SEC de dependencias</option>', '<option value="1">Con requisitos pendientes de aprobación</option>') \
        .replace("<label>Base de datos compartida (FKs cruzadas)</label>", "<label>Datos referenciados por otros dominios</label>") \
        .replace('<option value="1">Con FKs a otras aplicaciones</option><option value="0">Sin FKs cruzadas</option>', '<option value="1">Sí</option><option value="0">No</option>')
    body = body.replace("</style>", TOBE_CSS + "</style>", 1)
    nodes = []
    for d in DOMAINS:
        i = d[0]
        rs = TP.DOM_REQS[i]
        own = [m for m in rs if m["role"] == "OWNER"]
        mt = collections.Counter(m["mapping_type"] for m in own)
        fnd = [f for a in d[5] for f in P.FND[a]]
        fs = collections.Counter(f["severity"] for f in fnd)
        sd0 = d[6][0][0]
        area = BIAN[sd0]["parents"][-1] if d[3] == "BUSINESS" else "Transversal (" + BIAN[sd0]["parents"][-1] + ")"
        dep_out = [x for x in TP.DEPS if x["source_domain"] == i]
        dep_in = [x for x in TP.DEPS if x["target"] == i]
        nodes.append({"id": i, "name": d[2], "layer": area, "type": d[3], "desc": d[4], "tech": f"{d[3]} · {len(d[6])} SD BIAN", "techkey": d[3],
                      "status": "PROPOSED", "evstatus": mt.most_common(1)[0][0] if mt else "—", "reqs": len(own), "support": len(rs) - len(own),
                      "mtypes": ", ".join(f"{k} {v}" for k, v in mt.most_common()), "pending": sum(1 for m in own if m["approval_status"] == "PENDING_APPROVAL"),
                      "fr": len(TP.fr_rows(i)), "tr": len(TP.tr_rows(i)), "endpoints": len(TP.EP[i]), "events": len(TP.EVT[i]),
                      "tables": sum(1 for o in TP.TAB_OWNER.values() if o == i), "asis": d[5], "sds": [[s, al] for s, al, _ in d[6]],
                      "sevs": ", ".join(f"{k} {fs[k]}" for k in P.SEV_ORDER if fs[k]) or "sin findings", "maxsev": next((k for k in P.SEV_ORDER if fs[k]), None),
                      "nf": len(fnd), "crit": fs["CRITICAL"], "high": fs["HIGH"], "med": fs["MEDIUM"], "obs": any(m["approval_status"] == "PENDING_APPROVAL" for m in own),
                      "xfk": sum(1 for t, o in TP.TAB_OWNER.items() if o == i and TP.TAB_CONS.get(t)), "cin": len(dep_in), "cout": len(dep_out), "ints": len(dep_out) + len(dep_in),
                      "externals": [], "top": [], "dir": domain_folder(i).replace(" ", "%20"),
                      "kw": " ".join([s for s, _, _ in d[6]] + [f"{x} {APP_BY_ID[x][2]}" for x in d[5]] + [BIAN[s]["parents"][-1] for s, _, _ in d[6]] + [BIAN[s]["parents"][0] for s, _, _ in d[6] if BIAN[s]["parents"]])})
    trace = collections.Counter((m["as_is_application"], m["target_domain"]) for m in TP.MAP)
    exts = [{"id": a[0], "name": a[2], "kind": "AS-IS application", "group": "asis", "status": "ANALYZED (AS-IS)",
             "apps": sorted({t for (s, t) in trace if s == a[0]}), "evidence": [], "kw": a[5], "link": f"../findings%20as-is_fineract/{HL.app_folder(a[0]).replace(' ', '%20')}/README.md"} for a in APPS]
    ext_ids = sorted({x["target"] for x in TP.DEPS if x["target_kind"] == "EXTERNAL_SYSTEM"})
    exts += [{"id": e, "name": P.EXTS[e]["name"] if e in P.EXTS else e, "kind": "EXTERNAL_SYSTEM", "group": "ext", "status": "REFERENCED",
              "apps": sorted({x["source_domain"] for x in TP.DEPS if x["target"] == e}), "evidence": []} for e in ext_ids]
    edges = []
    for x in TP.DEPS:
        st = x["proposed_styles"]
        typ = "ADAPTER" if x["target_kind"] == "EXTERNAL_SYSTEM" else ("ASYNC_EVENT" if st == ["ASYNC_EVENT"] else ("DATA_REFERENCE" if any("ID_REFERENCE" in z for z in st) and len(st) == 1 else "SYNC_API"))
        edges.append({"s": x["source_domain"], "t": x["target"], "type": typ, "n": x["weight"]})
    edges += [{"s": s, "t": t, "type": "TRACE", "n": n} for (s, t), n in trace.items()]
    cov = TP.P and __import__("json").load(open(TOBE / "modernization-coverage.json"))
    data = {"apps": nodes, "exts": exts, "edges": edges, "view": "tobe", "legend": LEGEND,
            "stats": [["Dominios TO-BE", len(nodes)], ["Requisitos AS-IS mapeados", f"{cov['mapped_requirements']}/{cov['as_is_requirements']}"], ["Sin asignar", cov["unassigned"]],
                      ["Filas de mapping", cov["mapping_rows"]], ["Pendientes de aprobación", cov["pending_approval"]], ["Dependencias", cov["dependencies"]],
                      ["APIs", cov["apis"]], ["Eventos", cov["events"]], ["Referencia", BIAN_VERSION]],
            "footer": f"Propuesta TO-BE (PROPOSED) desde apache/fineract@{COMMIT[:12]} · {TODAY}. Los dominios no equivalen a microservicios. Nombres de Service Domain oficiales BIAN 12.0.0."}
    html = page("Landscape TO-BE — Fineract (inspirado en BIAN)", "Dominios propuestos, alineamiento BIAN, dependencias y trazabilidad desde aplicaciones AS-IS", body, data, s)
    (TOBE / "to-be-landscape.html").write_text(html, encoding="utf-8")


PROGRESS_CSS = """
body{background:#eef2f8}header{background:linear-gradient(115deg,#0b1220 0%,#3b0764 45%,#0f766e 100%);padding:20px 24px}header h1{font-size:22px}header p{color:#c7d2fe}
main{max-width:1320px;margin:0 auto;padding:18px 22px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:18px}
.stat{position:relative;background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:14px 16px 14px 20px;box-shadow:0 10px 26px -18px rgba(15,23,42,.35);overflow:hidden}
.stat:before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--k)}.stat b{font-size:clamp(18px,2vw,26px);letter-spacing:-.02em;white-space:nowrap}.stat span{font-size:12px;color:#64748b}
.grid2{display:grid;grid-template-columns:minmax(300px,1fr) 2fr;gap:16px;align-items:start}
.panel2{background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:16px 18px;box-shadow:0 10px 26px -18px rgba(15,23,42,.35)}
.panel2 h3{margin:0 0 12px;font-size:14px}.bar{display:block;margin:0 0 10px}.bar .lbl{display:flex;justify-content:space-between;font-size:12px;font-weight:600;color:#334155}
.bar .trk{height:9px;border-radius:9px;background:#eef2f7;margin-top:4px;overflow:hidden}.bar .fil{height:100%;border-radius:9px;background:linear-gradient(90deg,#4f46e5,#06b6d4)}
.doms{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}
.dom{display:block;text-decoration:none;color:inherit;background:#fff;border:2px solid var(--c);border-radius:14px;overflow:hidden;transition:transform .15s,box-shadow .15s}
.dom:hover{transform:translateY(-2px);box-shadow:0 14px 28px -16px var(--c)}.dom .hd{background:var(--c);color:#fff;padding:7px 12px;display:flex;justify-content:space-between;font-size:11px;font-weight:800;letter-spacing:.04em}
.dom .bd{padding:10px 12px}.dom .bd b{display:block;font-size:14px;margin-bottom:4px}.dom .bd small{display:block;color:#64748b;font-size:11.5px;line-height:1.4}
.dom .ft{display:flex;gap:6px;flex-wrap:wrap;padding:0 12px 11px}.dom .ft span{font-size:10.5px;font-weight:700;padding:2px 7px;border-radius:9px;background:#eef2ff;color:#3730a3}.dom .ft span.w{background:#fef3c7;color:#92400e}
.dom.CROSS_CUTTING{border-style:dashed}
table{border-radius:12px;overflow:hidden}th{background:#f1f5f9}.wrap{border-radius:12px}h3.sec{margin:22px 0 10px;font-size:15px}
.links{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}.links a{background:#fff;border:1px solid #c7d2fe;border-radius:10px;padding:7px 12px;font-weight:600;text-decoration:none}
@media (max-width:900px){.grid2{grid-template-columns:1fr}}
"""
PAL = ["#4f46e5", "#0891b2", "#7c3aed", "#db2777", "#ea580c", "#16a34a", "#2563eb", "#ca8a04", "#0d9488", "#9333ea", "#dc2626", "#475569"]


def progress():
    cov = __import__("json").load(open(TOBE / "modernization-coverage.json"))
    mx = max(cov["mapping_types_owner"].values())
    mt = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in sorted(cov["mapping_types_owner"].items(), key=lambda x: -x[1]))
    bars = "".join(f"<div class='bar'><div class='lbl'><span>{k}</span><span>{v}</span></div><div class='trk'><div class='fil' style='width:{100 * v / mx:.1f}%'></div></div></div>"
                   for k, v in sorted(cov["mapping_types_owner"].items(), key=lambda x: -x[1]))
    areas = []
    for d in DOMAINS:
        ar = BIAN[d[6][0][0]]["parents"][-1]
        if ar not in areas:
            areas.append(ar)
    cards = []
    for d in DOMAINS:
        own = [m for m in TP.DOM_REQS[d[0]] if m["role"] == "OWNER"]
        pend = sum(1 for m in own if m["approval_status"] == "PENDING_APPROVAL")
        c = PAL[areas.index(BIAN[d[6][0][0]]["parents"][-1]) % len(PAL)]
        cards.append(f"<a class='dom {d[3]}' style='--c:{c}' href='{domain_folder(d[0]).replace(' ', '%20')}/README.md'><div class='hd'><span>{d[0]}</span>"
                     f"<span>{'DOMINIO FUNCIONAL' if d[3] == 'BUSINESS' else 'DOMINIO TRANSVERSAL'}</span></div><div class='bd'><b>{esc(d[2])}</b>"
                     f"<small>{esc(', '.join(s for s, _, _ in d[6]))}</small></div><div class='ft'><span>{len(own)} requisitos</span>"
                     f"<span>{len(d[5])} app{'s' if len(d[5]) != 1 else ''} AS-IS</span>{f'<span class=w>{pend} pend. aprobación</span>' if pend else ''}<span>PROPOSED</span></div></a>")
    dom = "".join(f"<tr><td><a href='{domain_folder(d[0]).replace(' ', '%20')}/README.md'>{d[0]}</a></td><td>{esc(d[2])}</td><td>{d[3]}</td>"
                  f"<td>{sum(1 for m in TP.DOM_REQS[d[0]] if m['role'] == 'OWNER')}</td><td>{esc(', '.join(s for s, _, _ in d[6]))}</td><td>PROPOSED</td></tr>" for d in DOMAINS)
    st = [(cov['domains'], "Dominios"), (f"{cov['mapped_requirements']}/{cov['as_is_requirements']}", "Requisitos mapeados"), (cov['unassigned'], "Sin asignar"),
          (cov['pending_approval'], "Pendientes de aprobación"), (f"{cov['functional_requirements']}/{cov['technical_requirements']}", "FR/TR TO-BE"),
          (cov['retirement_candidates'], "Candidatos a retirada")]
    stats = "".join(f"<div class='stat' style='--k:{PAL[i]}'><b>{v}</b><span>{k}</span></div>" for i, (v, k) in enumerate(st))
    html = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Progreso de modernización — Fineract</title><style>{CSS}{PROGRESS_CSS}</style></head><body>
<header><h1>Progreso de modernización TO-BE — Apache Fineract</h1><p>{BIAN_VERSION} · commit {COMMIT[:12]} · {TODAY}</p></header><main>
<div class="stats">{stats}</div>
<div class="grid2"><div class="panel2"><h3>Tipos de mapping (rol propietario)</h3>{bars}<table>{mt}</table></div>
<div class="panel2"><h3>Dominios propuestos</h3><div class="doms">{''.join(cards)}</div></div></div>
<h3 class="sec">Dominios</h3><div class="wrap"><table><thead><tr><th>ID</th><th>Dominio</th><th>Tipo</th><th>Requisitos</th><th>Service Domains BIAN</th><th>Estado</th></tr></thead><tbody>{dom}</tbody></table></div>
<p class="links"><a href="to-be-landscape.html">Landscape TO-BE</a> <a href="bian-reference.md">Referencia BIAN</a> <a href="architecture-decisions.md">Decisiones</a> <a href="quality-gate.md">Quality gate</a></p></main>
<footer>Fuente: modernization-coverage.json.</footer></body></html>"""
    (TOBE / "modernization-progress.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
    progress()
    print("ok")
