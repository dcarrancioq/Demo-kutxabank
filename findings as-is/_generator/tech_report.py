"""Informe de análisis tecnológico y de seguridad por aplicación (HTML autocontenido, estilo corporativo).

Se genera desde los registros estructurados del assessment AS-IS y desde la trazabilidad TO-BE
(dominios to-be/as-is-to-to-be-traceability.csv); por eso se ejecuta después de tobe.py.
"""
import collections, csv, json, math, re
from common import *

SEV = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
SEV_ES = {"CRITICAL": "Crítica", "HIGH": "Alta", "MEDIUM": "Media", "LOW": "Baja", "INFO": "Info"}
SEV_PILL = {"CRITICAL": "crit", "HIGH": "alta", "MEDIUM": "media", "LOW": "baja", "INFO": "info"}
CAT_ES = {"SEC": "Seguridad", "COD": "Calidad de código", "ARQ": "Arquitectura", "INT": "Integración", "DEP": "Dependencias"}
TYPE_ES = {"FR": "Funcional", "BR": "Regla de negocio", "INT": "Integración", "CFG": "Configuración", "SEC": "Seguridad", "UI": "Interfaz",
           "NFR": "No funcional", "FLD": "Campo", "DATA": "Datos", "BAT": "Batch"}
SRC_ES = {"CODE": "Código propio", "DOCUMENTATION_SDD": "SDD documental", "DOCUMENTATION_README": "README"}
DISP_ES = {"PRESERVE": "Conservar", "TRANSFORM": "Transformar", "PRESERVE_PENDING_VALIDATION": "Validar antes de migrar",
           "PLATFORM_CAPABILITY": "Sustituir por capacidad de plataforma", "RETIRE_CANDIDATE": "Retirar (candidato)", "CONTEXT": "Contexto"}
DISP_COL = {"PRESERVE": "#26890D", "TRANSFORM": "#86BC25", "PRESERVE_PENDING_VALIDATION": "#53565A", "PLATFORM_CAPABILITY": "#000",
            "RETIRE_CANDIDATE": "#D0D0CE", "CONTEXT": "#BBBCBC"}
SENSITIVE = re.compile(r"PAN|DNI|contrase|password|secret|secreto|token|JWT|MD5|PII|personal|cifrad|encrypt|tarjeta|log\b|console\.log|enmascar|TLS|pinning|eIDAS|ssl", re.I)
DB_PROTO = re.compile(r"DB2|JDBC|SQL|CDC|Debezium|bucket|storage", re.I)

CSS = """*{box-sizing:border-box}body{margin:0;font-family:"Open Sans",Verdana,Arial,sans-serif;color:#000;background:#fff;font-size:14px;line-height:1.45}
header{background:#000;color:#fff;padding:22px 40px 18px}header .logo{font-size:28px;font-weight:700;letter-spacing:-.5px}header .logo span{color:#86BC25}
header h1{margin:6px 0 2px;font-size:22px;font-weight:600}header p{margin:0;color:#ccc;font-size:12.5px}header p a{color:#86BC25}
nav{position:sticky;top:0;z-index:20;background:#000;border-top:1px solid #333;padding:0 32px;display:flex;flex-wrap:wrap}
nav a{color:#fff;text-decoration:none;padding:10px 12px;font-size:13px;border-bottom:3px solid transparent}nav a:hover,nav a.on{border-bottom-color:#86BC25;color:#86BC25}
main{padding:10px 40px 60px;max-width:1500px;margin:0 auto}section{padding-top:18px;scroll-margin-top:50px}
h2{font-size:21px;border-left:6px solid #86BC25;padding-left:10px;margin:26px 0 12px}h3{font-size:16px;margin:20px 0 8px}h4{margin:0 0 6px;font-size:14px}
a{color:#26890D}.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(165px,1fr));gap:12px;margin:12px 0}
.kpi{border:1px solid #D0D0CE;border-top:4px solid #86BC25;padding:12px 14px}.kpi b{display:block;font-size:28px;font-weight:700}.kpi span{font-size:12px;color:#53565A}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
@media(max-width:1000px){.grid2,.grid3{grid-template-columns:1fr}}
.card{border:1px solid #D0D0CE;padding:12px 14px;background:#fff}.card ul{margin:4px 0 0 18px;padding:0}
.chart{width:100%;max-width:620px}.chart .lbl{font-size:12px;fill:#000}.chart .val{font-size:12px;fill:#53565A;font-weight:600}
.donutwrap{display:flex;gap:16px;align-items:center;flex-wrap:wrap}.donut{width:200px}.dn{font-size:30px;font-weight:700}.dl{font-size:11px;fill:#53565A}
.leg{font-size:13px;margin:4px 0}.leg span{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px}
table.t{border-collapse:collapse;width:100%;margin:8px 0 14px;font-size:12.5px}table.t th{background:#000;color:#fff;text-align:left;padding:7px 8px;position:sticky;top:42px;z-index:2;font-weight:600}
.scroll table.t th{top:0}table.t td{border-bottom:1px solid #E6E6E6;padding:6px 8px;vertical-align:top}table.t tr:nth-child(even) td{background:#F7F7F7}
table.small{font-size:12px}.scroll{overflow:auto;max-height:620px;border:1px solid #E6E6E6}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;font-size:11.5px;font-weight:600;background:#E6E6E6;white-space:nowrap}
.pill.crit{background:#DA291C;color:#fff}.pill.alta{background:#000;color:#fff}.pill.media{background:#86BC25;color:#000}.pill.baja{background:#E6E6E6;color:#000}.pill.info{background:#fff;border:1px solid #BBB}
.pill.ok{background:#26890D;color:#fff}.pill.inf{background:#86BC25}.pill.unk{background:#E6E6E6}.pill.dis{background:#fff;border:1px dashed #000}
code{font-family:Consolas,monospace;font-size:11.5px;background:#F2F2F2;padding:1px 4px;word-break:break-word}
.filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0;padding:10px;background:#F2F2F2}
.filters select,.filters input:not([type=checkbox]){padding:6px 8px;border:1px solid #BBB;font-size:13px;background:#fff}.filters input:not([type=checkbox]){min-width:260px}.filters label{font-size:13px;margin-right:6px}
.count{font-size:12.5px;color:#53565A;margin-left:auto}
tr.art{cursor:pointer}tr.art:hover td{background:#EEF6E0!important}tr.det td{background:#FBFDF7!important;border-left:4px solid #86BC25}
.det dl{display:grid;grid-template-columns:170px 1fr;gap:4px 12px;margin:4px 0}.det dt{font-weight:700}.det dd{margin:0}
.note{background:#F2F2F2;border-left:4px solid #000;padding:10px 14px;margin:10px 0;font-size:13px}.warn{border-left-color:#86BC25}
.inf{color:#26890D;font-weight:600}
#graph{width:100%;border:1px solid #D0D0CE;background:#fff}#graph .n rect{stroke:#000;stroke-width:1}#graph text{font-size:11px;pointer-events:none}
#graph .e{fill:none;stroke-width:1.4;opacity:.6}#graph .e.SYNC{stroke:#000}#graph .e.ASYNC{stroke:#26890D}#graph .e.BATCH{stroke:#9A9A9A;stroke-dasharray:6 3}#graph .e.UNKNOWN{stroke:#75787B;stroke-dasharray:2 3}
#graph .e.off{stroke:#DA291C;stroke-dasharray:4 4}#graph .dim{opacity:.08}#graph .hl{opacity:1;stroke-width:2.6}#graph .n{cursor:pointer}
.gside{border:1px solid #D0D0CE;padding:12px;font-size:13px;min-height:200px;max-height:620px;overflow:auto}.gwrap{display:grid;grid-template-columns:1fr 320px;gap:12px}
@media(max-width:1100px){.gwrap{grid-template-columns:1fr}}
.flow{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:8px 0}.flow div{background:#000;color:#fff;padding:8px 10px;font-size:12.5px;font-weight:600}.flow div.g{background:#86BC25;color:#000}.flow i{font-style:normal;font-weight:700;color:#86BC25}
details.ent{border:1px solid #D0D0CE;margin:6px 0;padding:6px 10px}details.ent summary{cursor:pointer}
.docs{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.docs a{border:1px solid #000;padding:6px 10px;text-decoration:none;color:#000;font-size:13px}.docs a:hover{background:#86BC25}
footer{background:#000;color:#aaa;padding:16px 40px;font-size:12px}footer a{color:#86BC25}
@media print{nav,.filters{display:none}table.t th{position:static}}"""

JS = r"""
const D=JSON.parse(document.getElementById('data').textContent);
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
function esc(s){return String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
// filtros genéricos de tabla
$$('.filters[data-t]').forEach(fb=>{const tb=document.getElementById(fb.dataset.t),cnt=fb.querySelector('.count');
 const run=()=>{const q=(fb.querySelector('input.q')||{}).value?.toLowerCase()||'';const sel=[...fb.querySelectorAll('select')];let n=0,tot=0;
  tb.querySelectorAll('tr.r').forEach(tr=>{tot++;const ok=sel.every(s=>!s.value||tr.dataset[s.dataset.k]==s.value)&&(!q||tr.textContent.toLowerCase().includes(q)||(tr.dataset.x||'').toLowerCase().includes(q));
   tr.style.display=ok?'':'none';const d=tr.nextElementSibling;if(d&&d.classList.contains('det')&&!ok)d.style.display='none';if(ok)n++});
  if(cnt)cnt.textContent=n+' de '+tot+' '+(fb.dataset.u||'filas')};
 fb.querySelectorAll('select,input').forEach(e=>e.addEventListener('input',run));run()});
// fichas desplegables
document.addEventListener('click',ev=>{const tr=ev.target.closest('tr.art');if(!tr||ev.target.closest('a'))return;const d=tr.nextElementSibling;if(d&&d.classList.contains('det'))d.style.display=d.style.display=='none'?'':'none'});
// grafo de dependencias
const NS='http://www.w3.org/2000/svg',svg=$('#graph'),P={};D.nodes.forEach(n=>P[n.id]=n);
function mk(t,a){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e}
const gE=mk('g',{}),gN=mk('g',{});svg.append(gE,gN);const NW=210,NH=30;
D.edges.forEach(ed=>{const s=P[ed.s],d=P[ed.d];let a=[s.x+NW,s.y+NH/2],b=[d.x,d.y+NH/2];if(d.x<s.x){a=[s.x,s.y+NH/2];b=[d.x+NW,d.y+NH/2]}
 const off=(ed.k%5-2)*3;const mx=(a[0]+b[0])/2;const p=mk('path',{d:`M${a[0]} ${a[1]+off} C${mx} ${a[1]+off} ${mx} ${b[1]+off} ${b[0]} ${b[1]+off}`,class:'e '+ed.m+(ed.off?' off':''),'marker-end':'url(#ar)'});
 p.dataset.s=ed.s;p.dataset.d=ed.d;p.dataset.m=ed.m;const t=mk('title',{});t.textContent=ed.label;p.append(t);gE.append(p)});
const FILL={app:'#86BC25',peer:'#000',ext:'#fff'};
D.nodes.forEach(n=>{const g=mk('g',{class:'n'});g.dataset.id=n.id;g.append(mk('rect',{x:n.x,y:n.y,width:NW,height:NH,rx:3,fill:FILL[n.t],'stroke-dasharray':n.t=='ext'?'4 3':''}));
 const t=mk('text',{x:n.x+NW/2,y:n.y+19,'text-anchor':'middle',fill:n.t=='peer'?'#fff':'#000','font-weight':'700'});t.textContent=n.id.length>30?n.id.slice(0,29)+'…':n.id;g.append(t);
 g.addEventListener('click',()=>sel(n.id));gN.append(g)});
function vis(){const on={};$$('#gfil input').forEach(c=>on[c.dataset.m]=c.checked);$$('#graph .e').forEach(p=>p.style.display=on[p.dataset.m]?'':'none')}
$$('#gfil input').forEach(c=>c.addEventListener('change',vis));
function sel(id){$('#gsel').value=id;const con=new Set([id]);
 $$('#graph .e').forEach(p=>{const on=p.dataset.s==id||p.dataset.d==id;p.classList.toggle('hl',on);p.classList.toggle('dim',!on);if(on){con.add(p.dataset.s);con.add(p.dataset.d)}});
 $$('#graph .n').forEach(g=>g.classList.toggle('dim',!con.has(g.dataset.id)));
 const n=P[id],li=arr=>arr.length?'<ul>'+arr.map(i=>`<li><b>${esc(i.id)}</b> ${esc(i.s)} → ${esc(i.d)} · ${esc(i.p)} · ${esc(i.m)} · ${esc(i.st)}<br><a href="${i.url}">${esc(i.ev)}</a></li>`).join('')+'</ul>':'<p>-</p>';
 const own=id==D.app,out=D.ints.filter(i=>own?i.s==D.app:(i.s==D.app&&i.d==id)),inn=D.ints.filter(i=>own?i.d==D.app:(i.d==D.app&&i.s==id));
 $('#ginfo').innerHTML=`<h4>${esc(id)}</h4><p>${esc(n.info||'')}</p>${n.link?`<p><a href="${n.link}">Informe de la aplicación</a></p>`:''}<p><b>${own?'Salientes':'Recibe de '+esc(D.app)}</b> (${out.length})</p>${li(out)}<p><b>${own?'Entrantes':'Envía a '+esc(D.app)}</b> (${inn.length})</p>${li(inn)}`}
$('#gsel').innerHTML='<option value="">— seleccione nodo —</option>'+D.nodes.map(n=>`<option>${esc(n.id)}</option>`).join('');
$('#gsel').addEventListener('change',ev=>{if(ev.target.value)sel(ev.target.value);else reset()});
function reset(){$$('#graph .dim,#graph .hl').forEach(x=>x.classList.remove('dim','hl'));$('#ginfo').innerHTML='Pulse un nodo para ver sus integraciones con la aplicación y la evidencia de cada una.'}
$('#greset').addEventListener('click',()=>{$('#gsel').value='';$$('#gfil input').forEach(c=>c.checked=true);vis();reset()});vis();reset();
// nav activo
const secs=$$('section[id]');window.addEventListener('scroll',()=>{let cur='';secs.forEach(s=>{if(s.getBoundingClientRect().top<90)cur=s.id});$$('nav a').forEach(a=>a.classList.toggle('on',a.getAttribute('href')=='#'+cur))});
"""

def e(s):
    return esc("" if s is None else str(s))

def fmt(n):
    return f"{n:,}".replace(",", ".")

def pct(a, b):
    return f"{round(100 * a / b)} %" if b else "0 %"

def hbar(items, colors=None, default="#86BC25"):
    items = [(k, v) for k, v in items if v]
    if not items:
        return "<p>Sin datos observados.</p>"
    mx = max(v for _, v in items); h = 24 * len(items) + 10
    out = [f'<svg viewBox="0 0 520 {h}" class="chart" role="img">']
    for i, (k, v) in enumerate(items):
        y = 8 + 24 * i; w = max(2, 290 * v / mx); c = (colors or {}).get(k, default)
        out.append(f'<text x="162" y="{y + 13}" class="lbl" text-anchor="end">{e(str(k)[:26])}</text><rect x="170" y="{y}" width="{w:.1f}" height="16" fill="{c}" rx="2"><title>{e(k)}: {v}</title></rect><text x="{170 + w + 6:.1f}" y="{y + 13}" class="val">{fmt(v)}</text>')
    return "".join(out) + "</svg>"

def donut(parts, total_label):
    parts = [(k, v, c) for k, v, c in parts if v]; tot = sum(v for _, v, _ in parts) or 1
    out = ['<div class="donutwrap"><svg viewBox="0 0 220 220" class="donut" role="img">']; a0 = -math.pi / 2
    for k, v, c in parts:
        a1 = a0 + 2 * math.pi * v / tot - (1e-4 if v == tot else 0)
        x0, y0, x1, y1 = 110 + 80 * math.cos(a0), 110 + 80 * math.sin(a0), 110 + 80 * math.cos(a1), 110 + 80 * math.sin(a1)
        out.append(f'<path d="M{x0:.2f} {y0:.2f} A80 80 0 {1 if a1 - a0 > math.pi else 0} 1 {x1:.2f} {y1:.2f}" fill="none" stroke="{c}" stroke-width="34"><title>{e(k)}: {v}</title></path>'); a0 = a1
    out.append(f'<text x="110" y="116" text-anchor="middle" class="dn">{fmt(sum(v for _, v, _ in parts))}</text><text x="110" y="136" text-anchor="middle" class="dl">{e(total_label)}</text></svg><div>')
    out += [f'<div class="leg"><span style="background:{c};border:1px solid #BBB"></span>{e(k)} <b>{fmt(v)}</b> ({pct(v, tot)})</div>' for k, v, c in parts]
    return "".join(out) + "</div></div>"

def table(headers, rows, tid=None, small=True, scroll=True):
    h = f'<table class="t{" small" if small else ""}"{f" id={chr(34)}{tid}{chr(34)}" if tid else ""}><thead><tr>' + "".join(f"<th>{x}</th>" for x in headers) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    return f'<div class="scroll">{h}</div>' if scroll else h

def filters(tid, selects, unit, search="Buscar…"):
    s = "".join(f'<select data-k="{k}"><option value="">{e(lbl)} (todos)</option>' + "".join(f'<option value="{e(v)}">{e(t)}</option>' for v, t in opts) + "</select>" for k, lbl, opts in selects)
    return f'<div class="filters" data-t="{tid}" data-u="{unit}">{s}<input class="q" placeholder="{e(search)}"><span class="count"></span></div>'

def opts(values, label=None):
    return [(v, (label or {}).get(v, v)) for v in sorted({v for v in values if v not in (None, "")})]

def sevpill(s):
    return f'<span class="pill {SEV_PILL.get(s, "")}">{SEV_ES.get(s, s)}</span>'

def stpill(s):
    return f'<span class="pill {dict(CONFIRMED="ok", INFERRED="inf", UNKNOWN="unk", CONFIRMED_DISABLED="dis", CONFLICTING="alta").get(s, "")}">{e(s)}</span>'

COMMENT = re.compile(r"^\s*(#|//|/\*|\*|--|<!--|\*>|REM\b)")
DECISION = {
    "py": r"\b(if|elif|for|while|except|and|or)\b", "c": r"\b(if|for|while|case|catch)\b|&&|\|\|",
    "cobol": r"\b(IF|WHEN|UNTIL|VARYING)\b", "sql": r"\b(CASE|WHEN|WHERE|JOIN)\b",
}
FUNC = {"py": r"^\s*def\s+\w+", "c": r"^\s*(?:export\s+)?(?:async\s+)?function\b|^\s*(?:public|private|protected)\s[\w<>\[\], ]+\s\w+\s*\(|^\s*(?:static\s+)?(?:void|int|double|char|bool)\s+\w+\s*\(|=>\s*\{|^\s*@(?:Get|Post|Put|Delete|Request)Mapping",
        "cobol": r"^\s{0,7}[A-Z0-9-]+\.\s*$", "sql": r"^\s*(CREATE|SELECT|INSERT|UPDATE|DELETE|MERGE)\b"}
LANGFAM = {"Python": "py", "TypeScript": "c", "JavaScript": "c", "Java": "c", "C": "c", "Go": "c", "COBOL": "cobol", "SQL": "sql", "JCL": "cobol"}

def metrics(path, lang):
    try:
        txt = (ROOT / path).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    lines = txt.splitlines(); code = [l for l in lines if l.strip() and not COMMENT.match(l)]
    com = sum(1 for l in lines if l.strip() and COMMENT.match(l)); fam = LANGFAM.get(lang)
    lit = re.findall(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', "\n".join(code))
    m = {"lines": len(lines), "code": len(code), "comments": com, "literals": len(lit), "distinct": len(set(lit)), "funcs": "-", "decisions": "-", "nest": "-", "cc": "-", "level": "Declarativo"}
    if fam:
        dec = sum(len(re.findall(DECISION[fam], l)) for l in code); funcs = sum(1 for l in code if re.search(FUNC[fam], l))
        if fam == "c":
            depth = mx = 0
            for l in code:
                s = re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'', "", l)
                for ch in s:
                    if ch == "{": depth += 1; mx = max(mx, depth)
                    elif ch == "}": depth = max(0, depth - 1)
            nest = max(0, mx - 1)
        elif fam == "py":
            ind = [len(l) - len(l.lstrip()) for l in code]; nest = max(ind) // 4 if ind else 0
        else:
            nest = "-"
        cc = 1 + dec
        m.update(funcs=funcs, decisions=dec, nest=nest, cc=cc, level="Alta" if cc > 30 or len(code) > 300 else "Media" if cc > 10 or len(code) > 100 else "Baja")
    return m

def main():
    apps = rjson(GEN / "_work/apps.json"); files = rjson(GEN / "_work/files.json"); ups = rjson(GEN / "_work/upstream.json")
    reqs = rjsonl(ASIS / "requirements-master.jsonl"); fnd = rjson(GEN / "_work/findings.json"); ints = rjson(GEN / "_work/integrations.json")
    deps = rjson(GEN / "_work/dependencies.json"); evid = rjson(GEN / "_work/evidence.json"); ents = rjson(GEN / "_work/entities.json")
    jobs = rjson(GEN / "_work/jobs.json"); scr = rjson(GEN / "_work/screens.json"); unres = rjson(GEN / "_work/unresolved.json")
    trace = {r["asis_requirement"]: r for r in csv.DictReader(open(TOBE / "as-is-to-to-be-traceability.csv", encoding="utf-8"))}
    doms = {d["id"]: d for d in csv.DictReader(open(TOBE / "domain-inventory.csv", encoding="utf-8"))}
    byname = {a["name"]: a for a in apps}
    files_by = collections.defaultdict(list)
    for f in files:
        files_by[f["top"]].append(f)
    for a in apps:
        html = build(a, apps, byname, files_by[a["folder"]], [u for u in ups if u["app_folder"] == a["folder"]],
                     [r for r in reqs if r["app_id"] == a["id"]], [f for f in fnd if f["app_id"] == a["id"]],
                     [i for i in ints if a["id"] in (i["source_id"], i["target_id"])], [d for d in deps if a["id"] in (d["source_id"], d["target_id"])],
                     [x for x in evid if x.get("app_id") == a["id"]], [x for x in ents if x["app_id"] == a["id"]], [x for x in jobs if x["app_id"] == a["id"]],
                     [x for x in scr if x["app_id"] == a["id"]], [u for u in unres if u["path"].split("/")[0] == a["folder"]], trace, doms)
        (app_folder(a) / "tech-security-report.html").write_text(html, encoding="utf-8")
    print("informes", len(apps))

def build(a, apps, byname, F_all, U, R, F, I, DEP, E, ENT, JOB, SCR, UNR, trace, doms):
    aid, name, folder = a["id"], a["name"], app_folder(a).name
    d = app_folder(a); chk = list(csv.DictReader(open(d / "technology-checklist.csv", encoding="utf-8")))
    comps = list(csv.DictReader(open(d / "components.csv", encoding="utf-8")))
    custom = [f for f in F_all if f["kind"] == "custom"]; upf = [f for f in F_all if f["kind"] == "upstream"]
    sev = collections.Counter(f["severity"] for f in F); rtype = collections.Counter(r["type"] for r in R); rsrc = collections.Counter(r["evidence_source"] for r in R)
    cst = collections.Counter(x["status"] for x in chk); T = [trace[r["id"]] for r in R if r["id"] in trace]; disp = collections.Counter(t["disposition"] for t in T)
    outI = [i for i in I if i["source_id"] == aid]; inI = [i for i in I if i["target_id"] == aid]
    BR = [r for r in R if r["type"] == "BR"]; purpose = next((r["description"] for r in R if r["title"].startswith("Propósito declarado")), "UNKNOWN")
    reqs_by_file = collections.defaultdict(list)
    for r in R:
        for s in r["source_refs"]:
            reqs_by_file[s["path"]].append(r)
    f_by_file = collections.defaultdict(list)
    for f in F:
        f_by_file[f["path"]].append(f)
    e_by_file = collections.Counter(x["path"] for x in E)
    M = {f["path"]: metrics(f["path"], f["language"]) for f in custom}
    cl = sum(f["lines"] for f in custom); ul = sum(u["lines"] for u in U)
    tr_dom = lambda r: trace.get(r["id"], {}).get("primary_domain", "")
    dname = lambda x: f"{x} {doms[x]['name']}" if x in doms else x
    crit = [f for f in F if f["severity"] in ("CRITICAL", "HIGH")]

    # ---------- Resumen
    kp = [(fmt(len(F_all)), f"ficheros en la carpeta <code>{e(a['folder'])}/</code>"),
          (fmt(len(custom)), f"ficheros propios analizados línea a línea · {fmt(cl)} líneas"),
          (pct(len(custom), len(custom)), f"del código propio con requisitos trazados ({len(custom)}/{len(custom)})"),
          (fmt(len(upf)), f"ficheros upstream inventariados · {len(U)} componente(s), análisis funcional pendiente"),
          (fmt(len(R)), f"requisitos atómicos ({rsrc.get('CODE', 0)} de código, {rsrc.get('DOCUMENTATION_SDD', 0)} SDD, {rsrc.get('DOCUMENTATION_README', 0)} README)"),
          (fmt(len(BR)), "reglas de negocio trazadas"),
          (fmt(len(F)), f"findings ({sev.get('CRITICAL', 0)} críticos, {sev.get('HIGH', 0)} altos, {sev.get('MEDIUM', 0)} medios)"),
          (fmt(len(I)), f"integraciones ({len(outI)} salientes, {len(inI)} entrantes)"),
          (f"{cst.get('CONFIRMED', 0)}/{len(chk)}", "puntos del checklist Anexo A confirmados con evidencia"),
          (e(a["analysis_status"]), "estado del análisis")]
    keyf = []
    keyf.append(f"<li><b>Propósito declarado.</b> {e(purpose)} <i>(README, CONFIRMED)</i></li>")
    keyf.append(f"<li><b>Posición en la arquitectura.</b> Capa <code>{e(a['layer'])}</code>, tecnología CMDB <b>{e(a['cmdb_tech'])}</b>, {e(a['tier'])}, runtime <code>{e(a['runtime'])}</code> (<code>infra-observabilidad-iac/cmdb/service-catalog.yaml:{a['cmdb_line']}</code>).</li>")
    if crit:
        keyf += [f"<li><b>{SEV_ES[f['severity']]}: {e(f['title'])}.</b> {e(f['impact'])} – <a href=\"{f['permalink']}\"><code>{e(f['path'])}:{f['line'] or ''}</code></a></li>" for f in sorted(crit, key=lambda f: SEV.index(f["severity"]))[:6]]
    else:
        keyf.append("<li><b>Sin findings críticos ni altos</b> en el código propio analizado.</li>")
    if outI or inI:
        peers = collections.Counter(i["target"] for i in outI).most_common(4)
        keyf.append(f"<li><b>Acoplamiento.</b> {len(outI)} integraciones salientes y {len(inI)} entrantes; destinos principales: {', '.join(f'{e(p)} ({n})' for p, n in peers) or '-'}.</li>")
    if any(i["status"] == "CONFIRMED_DISABLED" for i in I):
        keyf.append("<li><b>Rutas deshabilitadas.</b> Existen integraciones declaradas con <code>enabled=\"false\"</code>; se registran como históricas, no como activas.</li>")
    if U:
        keyf.append(f"<li><b>Componentes upstream embebidos:</b> {', '.join(e(u['component']) for u in U)} ({fmt(len(upf))} ficheros, {fmt(ul)} líneas). Inventariados, <b>no analizados funcionalmente</b>.</li>")
    if rsrc.get("DOCUMENTATION_SDD"):
        keyf.append(f"<li><b>Validación pendiente.</b> {rsrc['DOCUMENTATION_SDD']} requisitos proceden solo del SDD documental y no tienen implementación localizada en el código propio.</li>")
    res = f"""<section id="resumen"><h2>Resumen ejecutivo</h2>
<div class="note warn">Ecosistema bancario <b>simulado</b> (repositorio de demostración): no se afirma equivalencia con producción. Todas las cifras se refieren al código del commit <code>{COMMIT[:7]}</code>; no se incluyen volúmenes, tiempos, SLA ni costes porque no constan en el repositorio.</div>
<div class="kpis">{''.join(f'<div class="kpi"><b>{v}</b><span>{t}</span></div>' for v, t in kp)}</div>
<div class="docs"><a href="SDD-AS-IS-{aid}.docx">SDD AS-IS (.docx)</a><a href="requirements.csv">requirements.csv</a><a href="findings.csv">findings.csv</a><a href="integrations.csv">integrations.csv</a><a href="technology-checklist.csv">technology-checklist.csv</a><a href="evidence.json">evidence.json</a><a href="traceability.csv">traceability.csv</a><a href="gaps.md">gaps.md</a><a href="../as-is-landscape.html">Landscape AS-IS</a><a href="../discovery-progress.html">Dashboard</a><a href="../../dominios to-be/to-be-landscape.html">Landscape TO-BE</a></div>
<div class="grid2"><div class="card"><h3>Clasificación de ficheros</h3>{donut([("Propio analizado", len(custom), "#86BC25"), ("Upstream inventariado", len(upf), "#000")], "ficheros")}</div>
<div class="card"><h3>Requisitos por tipo</h3>{hbar([(TYPE_ES.get(k, k), v) for k, v in rtype.most_common()])}<h3>Requisitos por origen de la evidencia</h3>{hbar([(SRC_ES.get(k, k), v) for k, v in rsrc.most_common()], {"SDD documental": "#53565A", "README": "#D0D0CE"})}</div></div>
<div class="grid2"><div class="card"><h3>Ficheros propios por lenguaje</h3>{hbar(collections.Counter(f['language'] for f in custom).most_common())}</div>
<div class="card"><h3>Findings por severidad</h3>{hbar([(SEV_ES[s], sev.get(s, 0)) for s in SEV], {"Crítica": "#DA291C", "Alta": "#000", "Media": "#86BC25", "Baja": "#D0D0CE", "Info": "#BBBCBC"}) if F else '<p>Sin findings en el código propio.</p>'}
<h3>Confianza de los requisitos</h3>{hbar(collections.Counter(r['confidence'] for r in R).most_common(), {"MEDIUM": "#000"})}</div></div>
<h3>Hallazgos clave</h3><ul>{''.join(keyf)}</ul></section>"""

    # ---------- 0. Contexto
    langs = "".join(f"<li>{e(k)}: {v} fichero(s), {fmt(sum(f['lines'] for f in custom if f['language'] == k))} líneas</li>" for k, v in collections.Counter(f["language"] for f in custom).most_common())
    upl = "".join(f"<li><b>{e(u['component'])}</b> – manifiesto <code>{e(u['manifest'] or 'UNKNOWN')}</code>, versión {e(u['declared_version'] or 'UNKNOWN')}, licencia {e(u['license_first_line'] or 'UNKNOWN')}</li>" for u in U)
    dbs = sorted({x["entity"] for x in ENT}); dbp = sorted({i["protocol"] for i in I if DB_PROTO.search(i["protocol"] + " " + (i["detail"] or ""))})
    ctx = f"""<section id="contexto"><h2>0. Contexto</h2>
<div class="grid3"><div class="card"><h4>Lenguajes y plataforma</h4><ul><li>Tecnología declarada en CMDB: <b>{e(a['cmdb_tech'])}</b>; runtime <code>{e(a['runtime'])}</code>; {e(a['tier'])}.</li>{langs}{upl}</ul></div>
<div class="card"><h4>Datos</h4><ul>{''.join(f'<li><code>{e(x)}</code></li>' for x in dbs[:12]) or '<li>No se han observado estructuras de datos en el código propio (UNKNOWN).</li>'}{''.join(f'<li>Integración con almacén: {e(p)}</li>' for p in dbp)}<li>{len(JOB)} job(s) batch observados.</li></ul></div>
<div class="card"><h4>Propósito</h4><p>{e(purpose)}</p><p>Descubierta en la iteración {a['discovered_iteration']} ({e(a['discovery_reason'])}){' · <b>semilla</b>' if a.get('is_seed') else ''}.</p></div></div>
<p>Fuentes primarias: código propio de <code>{e(a['folder'])}/</code>, CMDB <code>infra-observabilidad-iac/cmdb/service-catalog.yaml</code>, rutas de <code>api-gateway-config</code> y <code>esb-orquestacion-soa</code>, y SDD de <code>docs-arquitectura-funcional</code>. {len(E)} evidencias registradas con fichero y línea.</p></section>"""

    # ---------- 1-2. Inventario
    arts = []
    for f in sorted(custom, key=lambda f: f["path"]):
        rs = reqs_by_file.get(f["path"], []); fs = f_by_file.get(f["path"], [])
        usa = sorted({i["target"] for i in outI if i["evidence_path"] == f["path"]}); usado = sorted({i["source"] for i in inI if i["evidence_path"] == f["path"]})
        prop = next((r["title"] for r in rs if r["type"] != "CFG"), rs[0]["title"] if rs else "-")
        conf = "Alta" if any(r["confidence"] == "HIGH" for r in rs) else "Media" if rs else "Baja"
        arts.append(dict(id=f["path"], nombre=f["path"].split("/")[-1], tipo=f["language"], tam=f["bytes"], lin=f["lines"], grupo="Analizado (propio)", prof="Línea a línea",
                         estado="Entendido" if rs else "Sin requisitos", conf=conf, prop=prop, reqs=[r["id"] for r in rs], fnd=[x["id"] for x in fs], nev=e_by_file.get(f["path"], 0),
                         usa=", ".join(usa) or "-", usado=", ".join(usado) or "-", url=permalink(f["path"])))
    for u in U:
        arts.append(dict(id=u["path"], nombre=u["component"] + "/", tipo="Componente upstream (" + ", ".join(u["top_languages"][:3]) + ")", tam=u["bytes"], lin=u["lines"], grupo="Upstream inventariado",
                         prof="Inventario de manifiesto", estado="Análisis funcional pendiente (lote U)", conf="Baja", prop=u["analysis_scope"], reqs=[], fnd=[], nev=0,
                         usa="-", usado="-", url=permalink(u["path"]), nf=u["files"]))
    arow = []
    for x in arts:
        arow.append(f'<tr class="art r" data-g="{e(x["grupo"])}" data-y="{e(x["tipo"])}" data-c="{x["conf"]}" data-x="{e(x["prop"] + " " + " ".join(x["reqs"]) + " " + x["usa"] + " " + x["usado"])}"><td><b>{e(x["nombre"])}</b><br><span style="color:#75787B;font-size:11px">{e(x["id"])}</span></td><td>{e(x["tipo"])}</td><td style="text-align:right">{fmt(x["tam"])}</td><td style="text-align:right">{fmt(x["lin"])}</td><td>{e(x["grupo"])}</td><td>{len(x["reqs"])}</td><td>{len(x["fnd"])}</td><td>{e(x["estado"])}</td><td><span class="pill {x["conf"].lower()}">{x["conf"]}</span></td></tr>')
        arow.append(f'<tr class="det" style="display:none"><td colspan="9"><dl><dt>Propósito</dt><dd>{e(x["prop"])}</dd><dt>Grupo / profundidad</dt><dd>{e(x["grupo"])} · {e(x["prof"])}{" · " + fmt(x["nf"]) + " ficheros" if x.get("nf") else ""}</dd><dt>Estado</dt><dd>{e(x["estado"])}</dd><dt>Requisitos</dt><dd>{e(", ".join(x["reqs"][:40])) or "-"}{" …" if len(x["reqs"]) > 40 else ""}</dd><dt>Findings</dt><dd>{e(", ".join(x["fnd"])) or "-"}</dd><dt>Evidencias</dt><dd>{x["nev"]} registradas · <a href="{x["url"]}">permalink</a></dd><dt>Qué usa</dt><dd>{e(x["usa"])}</dd><dt>Quién lo usa</dt><dd>{e(x["usado"])}</dd></dl></td></tr>')
    uprow = [f"<tr><td><b>{e(u['component'])}</b></td><td><code>{e(u['path'])}</code></td><td>{fmt(u['files'])}</td><td>{fmt(u['lines'])}</td><td>{e(', '.join(u['top_languages']))}</td><td><code>{e(u['manifest'] or 'UNKNOWN')}</code></td><td>{e(u['declared_version'] or 'UNKNOWN')}</td><td>{e(u['license_first_line'] or 'UNKNOWN')}</td><td>{e(u['analysis_status'])}</td></tr>" for u in U]
    crow = [f"<tr><td><code>{e(c['component'])}</code></td><td>{e(c['type'])}</td><td>{e(c['language'])}</td><td>{e(c['lines'])}</td><td>{e(c.get('version', ''))}</td></tr>" for c in comps]
    inv = f"""<section id="inventario"><h2>1-2. Inventario completo y ficha por artefacto</h2>
<p>Una fila por fichero propio y una por componente upstream embebido ({len(arts)} filas). Pulse una fila para ver su ficha (propósito, estado, requisitos, findings, evidencias, qué usa y quién lo usa). El buscador recorre todos los campos, incluidas las dependencias.</p>
<div class="grid3"><div class="card"><h4>Analizados ({len(custom)})</h4>Código, configuración y documentación propios leídos línea a línea; cada fichero tiene al menos un requisito trazado.</div><div class="card"><h4>Upstream inventariados ({fmt(len(upf))} ficheros)</h4>{', '.join(e(u['component']) for u in U) or 'Ninguno'}: manifiesto, versión, licencia, volumen y lenguajes. Sin análisis funcional.</div><div class="card"><h4>No accesibles ({len(UNR)})</h4>{', '.join(f"<code>{e(u['reference'])}</code>" for u in UNR) or 'Ninguna referencia sin resolver originada en esta carpeta.'}</div></div>
{filters('arts', [('g', 'Grupo', opts([x['grupo'] for x in arts])), ('y', 'Tipo', opts([x['tipo'] for x in arts])), ('c', 'Confianza', opts([x['conf'] for x in arts]))], 'artefactos', 'Buscar nombre, propósito, requisito, dependencia…')}
{table(['Artefacto', 'Tipo', 'Bytes', 'Líneas', 'Grupo', 'Req.', 'Find.', 'Estado', 'Confianza'], arow, 'arts')}
<div class="note"><b>Criterios.</b> <b>Grupo</b>: propio (código bancario de la carpeta) o upstream (proyecto open source embebido detectado por manifiesto). <b>Confianza</b>: Alta si algún requisito del fichero tiene confianza HIGH, Media si solo MEDIUM, Baja si no hay requisitos o es upstream. <b>Qué usa / quién lo usa</b>: integraciones cuya evidencia está en el propio fichero.</div>
<h3>Componentes</h3>{table(['Componente', 'Tipo', 'Lenguajes', 'Líneas', 'Versión'], crow)}
{'<h3>Componentes upstream embebidos</h3>' + table(['Componente', 'Ruta', 'Ficheros', 'Líneas', 'Lenguajes', 'Manifiesto', 'Versión', 'Licencia', 'Estado'], uprow) if U else ''}</section>"""

    # ---------- 3. Dependencias
    peers_out = sorted({i["target"] for i in outI}); peers_in = sorted({i["source"] for i in inI} - set(peers_out))
    nodes = [dict(id=name, t="app", x=430, y=0, info=f"{aid} · {a['cmdb_tech']} · {a['layer']}")]
    def pinfo(p):
        b = byname.get(p)
        return (f"{b['id']} · {b['cmdb_tech']} · {b['layer']}", f"../{app_folder(b).name}/tech-security-report.html") if b else ("Referencia externa o no accesible (unresolved-references.csv).", None)
    for col, lst in ((40, peers_in), (820, peers_out)):
        for k, p in enumerate(lst):
            inf, lk = pinfo(p); nodes.append(dict(id=p, t="peer" if p in byname else "ext", x=col, y=20 + 40 * k, info=inf, link=lk))
    for u in UNR:
        if u["reference"] not in {n["id"] for n in nodes}:
            nodes.append(dict(id=u["reference"], t="ext", x=820, y=20 + 40 * len([n for n in nodes if n["x"] == 820]), info=f"NOT_ACCESSIBLE · {u['path']}:{u['line']}"))
            outI_ext = True
    H = max(120, 40 + 40 * max(len(peers_in), len([n for n in nodes if n["x"] == 820])))
    nodes[0]["y"] = H / 2 - 15
    edges = []; seen = collections.Counter()
    for i in I:
        if i["source"] in {n["id"] for n in nodes} and i["target"] in {n["id"] for n in nodes} and i["source"] != i["target"]:
            key = (i["source"], i["target"], i["sync_mode"], i["status"] == "CONFIRMED_DISABLED"); seen[key] += 1
            if seen[key] == 1:
                edges.append(dict(s=i["source"], d=i["target"], m=i["sync_mode"], off=i["status"] == "CONFIRMED_DISABLED", k=len(edges), label=""))
    for ed in edges:
        n = seen[(ed["s"], ed["d"], ed["m"], ed["off"])]; ed["label"] = f"{ed['s']} → {ed['d']} · {ed['m']} · {n} integración(es){' · DESHABILITADA' if ed['off'] else ''}"
    for u in UNR:
        edges.append(dict(s=name, d=u["reference"], m="UNKNOWN", off=False, k=len(edges), label=f"Referencia no resuelta en {u['path']}:{u['line']}"))
    jI = [dict(id=i["id"], s=i["source"], d=i["target"], p=i["protocol"], m=i["sync_mode"], st=i["status"], ev=f"{i['evidence_path']}:{i['evidence_line']}", url=i["permalink"]) for i in I]
    modes = sorted({ed["m"] for ed in edges})
    irow = [f'<tr class="r" data-o="{"Saliente" if i["source_id"] == aid else "Entrante"}" data-m="{e(i["sync_mode"])}" data-s="{e(i["status"])}" data-p="{e(i["protocol"])}"><td><b>{e(i["id"])}</b></td><td>{"Saliente" if i["source_id"] == aid else "Entrante"}</td><td>{e(i["source"])}</td><td>{e(i["target"])}</td><td>{e(i["protocol"])}</td><td>{e(i["mechanism"])}</td><td>{e(i["sync_mode"])}</td><td>{stpill(i["status"])}</td><td>{e(i["detail"])}</td><td><a href="{i["permalink"]}"><code>{e(i["evidence_path"])}:{i["evidence_line"]}</code></a></td></tr>' for i in sorted(I, key=lambda i: i["id"])]
    drow = [f"<tr><td>{e(x['source'])}</td><td>{e(x['target'])}</td><td>{e(', '.join(x['protocols']))}</td><td>{len(x['integration_ids'])}</td><td>{stpill(x['status'])}</td></tr>" for x in DEP]
    flow_in = "".join(f"<div>{e(p)}</div>" for p in sorted({i['source'] for i in inI})[:8]) or "<div>(sin entrantes observadas)</div>"
    flow_out = "".join(f"<div>{e(p)}</div>" for p in peers_out[:10]) or "<div>(sin salientes observadas)</div>"
    dead = [i for i in I if i["status"] == "CONFIRMED_DISABLED"]; obs = [r for r in R if r["lifecycle"] != "ACTIVE"]
    deadl = "".join(f"<li><b>{e(i['id'])}</b> {e(i['source'])} → {e(i['target'])} ({e(i['protocol'])}) – deshabilitada en <a href=\"{i['permalink']}\"><code>{e(i['evidence_path'])}:{i['evidence_line']}</code></a>. Referencia histórica, no integración activa.</li>" for i in dead)
    deadl += "".join(f"<li><b>{e(r['id'])}</b> {e(r['title'])} – <code>{e(r['lifecycle'])}</code> (<a href=\"{r['source_refs'][0]['permalink']}\">evidencia</a>)</li>" for r in obs)
    asym = [i for i in I if i.get("counterpart_declared") is False]
    asym_html = ("<p>Relaciones declaradas en el descriptor de integración de un extremo pero no en el del otro (registro CMDB y código coinciden; falta la declaración simétrica). Confianza media: la ausencia de declaración no prueba la ausencia de la integración.</p><ul>"
                 + "".join(f"<li><b>{e(i['source'])} → {e(i['target'])}</b> [{e(i['protocol'])}] declarada solo por <code>{e(i['declared_in'])}</code> (<a href=\"{i['permalink']}\"><code>{e(i['evidence_path'].split('/')[-1])}:{i['evidence_line']}</code></a>)</li>" for i in asym) + "</ul>") if asym else "<p>Todas las relaciones declaradas en descriptores de integración tienen declaración simétrica en el otro extremo, o no aplican.</p>"
    dep = f"""<section id="dependencias"><h2>3. Dependencias y arquitectura</h2>
<h3>Grafo navegable (integraciones de la aplicación)</h3>
<div class="filters" id="gfil">{''.join(f'<label><input type="checkbox" data-m="{m}" checked> {m}</label>' for m in modes)}<select id="gsel"></select><button id="greset">Limpiar</button>
<span class="count">Nodos: <b style="background:#86BC25;padding:0 4px">Aplicación</b> <b style="background:#000;color:#fff;padding:0 4px">Aplicación del landscape</b> <b style="border:1px dashed #000;padding:0 4px">Externa / no accesible</b> · Aristas: negra SYNC, verde ASYNC, gris discontinua BATCH, punteada UNKNOWN, roja DESHABILITADA · izquierda entrantes, derecha salientes</span></div>
<div class="gwrap"><svg id="graph" viewBox="0 0 1070 {H + 20:.0f}"><defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#53565A"/></marker></defs></svg><div class="gside" id="ginfo"></div></div>
<h3>Flujo de integración</h3><div class="flow">{flow_in}<i>→</i><div class="g">{e(name)}</div><i>→</i>{flow_out}</div>
<div class="note">Dirección relativa a la aplicación: <b>entrante</b> si la aplicación es destino de la integración, <b>saliente</b> si es origen. Las integraciones INFERRED proceden de referencias textuales sin contrato explícito y deben validarse.</div>
<h3>Integraciones ({len(I)})</h3>{filters('ints', [('o', 'Dirección', opts(['Saliente', 'Entrante'])), ('m', 'Modo', opts([i['sync_mode'] for i in I])), ('s', 'Estado', opts([i['status'] for i in I])), ('p', 'Protocolo', opts([i['protocol'] for i in I]))], 'integraciones')}
{table(['ID', 'Dirección', 'Origen', 'Destino', 'Protocolo', 'Mecanismo', 'Modo', 'Estado', 'Detalle', 'Evidencia'], irow, 'ints')}
<div class="grid2"><div><h3>Dependencias consolidadas ({len(DEP)})</h3>{table(['Origen', 'Destino', 'Protocolos', 'Integraciones', 'Estado'], drow) if DEP else '<p>Sin dependencias consolidadas.</p>'}</div>
<div><h3>Referencias a artefactos ausentes</h3>{('<ul>' + ''.join(f"<li><code>{e(u['reference'])}</code> – {e(u['status'])} – <a href=\"{u['permalink']}\"><code>{e(u['path'])}:{u['line']}</code></a>. {e(u['investigation'])}</li>" for u in UNR) + '</ul>') if UNR else '<p>Ninguna referencia sin resolver originada en esta carpeta.</p>'}
<h3>Coherencia de declaraciones de dependencia</h3>{asym_html}
<h3>Código muerto o sin efecto</h3>{('<ul>' + deadl + '</ul>') if deadl else '<p>No se han observado rutas deshabilitadas ni elementos obsoletos en esta aplicación.</p>'}</div></div></section>"""

    # ---------- 4. Datos
    ent_by = collections.defaultdict(list)
    for x in ENT:
        ent_by[x["entity"]].append(x)
    entd = "".join(f"<details class=\"ent\"><summary><b>{e(k)}</b> · {len(v)} elemento(s) · <code>{e(v[0]['path'])}</code></summary>" + table(['Línea', 'Atributo', 'Tipo / operación', 'Fuente'], [f"<tr><td>{x['line']}</td><td>{e(x['attribute'] or '-')}</td><td><code>{e(x['type'])}</code></td><td><a href=\"{permalink(x['path'], x['line'])}\"><code>{e(x['path'])}:{x['line']}</code></a></td></tr>" for x in v], scroll=False) + "</details>" for k, v in ent_by.items())
    drq = [r for r in R if r["type"] in ("DATA", "FLD")]
    sens = [f for f in F if SENSITIVE.search(f["title"] + " " + f["description"])]
    sensr = [r for r in R if r["type"] == "SEC"]
    jrow = [f"<tr><td><b>{e(j['job'])}</b></td><td>{e(j['kind'])}</td><td>{e(j['schedule'])}</td><td><a href=\"{permalink(j['path'], j['line'])}\"><code>{e(j['path'])}:{j['line']}</code></a></td></tr>" for j in JOB]
    dat = f"""<section id="datos"><h2>4. Datos</h2>
<p>Estructuras de datos observadas en el código propio (copybooks, DDL/DML, modelos y campos). No se infieren tablas ni volúmenes que no aparezcan en el repositorio.</p>
<div class="grid3"><div class="card"><h4>Entidades y estructuras</h4>{len(ent_by)} entidad(es) / {len(ENT)} elemento(s) observados.</div><div class="card"><h4>Requisitos de datos y campos</h4>{len(drq)} requisito(s) DATA/FLD.</div><div class="card"><h4>Batch</h4>{len(JOB)} job(s) y {len([i for i in I if i['sync_mode'] == 'BATCH'])} integración(es) batch.</div></div>
{entd or '<div class="note">No se han observado estructuras de datos en el código propio de esta aplicación (UNKNOWN). Ausencia de evidencia, no evidencia de ausencia.</div>'}
{('<h3>Requisitos de datos y campos</h3>' + table(['ID', 'Tipo', 'Título', 'Descripción', 'Evidencia'], [f"<tr><td><b>{e(r['id'])}</b></td><td>{TYPE_ES[r['type']]}</td><td>{e(r['title'])}</td><td>{e(r['description'])}</td><td><a href=\"{r['source_refs'][0]['permalink']}\"><code>{e(r['source_refs'][0]['path'])}:{r['source_refs'][0]['line_start']}</code></a></td></tr>" for r in drq])) if drq else ''}
{('<h3>Jobs batch</h3>' + table(['Job', 'Tipo', 'Planificación', 'Fuente'], jrow)) if JOB else ''}
<h3>Datos sensibles</h3>{('<div class="scroll"><table class="t small"><thead><tr><th>Finding</th><th>Severidad</th><th>Dato / control</th><th>Evidencia</th></tr></thead><tbody>' + ''.join(f"<tr><td><b>{e(f['id'])}</b></td><td>{sevpill(f['severity'])}</td><td>{e(f['title'])}</td><td><a href=\"{f['permalink']}\"><code>{e(f['path'])}:{f['line'] or ''}</code></a></td></tr>" for f in sens) + '</tbody></table></div>') if sens else '<p>No se han observado findings sobre datos sensibles en el código propio.</p>'}
{('<h3>Requisitos de seguridad sobre datos y accesos</h3>' + table(['ID', 'Título', 'Descripción', 'Evidencia'], [f"<tr><td><b>{e(r['id'])}</b></td><td>{e(r['title'])}</td><td>{e(r['description'])}</td><td><a href=\"{r['source_refs'][0]['permalink']}\"><code>{e(r['source_refs'][0]['path'])}:{r['source_refs'][0]['line_start']}</code></a></td></tr>" for r in sensr])) if sensr else ''}</section>"""

    # ---------- 5. Negocio
    caps = collections.defaultdict(list)
    for r in R:
        caps[r["capability"] or "UNKNOWN"].append(r)
    capl = sorted(caps.items(), key=lambda kv: -len(kv[1])); fid = {k: f"F{n + 1:02d}" for n, (k, _) in enumerate(capl)}
    def bian(rs):
        ds = collections.Counter(tr_dom(r) for r in rs if tr_dom(r))
        return "; ".join(f"{dname(x)} [{doms[x]['bian_service_domains'].split(';')[0].strip()}]" if x in doms else x for x, _ in ds.most_common(2)) or "-"
    caprow = [f"<tr><td>{fid[k]}</td><td><b>{e(k)}</b></td><td>{len(v)}</td><td>{e(', '.join(f'{TYPE_ES.get(t, t)} {n}' for t, n in collections.Counter(r['type'] for r in v).most_common()))}</td><td>{e(', '.join(sorted({s['path'].split('/')[-1] for r in v for s in r['source_refs']}))[:220])}</td><td>{e(', '.join(r['id'].split('-')[-1] for r in v if r['type'] == 'BR')[:160]) or '-'}</td><td>{e(bian(v))} <i>(propuesta a validar)</i></td></tr>" for k, v in capl]
    rrow = [f'<tr class="r" data-t="{r["evidence_source"]}" data-f="{fid[r["capability"] or "UNKNOWN"]}" data-c="{r["confidence"]}"><td><b>{e(r["id"])}</b></td><td><b>{e(r["title"])}</b><br>{e(r["description"])}</td><td><a href="{r["source_refs"][0]["permalink"]}"><code>{e(r["source_refs"][0]["path"])}:{r["source_refs"][0]["line_start"]}</code></a></td><td>{SRC_ES.get(r["evidence_source"], r["evidence_source"])}</td><td>{fid[r["capability"] or "UNKNOWN"]}</td><td>{e(r["confidence"])}</td><td>{e(r["lifecycle"])}</td></tr>' for r in BR]
    qrow = [f'<tr class="r" data-y="{r["type"]}" data-t="{r["evidence_source"]}" data-c="{r["confidence"]}" data-l="{r["lifecycle"]}"><td><b>{e(r["id"])}</b></td><td>{TYPE_ES.get(r["type"], r["type"])}</td><td><b>{e(r["title"])}</b><br>{e(r["description"])}{"<br><i>Gap: " + e("; ".join(r["gaps"])) + "</i>" if r["gaps"] else ""}</td><td>{e(r["capability"])}</td><td>{SRC_ES.get(r["evidence_source"], r["evidence_source"])}</td><td>{e(r["status"])} / {e(r["confidence"])}</td><td><a href="{r["source_refs"][0]["permalink"]}"><code>{e(r["source_refs"][0]["path"])}:{r["source_refs"][0]["line_start"]}</code></a></td></tr>' for r in R]
    actors = collections.defaultdict(list)
    for r in R:
        if r["actors"] not in ("UNKNOWN", "", None):
            actors[r["actors"]].append(r)
    actd = "".join(f"<div class=\"card\"><h4>{e(k)}</h4><ul>{''.join(f'<li>{e(r['title'])} <code>{e(r['id'])}</code></li>' for r in v[:12])}</ul></div>" for k, v in actors.items())
    srow = [f"<tr><td><b>{e(s['component'])}</b></td><td>{e(s['route'] or '-')}</td><td><a href=\"{permalink(s['path'], s['line'])}\"><code>{e(s['path'])}:{s['line']}</code></a></td></tr>" for s in SCR]
    neg = f"""<section id="negocio"><h2>5. Negocio</h2>
<h3>Catálogo de funcionalidades</h3><div class="note">Funcionalidades agrupadas por capacidad bancaria observada en los requisitos. El dominio TO-BE y el dominio de servicio BIAN son una <b>propuesta a validar</b> con arquitectura (referencia BIAN provisional); no están respaldados por el código.</div>
{table(['Id', 'Funcionalidad / capacidad', 'Req.', 'Tipos', 'Ficheros', 'Reglas (BR)', 'Dominio TO-BE [BIAN] (propuesta)'], caprow)}
<h3>Reglas de negocio ({len(BR)})</h3><div class="grid2"><div class="card">{hbar([(k[:26], len([r for r in v if r['type'] == 'BR'])) for k, v in capl])}</div><div class="card"><p><b>{len([r for r in BR if r['evidence_source'] == 'CODE'])}</b> reglas están implementadas en el código propio; <b>{len([r for r in BR if r['evidence_source'] != 'CODE'])}</b> proceden solo de documentación y quedan pendientes de validación.</p><p>Cada regla cita el fichero y la línea exactos del commit <code>{COMMIT[:7]}</code>.</p></div></div>
{filters('rules', [('t', 'Origen', opts([r['evidence_source'] for r in BR], SRC_ES)), ('f', 'Funcionalidad', [(fid[k], f'{fid[k]} {k}') for k, _ in capl]), ('c', 'Confianza', opts([r['confidence'] for r in BR]))], 'reglas') if BR else ''}
{table(['Id', 'Regla', 'Evidencia', 'Origen', 'Func.', 'Confianza', 'Ciclo de vida'], rrow, 'rules') if BR else '<p>No se han observado reglas de negocio.</p>'}
<h3>Requisitos atómicos ({len(R)})</h3>{filters('reqs', [('y', 'Tipo', opts([r['type'] for r in R], TYPE_ES)), ('t', 'Origen', opts([r['evidence_source'] for r in R], SRC_ES)), ('c', 'Confianza', opts([r['confidence'] for r in R])), ('l', 'Ciclo de vida', opts([r['lifecycle'] for r in R]))], 'requisitos')}
{table(['Id', 'Tipo', 'Requisito', 'Capacidad', 'Origen', 'Estado / confianza', 'Evidencia'], qrow, 'reqs')}
{('<h3>Pantallas y navegación</h3>' + table(['Componente', 'Ruta', 'Fuente'], srow)) if SCR else ''}
<h3>Procesos por actor</h3>{('<div class="grid3">' + actd + '</div>') if actd else '<p>El código y la documentación de esta aplicación no identifican actores explícitos (UNKNOWN); los procesos se describen por disparador en los requisitos.</p>'}</section>"""

    # ---------- 6. Calidad y riesgo
    mrows = sorted([(p, m) for p, m in M.items() if m], key=lambda x: -(x[1]["cc"] if isinstance(x[1]["cc"], int) else 0))
    lvl = lambda s: {"Alta": "alta", "Media": "media", "Baja": "baja"}.get(s, "")
    mrow = [f"<tr><td><code>{e(p)}</code></td><td>{m['lines']}</td><td>{m['code']}</td><td>{m['comments']}</td><td>{m['funcs']}</td><td>{m['decisions']}</td><td>{m['nest']}</td><td>{m['cc']}</td><td>{m['literals']}</td><td>{m['distinct']}</td><td><span class=\"pill {lvl(m['level'])}\">{m['level']}</span></td></tr>" for p, m in mrows]
    frow = [f'<tr class="r" data-s="{f["severity"]}" data-k="{f["category"]}"><td><b>{e(f["id"])}</b></td><td>{sevpill(f["severity"])}</td><td>{CAT_ES.get(f["category"], f["category"])}</td><td><b>{e(f["title"])}</b><br>{e(f["description"])}<br><i>Impacto:</i> {e(f["impact"])}</td><td><a href="{f["permalink"]}"><code>{e(f["path"])}:{f["line"] or ""}</code></a><br>{e(f["status"])} / {e(f["confidence"])}</td><td>{e(f["recommendation"])}<br><i>{e(f.get("pending_validation", ""))}</i></td></tr>' for f in sorted(F, key=lambda f: (SEV.index(f["severity"]), f["id"]))]
    chrow = [f'<tr class="r" data-s="{x["status"]}" data-g="{x["check_id"].split("-")[0]}"><td><b>{e(x["check_id"])}</b></td><td>{e(x["check"])}</td><td>{stpill(x["status"])}</td><td>{e(x["evidence"])}</td><td>{e(x["observation"])}</td></tr>' for x in chk]
    plat = [f"<li><b>{e(a['cmdb_tech'])}</b> sobre <code>{e(a['runtime'])}</code> (CMDB).</li>"]
    plat += [f"<li>Protocolo <b>{e(p)}</b> en {n} integración(es).</li>" for p, n in collections.Counter(i["protocol"] for i in I if i["protocol"] != "UNKNOWN").most_common(6)]
    plat += [f"<li>Componente upstream <b>{e(u['component'])}</b> ({fmt(u['files'])} ficheros) acoplado al código de la carpeta.</li>" for u in U]
    cal = f"""<section id="calidad"><h2>6. Calidad y riesgo</h2>
<h3>Complejidad por fichero propio</h3>
<div class="note"><b>Criterios (repetibles con <code>_generator/tech_report.py</code>):</b> <b>Líneas</b> = líneas de texto; <b>Código</b> = líneas no vacías que no empiezan por un marcador de comentario (<code>#</code>, <code>//</code>, <code>/*</code>, <code>*</code>, <code>--</code>, <code>&lt;!--</code>); <b>Funciones</b> = definiciones de función/método/endpoint o párrafos COBOL; <b>Decisiones</b> = apariciones de <code>if/elif/for/while/case/catch/except</code> y operadores lógicos (<code>IF/WHEN/UNTIL</code> en COBOL); <b>Anidamiento</b> = profundidad máxima de llaves menos el nivel de clase/función (sangría/4 en Python); <b>Complejidad aprox.</b> = 1 + decisiones; <b>Literales</b> = cadenas entre comillas. <b>Nivel</b>: Alta si complejidad &gt; 30 o código &gt; 300; Media si complejidad &gt; 10 o código &gt; 100; Baja en otro caso; Declarativo para YAML, XML, Markdown, HCL y JSON.</div>
<div class="grid2"><div class="card"><h4>Complejidad aproximada</h4>{hbar([(p.split('/')[-1], m['cc']) for p, m in mrows if isinstance(m['cc'], int)][:12])}</div><div class="card"><h4>Líneas de código</h4>{hbar(sorted([(p.split('/')[-1], m['code']) for p, m in mrows], key=lambda x: -x[1])[:12], default='#000')}</div></div>
{table(['Fichero', 'Líneas', 'Código', 'Coment.', 'Funciones', 'Decisiones', 'Anid. máx.', 'Complejidad', 'Literales', 'Lit. distintos', 'Nivel'], mrow)}
<h3>Riesgos y recomendaciones ({len(F)})</h3>
<div class="note warn"><b>Aviso:</b> revisión estática de los riesgos visibles en el código; <b>no es una auditoría de seguridad completa</b> ni un pentest, el código no se ha ejecutado y no se ha realizado escaneo CVE online.</div>
{filters('fnd', [('s', 'Severidad', [(s, SEV_ES[s]) for s in SEV if sev.get(s)]), ('k', 'Categoría', opts([f['category'] for f in F], CAT_ES))], 'findings') if F else ''}
{table(['Id', 'Severidad', 'Categoría', 'Riesgo', 'Evidencia', 'Recomendación'], frow, 'fnd') if F else '<p>No se han identificado findings en el código propio de esta aplicación.</p>'}
<h3>Dependencias de plataforma que dificultan la migración</h3><ul>{''.join(plat)}</ul>
<h3>Checklist tecnológico (Anexo A, {len(chk)} puntos)</h3><div class="grid2"><div class="card">{hbar(cst.most_common(), {"CONFIRMED": "#26890D", "INFERRED": "#86BC25", "UNKNOWN": "#D0D0CE"})}</div><div class="card"><p><b>UNKNOWN</b> indica ausencia de evidencia en el repositorio, no evidencia de ausencia. Detalle en <a href="technology-checklist.csv">technology-checklist.csv</a>.</p></div></div>
{filters('chk', [('s', 'Estado', opts([x['status'] for x in chk])), ('g', 'Bloque', opts([x['check_id'].split('-')[0] for x in chk]))], 'puntos')}
{table(['Punto', 'Descripción', 'Estado', 'Evidencia', 'Observación'], chrow, 'chk')}</section>"""

    # ---------- 7. Modernización
    dcount = collections.Counter(t["primary_domain"] for t in T if t["primary_domain"])
    capstrat = []
    for k, v in capl:
        ds = collections.Counter(trace[r["id"]]["disposition"] for r in v if r["id"] in trace)
        top = ds.most_common(1)[0][0] if ds else "CONTEXT"
        capstrat.append((k, v, top, ds))
    strat_c = collections.Counter(DISP_ES[t] for _, _, t, _ in capstrat)
    srow2 = [f"<tr><td>{fid[k]}</td><td>{e(k)}</td><td><span class=\"pill\" style=\"background:{DISP_COL[t]};color:{'#fff' if t in ('PRESERVE', 'PLATFORM_CAPABILITY', 'PRESERVE_PENDING_VALIDATION') else '#000'}\">{DISP_ES[t]}</span></td><td>{e(', '.join(f'{DISP_ES[x]} {n}' for x, n in ds.most_common()))}</td><td>{e(bian(v))}</td><td>{'Sí' if any(r['type'] == 'BAT' for r in v) else '-'}</td></tr>" for k, v, t, ds in capstrat]
    trow = [f'<tr class="r" data-d="{t["disposition"]}" data-p="{e(t["primary_domain"])}"><td><b>{e(t["asis_requirement"])}</b></td><td>{e(t["asis_type"])}</td><td>{DISP_ES.get(t["disposition"], t["disposition"])}</td><td>{e(dname(t["primary_domain"]))}</td><td>{e(t["domains"])}</td><td>{e(t["tobe_requirements"][:160]) or "-"}</td><td>{e(t["rationale"])}</td></tr>' for t in T]
    bat = [i for i in I if i["sync_mode"] == "BATCH" or "BATCH" in i["protocol"].upper() or "MFT" in i["protocol"].upper()]
    batl = "".join(f"<li><b>{e(j['job'])}</b> ({e(j['kind'])}, planificación {e(j['schedule'])}) – candidato a procesamiento por evento si el negocio lo valida (<code>{e(j['path'])}:{j['line']}</code>).</li>" for j in JOB)
    batl += "".join(f"<li><b>{e(i['id'])}</b> {e(i['source'])} → {e(i['target'])} por {e(i['protocol'])}: intercambio por fichero/lote, candidato a evento o API <i>(inferencia)</i>.</li>" for i in bat[:10])
    waves = [("Ola 0 – Remediación", ", ".join(f["id"] for f in crit) or "Sin findings críticos/altos", "Los findings CRITICAL/HIGH se convierten en requisitos técnicos obligatorios del TO-BE y bloquean la migración de la funcionalidad afectada."),
             ("Ola 1 – Capacidades de plataforma", f"{disp.get('PLATFORM_CAPABILITY', 0)} requisitos PLATFORM_CAPABILITY", "Seguridad, integración, observabilidad y configuración se resuelven como capacidades comunes antes de migrar lógica de negocio."),
             ("Ola 2 – Núcleo funcional", f"{disp.get('PRESERVE', 0)} PRESERVE · {disp.get('TRANSFORM', 0)} TRANSFORM; dominio principal {e(dname(dcount.most_common(1)[0][0])) if dcount else '-'}", "Requisitos con evidencia en código; se migran con sus criterios de aceptación y su trazabilidad."),
             ("Ola 3 – Validación documental", f"{disp.get('PRESERVE_PENDING_VALIDATION', 0)} requisitos PRESERVE_PENDING_VALIDATION", "Requisitos solo documentales: requieren confirmación de negocio antes de construirse."),
             ("Ola 4 – Retirada", f"{disp.get('RETIRE_CANDIDATE', 0)} RETIRE_CANDIDATE · {len(dead)} integraciones deshabilitadas", "Elementos obsoletos o deshabilitados; retirar tras verificar consumidores.")]
    qs = []
    if rsrc.get("DOCUMENTATION_SDD"):
        qs.append(f"¿Siguen vigentes los {rsrc['DOCUMENTATION_SDD']} requisitos del SDD documental que no tienen implementación localizada en el código propio?")
    qs += [f"{f['title']}: {f['pending_validation']}" for f in crit if f.get("pending_validation")][:5]
    if U:
        qs.append(f"¿Qué parte de {', '.join(u['component'] for u in U)} se usa realmente en producción y qué personalizaciones tiene? (análisis funcional upstream pendiente)")
    if any(i["status"] == "INFERRED" for i in I):
        qs.append(f"¿Se confirman las {len([i for i in I if i['status'] == 'INFERRED'])} integraciones INFERRED (sin contrato explícito)?")
    qs += sorted({g for r in R for g in r["gaps"] if "README" not in g})[:8]
    mod = f"""<section id="modernizacion"><h2>7. Modernización</h2>
<div class="note">Propuesta <b>PROPOSED</b> derivada requisito a requisito de <code>dominios to-be/as-is-to-to-be-traceability.csv</code>. No fija tecnología destino.</div>
<div class="grid2"><div class="card"><h4>Disposición de los requisitos ({len(T)})</h4>{hbar([(DISP_ES[k], v) for k, v in disp.most_common()], {DISP_ES[k]: c for k, c in DISP_COL.items()})}</div><div class="card"><h4>Dominios TO-BE destino</h4>{hbar([(dname(k)[:26], v) for k, v in dcount.most_common()], default='#000')}</div></div>
<h4>Estrategias propuestas (por funcionalidad)</h4><div class="grid2"><div class="card">{hbar(strat_c.most_common())}</div><div class="card"><h4>Lectura</h4><p>La estrategia de cada funcionalidad es la disposición mayoritaria de sus requisitos. <b>Conservar</b> y <b>Transformar</b> tienen evidencia en código; <b>Validar antes de migrar</b> procede solo de documentación; <b>Sustituir por capacidad de plataforma</b> se resuelve en dominios habilitadores; <b>Retirar</b> agrupa elementos obsoletos.</p></div></div>
{table(['Id', 'Funcionalidad', 'Estrategia', 'Distribución', 'Dominio TO-BE (propuesta)', 'Batch'], srow2)}
<h3>Trazabilidad AS-IS → TO-BE ({len(T)})</h3>{filters('trace', [('d', 'Disposición', opts([t['disposition'] for t in T], DISP_ES)), ('p', 'Dominio principal', [(x, dname(x)) for x in sorted(dcount)])], 'requisitos')}
{table(['Requisito AS-IS', 'Tipo', 'Disposición', 'Dominio principal', 'Dominios', 'Requisitos TO-BE', 'Justificación'], trow, 'trace')}
<h3>Candidatos batch → tiempo real</h3>{('<ul>' + batl + '</ul>') if batl else '<p>No se han observado procesos batch ni intercambios por fichero en esta aplicación.</p>'}
<h3>Orden de migración sugerido</h3><div class="note">Secuencia <b>PROPOSED</b> (inferencia a partir de disposiciones y severidades; confianza MEDIUM).</div>{table(['Ola', 'Alcance', 'Motivo (dependencias y riesgo)'], [f'<tr><td><b>{w}</b></td><td>{e(s)}</td><td>{e(m)}</td></tr>' for w, s, m in waves], small=False, scroll=False)}
<h3>Preguntas abiertas para negocio</h3><ol>{''.join(f'<li>{e(q)}</li>' for q in qs) or '<li>Sin preguntas abiertas registradas.</li>'}</ol></section>"""

    # ---------- 8. Reglas
    rules = f"""<section id="reglas-analisis"><h2>8. Reglas del análisis y limitaciones</h2>
<div class="grid2"><div class="card"><h4>Reglas aplicadas</h4><ul><li>Toda afirmación cita <code>fichero:línea</code> del commit <code>{COMMIT[:7]}</code> con permalink.</li><li>Estados de evidencia: CONFIRMED, INFERRED, UNKNOWN, CONFIRMED_DISABLED; las inferencias indican origen y confianza.</li><li>No se inventan aplicaciones, APIs, tablas, volúmenes, SLA, costes ni vulnerabilidades no observadas.</li><li>Se distingue <b>línea a línea</b> ({len(custom)} ficheros propios) de <b>inventario de manifiesto</b> ({fmt(len(upf))} ficheros upstream).</li><li>Las rutas deshabilitadas se registran como históricas, no como integraciones activas.</li><li>El mapping BIAN y los dominios TO-BE son PROPOSED y provisionales.</li><li>Código fuente sin modificaciones: entregables generados solo en <code>findings as-is/</code> y <code>dominios to-be/</code>.</li></ul></div>
<div class="card"><h4>Limitaciones</h4><ul><li>El código <b>no se ha compilado ni ejecutado</b>; el comportamiento se deduce de la lectura.</li><li>Repositorio sintético de demostración: datos y parámetros no son de producción.</li>{f'<li>Componentes upstream ({e(", ".join(u["component"] for u in U))}) inventariados sin análisis funcional (lote U).</li>' if U else ''}{f'<li>{rsrc["DOCUMENTATION_SDD"]} requisitos solo documentales pendientes de validación.</li>' if rsrc.get('DOCUMENTATION_SDD') else ''}<li>Métricas de complejidad con un analizador léxico propio, no con un parser completo del lenguaje.</li><li>Riesgos de seguridad: revisión estática, sin escaneo CVE online ni pentest.</li><li>Referencia BIAN sin acceso a la documentación oficial.</li></ul></div></div></section>"""

    data = json.dumps({"app": name, "nodes": nodes, "edges": edges, "ints": jI}, ensure_ascii=False).replace("</", "<\\/")
    nav = "".join(f'<a href="#{i}">{t}</a>' for i, t in [("resumen", "Resumen"), ("contexto", "0 Contexto"), ("inventario", "1-2 Inventario y fichas"), ("dependencias", "3 Dependencias"), ("datos", "4 Datos"),
                                                         ("negocio", "5 Negocio"), ("calidad", "6 Calidad y riesgo"), ("modernizacion", "7 Modernización"), ("reglas-analisis", "8 Reglas y limitaciones")])
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{aid} {e(name)} — Informe de análisis tecnológico y de seguridad (AS-IS)</title><style>{CSS}</style></head><body>
<header><div class="logo">Deloitte<span>.</span></div><h1>Informe de análisis tecnológico y de seguridad – {aid} {e(name)} (AS-IS)</h1>
<p>Repositorio <a href="{REPO_URL}">dcarrancioq/Demo-kutxabank</a> · commit {COMMIT[:7]} · capa {e(a['layer'])} · {e(a['cmdb_tech'])} · {e(a['tier'])} · análisis en modo solo lectura · {TODAY}</p></header>
<nav>{nav}</nav><main>{res}{ctx}{inv}{dep}{dat}{neg}{cal}{mod}{rules}</main>
<footer>Generado desde los registros JSON/JSONL/CSV del assessment (<code>findings as-is/_generator/tech_report.py</code>). · <a href="../as-is-landscape.html">Landscape AS-IS</a> · <a href="../discovery-progress.html">Dashboard</a> · <a href="SDD-AS-IS-{aid}.docx">SDD AS-IS</a></footer>
<script type="application/json" id="data">{data}</script><script>{JS}</script></body></html>"""

if __name__ == "__main__":
    main()
