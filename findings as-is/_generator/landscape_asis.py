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
    data = json.dumps({"nodes": nodes, "edges": edges, "layers": LAYERS, "commit": COMMIT}, ensure_ascii=False)
    html = """<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Landscape AS-IS — Demo-kutxabank</title>
<style>body{margin:0;font:13px system-ui,Segoe UI,Arial;display:flex;height:100vh;color:#1f2937}#side{width:290px;padding:10px;background:#f3f5f9;overflow:auto;border-right:1px solid #ddd}
#main{flex:1;position:relative}svg{width:100%;height:100%;background:#fff;touch-action:none}#panel{position:absolute;right:0;top:0;width:340px;height:100%;background:#fff;border-left:1px solid #ccc;overflow:auto;padding:12px;display:none;box-shadow:-2px 0 6px #0002}
label{display:block;margin-top:8px;font-weight:600}select,input{width:100%;padding:4px}.node rect{stroke:#334;stroke-width:1;rx:6}.node text{font-size:10px;pointer-events:none}.edge{stroke:#9aa5b1;stroke-width:1;fill:none;opacity:.45}
.dim{opacity:.08}.out{stroke:#d84315!important;opacity:1!important;stroke-width:2.2!important}.in{stroke:#1565c0!important;opacity:1!important;stroke-width:2.2!important}.hl rect{stroke:#000;stroke-width:3}
#tip{position:absolute;pointer-events:none;background:#111c;color:#fff;padding:6px 8px;border-radius:4px;font-size:12px;display:none;max-width:320px}.lg span{display:inline-block;width:12px;height:12px;margin-right:4px;vertical-align:middle}
button{margin:6px 4px 0 0;padding:4px 8px}</style>
<div id=side><h3>Landscape AS-IS</h3><div>Commit <code id=cm></code></div><label>Buscar</label><input id=q placeholder="aplicación, tecnología, BD…">
<label>Capa</label><select id=fl></select><label>Tecnología</label><select id=ft></select><label>Estado de análisis</label><select id=fs></select>
<label>Severidad máxima</label><select id=fv></select><label>Protocolo de integración</label><select id=fp></select><label>Base de datos / entidad</label><select id=fd></select>
<label><input type=checkbox id=fo style="width:auto"> Solo con obsolescencia/dependencias vulnerables</label><label>Profundidad de dependencias</label><select id=dp><option>1</option><option>2</option><option>3</option><option value=99>Todas</option></select>
<button id=rs>Reset</button><button id=zi>+</button><button id=zo>−</button>
<div class=lg style="margin-top:10px"><div><span style="background:#d84315"></span>Saliente (outbound)</div><div><span style="background:#1565c0"></span>Entrante (inbound)</div>
<div><span style="background:#b00020"></span>CRITICAL <span style="background:#e65100"></span>HIGH <span style="background:#f9a825"></span>MEDIUM <span style="background:#c8e6c9"></span>otros</div></div>
<p id=cnt></p></div><div id=main><svg id=sv><g id=vp><g id=E></g><g id=N></g></g></svg><div id=tip></div><div id=panel></div></div>
<script>const D=__DATA__;document.getElementById('cm').textContent=D.commit.slice(0,10);
const SC={CRITICAL:'#ffcdd2',HIGH:'#ffe0b2',MEDIUM:'#fff9c4',LOW:'#c8e6c9',INFO:'#eceff1',NONE:'#e3f2fd'};
const cols={};D.layers.forEach((l,i)=>cols[l]=i);const byL={};D.nodes.forEach(n=>{(byL[n.layer]=byL[n.layer]||[]).push(n)});
const W=165,H=34;Object.entries(byL).forEach(([l,arr])=>arr.forEach((n,i)=>{n.x=40+cols[l]*190;n.y=60+i*48}));const M={};D.nodes.forEach(n=>M[n.id]=n);
const ns='http://www.w3.org/2000/svg',E=document.getElementById('E'),N=document.getElementById('N');
D.layers.forEach((l,i)=>{if(!byL[l])return;const t=document.createElementNS(ns,'text');t.setAttribute('x',40+i*190);t.setAttribute('y',35);t.textContent=l;t.setAttribute('font-weight','bold');N.appendChild(t)});
D.edges.forEach(e=>{const a=M[e.s],b=M[e.t];const p=document.createElementNS(ns,'path');const x1=a.x+W,y1=a.y+H/2,x2=b.x,y2=b.y+H/2;
p.setAttribute('d',`M${x1},${y1} C${(x1+x2)/2},${y1} ${(x1+x2)/2},${y2} ${x2},${y2}`);p.setAttribute('class','edge');e.el=p;E.appendChild(p)});
D.nodes.forEach(n=>{const g=document.createElementNS(ns,'g');g.setAttribute('class','node');g.setAttribute('transform',`translate(${n.x},${n.y})`);
const r=document.createElementNS(ns,'rect');r.setAttribute('width',W);r.setAttribute('height',H);r.setAttribute('fill',n.aid=='EXT'?'#eee':SC[n.sev]);if(n.aid=='EXT')r.setAttribute('stroke-dasharray','4 3');
const t=document.createElementNS(ns,'text');t.setAttribute('x',5);t.setAttribute('y',14);t.textContent=(n.aid!='EXT'?n.aid+' ':'')+n.id.slice(0,24);
const t2=document.createElementNS(ns,'text');t2.setAttribute('x',5);t2.setAttribute('y',27);t2.textContent=n.tech.slice(0,30);g.append(r,t,t2);n.el=g;N.appendChild(g);
g.addEventListener('mouseenter',ev=>{hl(n);tip(ev,n)});g.addEventListener('mouseleave',()=>{if(!sel)clr();document.getElementById('tip').style.display='none'});
g.addEventListener('click',ev=>{ev.stopPropagation();sel=n;hl(n);panel(n)});g.addEventListener('touchstart',ev=>{ev.preventDefault();sel=n;hl(n);panel(n)},{passive:false})});
let sel=null;function reach(n,dir,depth){const s=new Set([n.id]);let fr=[n.id];for(let d=0;d<depth;d++){const nx=[];D.edges.forEach(e=>{const a=dir=='out'?e.s:e.t,b=dir=='out'?e.t:e.s;if(fr.includes(a)&&!s.has(b)){s.add(b);nx.push(b)}});fr=nx}return s}
function hl(n){const dp=+document.getElementById('dp').value;const o=reach(n,'out',dp),i=reach(n,'in',dp);D.nodes.forEach(m=>{m.el.classList.toggle('dim',!(o.has(m.id)||i.has(m.id)));m.el.classList.toggle('hl',m===n)});
D.edges.forEach(e=>{e.el.classList.remove('in','out','dim');if(o.has(e.s)&&o.has(e.t)&&(e.s==n.id||dp>1))e.el.classList.add('out');else if(i.has(e.s)&&i.has(e.t)&&(e.t==n.id||dp>1))e.el.classList.add('in');else e.el.classList.add('dim')})}
function clr(){D.nodes.forEach(m=>m.el.classList.remove('dim','hl'));D.edges.forEach(e=>e.el.classList.remove('in','out','dim'));filt()}
function tip(ev,n){const t=document.getElementById('tip');const o=D.edges.filter(e=>e.s==n.id).length,i=D.edges.filter(e=>e.t==n.id).length;
t.innerHTML=`<b>${n.aid} ${n.id}</b><br>${n.layer} · ${n.tech}<br>${n.tier} · ${n.runtime}<br>Estado: ${n.status}<br>Salientes ${o} · Entrantes ${i}<br>Findings ${n.nf} (máx ${n.sev}) · Requisitos ${n.nr}`;t.style.display='block';t.style.left=(ev.offsetX+14)+'px';t.style.top=(ev.offsetY+14)+'px'}
function panel(n){const p=document.getElementById('panel');p.style.display='block';const o=D.edges.filter(e=>e.s==n.id),i=D.edges.filter(e=>e.t==n.id);
const li=a=>a.map(e=>`<li>${e.s==n.id?'→ '+e.t:'← '+e.s} <small>${e.p.join(', ')} · ${e.st} · ${e.ids.join(', ')}</small></li>`).join('');
p.innerHTML=`<button onclick="this.parentNode.style.display='none';sel=null;clr()">Cerrar</button><h3>${n.aid} ${n.id}</h3><p>${n.layer} · ${n.tech} · ${n.tier} · ${n.runtime}</p><p>Estado: <b>${n.status}</b></p>
<p>Lenguajes propios: ${n.langs.join(', ')||'—'}<br>Upstream embebido: ${n.ups.join(', ')||'—'}<br>Datos: ${n.dbs.join(', ')||'—'}</p>`+(n.folder?`<p><a href="${n.folder}/tech-security-report.html">Informe tecnológico y seguridad (HTML)</a><br><a href="${n.folder}/SDD-AS-IS-${n.aid}.docx">SDD AS-IS (DOCX)</a><br><a href="${n.folder}/evidence.json">Evidencias</a> · <a href="${n.folder}/requirements.csv">Requisitos</a> · <a href="${n.folder}/findings.csv">Findings</a></p>`:'<p>Referencia externa/no accesible (ver unresolved-references.csv)</p>')+
`<h4>Salientes (${o.length})</h4><ul>${li(o)}</ul><h4>Entrantes (${i.length})</h4><ul>${li(i)}</ul>`}
function opts(id,vals){const s=document.getElementById(id);s.innerHTML='<option value="">(todas)</option>'+[...new Set(vals)].sort().map(v=>`<option>${v}</option>`).join('');s.onchange=filt}
opts('fl',D.nodes.map(n=>n.layer));opts('ft',D.nodes.map(n=>n.tech));opts('fs',D.nodes.map(n=>n.status));opts('fv',D.nodes.map(n=>n.sev));opts('fp',D.edges.flatMap(e=>e.p));opts('fd',D.nodes.flatMap(n=>n.dbs));
document.getElementById('q').oninput=filt;document.getElementById('fo').onchange=filt;document.getElementById('dp').onchange=()=>sel&&hl(sel);
function filt(){const q=document.getElementById('q').value.toLowerCase(),v=id=>document.getElementById(id).value;let c=0;
D.nodes.forEach(n=>{const ok=(!q||JSON.stringify(n).toLowerCase().includes(q))&&(!v('fl')||n.layer==v('fl'))&&(!v('ft')||n.tech==v('ft'))&&(!v('fs')||n.status==v('fs'))&&(!v('fv')||n.sev==v('fv'))&&(!v('fd')||n.dbs.includes(v('fd')))&&(!document.getElementById('fo').checked||n.obs)&&(!v('fp')||D.edges.some(e=>(e.s==n.id||e.t==n.id)&&e.p.includes(v('fp'))));n.vis=ok;n.el.style.opacity=ok?'':.1;if(ok)c++});
D.edges.forEach(e=>e.el.style.opacity=(M[e.s].vis&&M[e.t].vis&&(!v('fp')||e.p.includes(v('fp'))))?'':'.04');document.getElementById('cnt').textContent=c+' de '+D.nodes.length+' nodos visibles · '+D.edges.length+' dependencias'}
const sv=document.getElementById('sv'),vp=document.getElementById('vp');let k=1,tx=0,ty=0,drag=null;function ap(){vp.setAttribute('transform',`translate(${tx},${ty}) scale(${k})`)}
sv.addEventListener('wheel',e=>{e.preventDefault();k*=e.deltaY<0?1.1:.9;ap()},{passive:false});sv.addEventListener('pointerdown',e=>{drag=[e.clientX-tx,e.clientY-ty]});
sv.addEventListener('pointermove',e=>{if(drag){tx=e.clientX-drag[0];ty=e.clientY-drag[1];ap()}});sv.addEventListener('pointerup',()=>drag=null);sv.addEventListener('click',()=>{if(sel){sel=null;clr();document.getElementById('panel').style.display='none'}});
document.getElementById('zi').onclick=()=>{k*=1.2;ap()};document.getElementById('zo').onclick=()=>{k/=1.2;ap()};
document.getElementById('rs').onclick=()=>{k=1;tx=0;ty=0;ap();sel=null;document.querySelectorAll('#side select').forEach(s=>{s.value=s.id=='dp'?'1':''});document.getElementById('panel').style.display='none';document.getElementById('q').value='';document.getElementById('fo').checked=false;clr()};filt();</script></html>"""
    (ASIS / "as-is-landscape.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
    print("landscape nodes", len(nodes), "edges", len(edges))

if __name__ == "__main__":
    main()
