"""Landscape TO-BE interactivo (dominios, mapping many-to-many, Sankey AS-IS→TO-BE) y dashboard de modernización."""
import collections, csv
from common import *
from tobe_model import DOMAINS, APP_DOMAIN

def main():
    M = list(csv.DictReader(open(TOBE / "as-is-to-to-be-traceability.csv", encoding="utf-8"))); tifs = rjson(TOBE / "integration-master.json")
    T = rjsonl(TOBE / "requirements-master.jsonl"); cov = rjson(TOBE / "modernization-coverage.json")
    flows = collections.Counter()
    for m in M:
        for d in filter(None, m["domains"].split("; ")):
            if m["tobe_requirements"]: flows[(m["application"], d)] += 1
    doms = [{"id": d[0], "name": d[2], "kind": d[3], "bian": d[4], "folder": f"{d[0]}-{d[1]}", "nreq": sum(t["domain"] == d[0] for t in T),
             "disp": dict(collections.Counter(t["disposition"] for t in T if t["domain"] == d[0]))} for d in DOMAINS]
    data = json.dumps({"domains": doms, "apps": sorted(APP_DOMAIN), "flows": [{"a": a, "d": d, "n": n} for (a, d), n in flows.items()],
                       "tifs": [{"s": x["source_domain"], "t": x["target_domain"], "st": x["interaction_style"], "id": x["id"]} for x in tifs]}, ensure_ascii=False)
    html = """<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Landscape TO-BE — dominios BIAN (PROPOSED)</title>
<style>body{margin:0;font:13px system-ui,Arial;display:flex;height:100vh}#side{width:270px;padding:10px;background:#f3f5f9;overflow:auto}#m{flex:1;overflow:auto;position:relative}
#panel{position:fixed;right:0;top:0;width:340px;height:100%;background:#fff;border-left:1px solid #ccc;overflow:auto;padding:12px;display:none}select,input{width:100%;padding:4px;margin:3px 0}
.fl{fill:none;stroke-opacity:.35}.fl.on{stroke-opacity:.9}.fl.off{stroke-opacity:.03}.n rect{stroke:#333}.n text{font-size:10.5px;pointer-events:none}.n.off{opacity:.2}button{margin-top:6px}</style>
<div id=side><h3>Landscape TO-BE</h3><p>Estado: PROPOSED. Sankey requisitos AS-IS → dominio (grosor = nº de requisitos transferidos).</p><input id=q placeholder="Buscar aplicación o dominio">
<select id=fk><option value="">Tipo de dominio (todos)</option><option>BUSINESS</option><option>ENABLING</option><option>SUPPORT</option></select>
<select id=fa></select><select id=fd></select><label><input type=checkbox id=sh style="width:auto"> Mostrar dependencias entre dominios (TIF)</label><button id=rs>Reset</button>
<p><a href="modernization-progress.html">Progreso de modernización</a> · <a href="../findings as-is/as-is-landscape.html">Landscape AS-IS</a></p><p id=info></p></div>
<div id=m><svg id=sv width=1200 height=1500></svg></div><div id=panel></div>
<script>const D=__DATA__,ns='http://www.w3.org/2000/svg',sv=document.getElementById('sv');const A={},O={};let y=20;
const tot=a=>D.flows.filter(f=>f.a==a).reduce((s,f)=>s+f.n,0),totd=d=>D.flows.filter(f=>f.d==d).reduce((s,f)=>s+f.n,0);const k=1500/ (D.flows.reduce((s,f)=>s+f.n,0)*1.35);
D.apps.forEach(a=>{const h=Math.max(10,tot(a)*k);A[a]={x:20,y,h,o:0};y+=h+6});let y2=20;D.domains.forEach(d=>{const h=Math.max(16,totd(d.id)*k);O[d.id]={x:820,y:y2,h,o:0,d};y2+=h+14});
sv.setAttribute('height',Math.max(y,y2)+40);const G=document.createElementNS(ns,'g');sv.appendChild(G);const cl={BUSINESS:'#1565c0',ENABLING:'#6a1b9a',SUPPORT:'#2e7d32'};
D.flows.forEach(f=>{const a=A[f.a],d=O[f.d];const w=Math.max(1,f.n*k);const y1=a.y+a.o+w/2,y3=d.y+d.o+w/2;a.o+=w;d.o+=w;const p=document.createElementNS(ns,'path');
p.setAttribute('d',`M200,${y1} C510,${y1} 510,${y3} 820,${y3}`);p.setAttribute('class','fl');p.setAttribute('stroke',cl[d.d.kind]);p.setAttribute('stroke-width',w);f.el=p;G.appendChild(p);
const t=document.createElementNS(ns,'title');t.textContent=`${f.a} → ${f.d}: ${f.n} requisitos`;p.appendChild(t)});
const TG=document.createElementNS(ns,'g');sv.appendChild(TG);D.tifs.forEach(t=>{const a=O[t.s],b=O[t.t];const p=document.createElementNS(ns,'path');const y1=a.y+a.h/2,y3=b.y+b.h/2;
p.setAttribute('d',`M1020,${y1} C${1120},${y1} ${1120},${y3} 1020,${y3}`);p.setAttribute('fill','none');p.setAttribute('stroke',t.st=='ASYNC_EVENT'?'#ef6c00':t.st=='BATCH_FILE'?'#795548':'#455a64');p.setAttribute('stroke-width',1.3);p.style.display='none';t.el=p;TG.appendChild(p)});
function node(x,y,w,h,label,fill,key,kind){const g=document.createElementNS(ns,'g');g.setAttribute('class','n');const r=document.createElementNS(ns,'rect');r.setAttribute('x',x);r.setAttribute('y',y);r.setAttribute('width',w);r.setAttribute('height',h);r.setAttribute('fill',fill);
const t=document.createElementNS(ns,'text');t.setAttribute('x',x+4);t.setAttribute('y',y+Math.min(h-3,12));t.textContent=label;g.append(r,t);sv.appendChild(g);g.onmouseenter=()=>hl(key,kind);g.onmouseleave=()=>{if(!sel)hl(null)};g.onclick=()=>{sel=key;hl(key,kind);panel(key,kind)};g.ontouchstart=e=>{e.preventDefault();g.onclick()};return g}
D.apps.forEach(a=>A[a].el=node(20,A[a].y,180,A[a].h,a+' ('+tot(a)+')','#e3f2fd',a,'a'));D.domains.forEach(d=>O[d.id].el=node(820,O[d.id].y,200,O[d.id].h,d.id+' '+d.name+' ('+d.nreq+')',cl[d.kind]+'33',d.id,'d'));
let sel=null;function hl(key,kind){D.flows.forEach(f=>{f.el.classList.remove('on','off');if(key)f.el.classList.add((kind=='a'?f.a==key:f.d==key)?'on':'off')});
Object.entries(A).forEach(([n,a])=>a.el.classList.toggle('off',!!key&&!(kind=='a'?n==key:D.flows.some(f=>f.d==key&&f.a==n))));Object.entries(O).forEach(([n,o])=>o.el.classList.toggle('off',!!key&&!(kind=='d'?n==key:D.flows.some(f=>f.a==key&&f.d==n))))}
function panel(key,kind){const p=document.getElementById('panel');p.style.display='block';let h='<button onclick="this.parentNode.style.display=\\'none\\';sel=null;hl(null)">Cerrar</button>';
if(kind=='d'){const d=O[key].d;h+=`<h3>${d.id} ${d.name}</h3><p>${d.kind} · BIAN: ${d.bian.join(', ')}</p><p>Requisitos: ${d.nreq}<br>${Object.entries(d.disp).map(([a,b])=>a+': '+b).join('<br>')}</p><h4>Aplicaciones de origen</h4><ul>${D.flows.filter(f=>f.d==key).map(f=>`<li>${f.a}: ${f.n}</li>`).join('')}</ul><h4>Dependencias</h4><ul>${D.tifs.filter(t=>t.s==key||t.t==key).map(t=>`<li>${t.id} ${t.s}→${t.t} (${t.st})</li>`).join('')}</ul><p><a href="${d.folder}/README.md">README</a> · <a href="${d.folder}/SDD-Funcional-${d.id}.docx">SDD funcional</a> · <a href="${d.folder}/SDD-Tecnico-${d.id}.docx">SDD técnico</a> · <a href="${d.folder}/Especificacion-Integracion-${d.id}.docx">Integración</a> · <a href="${d.folder}/traceability.csv">Trazabilidad</a></p>`}
else{h+=`<h3>${key}</h3><p>Dominio primario: ${(D.flows.find(f=>f.a==key)||{}).d||'—'}</p><h4>Requisitos transferidos por dominio</h4><ul>${D.flows.filter(f=>f.a==key).map(f=>`<li>${f.d}: ${f.n}</li>`).join('')}</ul><p><a href="../findings as-is/application-inventory.csv">Inventario AS-IS</a></p>`}p.innerHTML=h}
function opts(id,lbl,v){const s=document.getElementById(id);s.innerHTML=`<option value="">${lbl}</option>`+v.map(x=>`<option>${x}</option>`).join('');s.onchange=()=>{if(s.value){sel=s.value;hl(s.value,id=='fa'?'a':'d');panel(s.value,id=='fa'?'a':'d')}}}
opts('fa','Aplicación AS-IS',D.apps);opts('fd','Dominio TO-BE',D.domains.map(d=>d.id));
document.getElementById('q').oninput=e=>{const q=e.target.value.toLowerCase();Object.entries(A).forEach(([n,a])=>a.el.classList.toggle('off',q&&!n.includes(q)));Object.entries(O).forEach(([n,o])=>o.el.classList.toggle('off',q&&!(n+o.d.name).toLowerCase().includes(q)))};
document.getElementById('fk').onchange=e=>{const v=e.target.value;Object.values(O).forEach(o=>o.el.classList.toggle('off',v&&o.d.kind!=v));D.flows.forEach(f=>f.el.classList.toggle('off',v&&O[f.d].d.kind!=v))};
document.getElementById('sh').onchange=e=>D.tifs.forEach(t=>t.el.style.display=e.target.checked?'':'none');document.getElementById('rs').onclick=()=>{sel=null;hl(null);document.getElementById('panel').style.display='none';document.querySelectorAll('#side select').forEach(s=>s.value='');document.getElementById('q').value='';document.getElementById('sh').checked=false;D.tifs.forEach(t=>t.el.style.display='none');Object.values(A).forEach(a=>a.el.classList.remove('off'));D.flows.forEach(f=>f.el.classList.remove('on','off'));Object.values(O).forEach(o=>o.el.classList.remove('off'))};
document.getElementById('info').textContent=D.apps.length+' aplicaciones · '+D.domains.length+' dominios · '+D.flows.length+' flujos · '+D.tifs.length+' integraciones';</script></html>"""
    (TOBE / "to-be-landscape.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
    rows = "".join(f"<tr><td><a href='{d['folder']}/README.md'>{d['id']}</a></td><td>{esc(d['name'])}</td><td>{d['kind']}</td><td>{d['nreq']}</td><td>{esc(', '.join(f'{k}: {v}' for k, v in d['disp'].items()))}</td></tr>" for d in doms)
    kv = "".join(f"<div class=k><small>{esc(k)}</small><b>{esc(v)}</b></div>" for k, v in [("Dominios", cov["domains"]), ("Requisitos TO-BE", cov["tobe_requirements"]), ("Coverage accounted for", cov["coverage_accounted_for"]), ("Implementation readiness", cov["implementation_readiness"]), ("Integraciones TO-BE", cov["integrations"])])
    (TOBE / "modernization-progress.html").write_text(f"""<!doctype html><html lang=es><meta charset=utf-8><title>Progreso de modernización TO-BE</title><style>body{{font:14px system-ui,Arial;margin:0;background:#f5f7fa}}header{{background:#4a148c;color:#fff;padding:16px 26px}}main{{padding:18px 26px}}.k{{display:inline-block;background:#fff;border-radius:8px;padding:10px 16px;margin:4px;box-shadow:0 1px 3px #0002}}.k b{{display:block;font-size:18px}}table{{border-collapse:collapse;background:#fff;width:100%}}td,th{{border:1px solid #e5e7eb;padding:5px 8px;font-size:12.5px}}</style>
<header><h1>Progreso de modernización TO-BE (PROPOSED)</h1>Commit {COMMIT[:10]} · {TODAY}</header><main>{kv}<p>Functional preservation coverage: {esc(cov['functional_preservation_coverage'])}</p><p><a href='to-be-landscape.html'>Landscape TO-BE</a> · <a href='to-be-quality-gate.md'>Quality gate</a> · <a href='../findings as-is/discovery-progress.html'>Dashboard AS-IS</a></p>
<table><tr><th>Dominio</th><th>Nombre</th><th>Tipo</th><th>Requisitos</th><th>Disposiciones</th></tr>{rows}</table></main></html>""", encoding="utf-8")
    print("tobe landscape ok", len(flows))

if __name__ == "__main__":
    main()
