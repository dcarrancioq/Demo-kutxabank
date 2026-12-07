"""Interactive AS-IS landscape (self-contained SVG + vanilla JS; no network)."""
import collections

from common import APPS, APP_BY_ID, ASIS, COMMIT, TODAY, app_folder
from html_common import page
import publish_asis as P

LCSS = """
#wrap{display:grid;grid-template-columns:260px 1fr;gap:10px;padding:10px 14px}
#side{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px;max-height:calc(100vh - 90px);overflow:auto}
#side label{display:block;font-size:11px;color:var(--muted);margin-top:8px}#side select,#side input{width:100%}
#stage{position:relative;background:var(--card);border:1px solid var(--line);border-radius:8px;height:calc(100vh - 200px);min-height:420px;overflow:hidden;touch-action:none}#qinfo{font-size:11px;margin-top:4px;color:var(--muted)}#qinfo.none{color:#c0392b;font-weight:600}
#svg{width:100%;height:100%;cursor:grab;user-select:none}#svg.drag{cursor:grabbing}
.card rect.bg{fill:#fff;stroke:#8aa1bd;stroke-width:1.2}.card.sel rect.bg{stroke:#c0392b;stroke-width:3}.card.hl rect.bg{stroke:#1f5fa8;stroke-width:2.4;fill:#eef5ff}
.card.dim,.ext.dim,.edge.dim{opacity:.13}.card.hide,.ext.hide,.edge.hide{display:none}.card text{font-size:13.5px;fill:#16202c;pointer-events:none}
.card .t1{font-weight:700;font-size:15px}.card .t3{fill:#5b6878;font-size:13.5px}.card.match rect.bg{stroke:#d68910;stroke-width:3}
.band{fill:#f3f6fa;stroke:#e1e7ee}.band-t{font-size:12px;font-weight:700;fill:#38506e}
.edge{fill:none;stroke:#9fb2c8;stroke-width:1}.edge.hl{stroke:#1f5fa8;stroke-width:2.2;opacity:1}.edge.in.hl{stroke:#1e8449}
.edge.CODE_IMPORT{stroke-dasharray:none}.edge.DATA_FOREIGN_KEY{stroke-dasharray:4 3}.edge.EVENT_PUBLICATION{stroke-dasharray:1 3}.edge.EXTERNAL_INTEGRATION{stroke-dasharray:6 2}
.ext rect{fill:#e8f5e9;stroke:#5c9d67}.ext.db rect{fill:#fff4e0;stroke:#c88228}.ext.mw rect{fill:#efe8fb;stroke:#7d5ba6}.ext.hl rect{stroke-width:2.6}.ext text{font-size:13px;pointer-events:none}
#zoombar{position:absolute;right:10px;top:10px;display:flex;gap:4px;z-index:5}#legend{position:absolute;left:10px;bottom:8px;background:rgba(255,255,255,.92);border:1px solid var(--line);border-radius:6px;padding:6px 8px;font-size:11px}
#legend svg{vertical-align:middle}.pill{display:inline-block;margin:2px 3px 0 0;padding:1px 6px;border-radius:10px;background:#eef2f7;font-size:11px}
@media (max-width:820px){#wrap{grid-template-columns:1fr}#stage{height:70vh}}
"""

BODY = """<style>""" + LCSS + """</style>
<div class="stats" id="stats" style="padding:10px 14px 0"></div>
<div id="wrap"><div id="side">
<input type="search" id="q" placeholder="Buscar aplicación, sistema o tecnología" aria-label="Buscar"><div id="qinfo" role="status" aria-live="polite"></div>
<label>Profundidad de dependencias</label><select id="depth"><option value="1">Directas</option><option value="2">Dos niveles</option><option value="99">Transitivas</option></select>
<label>Dirección</label><select id="dir"><option value="both">Entrantes y salientes</option><option value="out">Sólo salientes</option><option value="in">Sólo entrantes</option></select>
<label>Capa bancaria</label><select id="f_layer"><option value="">Todas</option></select>
<label>Aplicación</label><select id="f_app"><option value="">Todas</option></select>
<label>Tecnología</label><select id="f_tech"><option value="">Todas</option></select>
<label>Tipo de integración (aristas)</label><select id="f_int"><option value="">Todos</option></select>
<label>Estado de descubrimiento / evidencia</label><select id="f_status"><option value="">Todos</option></select>
<label>Severidad mínima de findings</label><select id="f_sev"><option value="">Cualquiera</option><option>CRITICAL</option><option>HIGH</option><option>MEDIUM</option><option>LOW</option><option>INFORMATIONAL</option></select>
<label>Obsolescencia / dependencias vulnerables</label><select id="f_obs"><option value="">Todas</option><option value="1">Con findings TEC/SEC de dependencias</option></select>
<label>Base de datos compartida (FKs cruzadas)</label><select id="f_db"><option value="">Todas</option><option value="1">Con FKs a otras aplicaciones</option><option value="0">Sin FKs cruzadas</option></select>
<label>Acoplamiento (entrantes + salientes ≥)</label><input type="number" id="f_cpl" min="0" value="0">
<div style="margin-top:10px;display:flex;gap:6px"><button class="btn" id="reset">Restablecer</button></div>
<p class="muted" style="font-size:11px">Pasar el ratón (o pulsar una vez en táctil) resalta relaciones; clic fija la selección y abre el detalle. Rueda/pellizco o botones para zoom; arrastrar para desplazar.</p>
</div>
<div id="stage"><div id="zoombar"><button class="btn" id="zin" aria-label="Acercar">+</button><button class="btn" id="zout" aria-label="Alejar">−</button><button class="btn" id="zfit">Ajustar</button></div>
<svg id="svg" xmlns="http://www.w3.org/2000/svg"><g id="vp"><g id="bands"></g><g id="edges"></g><g id="nodes"></g></g></svg>
<div id="legend"><b>Aristas:</b> <svg width="30" height="8"><line x1="0" y1="4" x2="30" y2="4" stroke="#9fb2c8"/></svg> código/build <svg width="30" height="8"><line x1="0" y1="4" x2="30" y2="4" stroke="#9fb2c8" stroke-dasharray="4 3"/></svg> FK <svg width="30" height="8"><line x1="0" y1="4" x2="30" y2="4" stroke="#9fb2c8" stroke-dasharray="1 3"/></svg> evento <svg width="30" height="8"><line x1="0" y1="4" x2="30" y2="4" stroke="#9fb2c8" stroke-dasharray="6 2"/></svg> externa · <span style="color:#1f5fa8">azul</span> saliente, <span style="color:#1e8449">verde</span> entrante</div>
</div></div>
<aside id="detail"><button class="btn" id="dclose" style="float:right">Cerrar</button><div id="dbody"></div></aside>
<footer id="foot"></footer>"""

SCRIPT = r"""
const SEVR={CRITICAL:5,HIGH:4,MEDIUM:3,LOW:2,INFORMATIONAL:1};
const apps=DATA.apps,exts=DATA.exts,edges=DATA.edges;const N={};apps.forEach(a=>N[a.id]=a);exts.forEach(e=>N[e.id]=e);
document.getElementById('stats').innerHTML=DATA.stats.map(s=>`<div class="stat"><b>${esc(s[1])}</b><span>${esc(s[0])}</span></div>`).join('');
const layers=[...new Set(apps.map(a=>a.layer))];const CW=210,CH=96,GX=12,NC=3,COLS=3;const BW=NC*(CW+GX)+14;const bandsG=document.getElementById('bands'),nodesG=document.getElementById('nodes'),edgesG=document.getElementById('edges');
const NS='http://www.w3.org/2000/svg';function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
const colH=Array(COLS).fill(10);layers.forEach(L=>{const la=apps.filter(a=>a.layer===L);const rows=Math.ceil(la.length/NC);const h=rows*(CH+GX)+30;let c=colH.indexOf(Math.min(...colH));const bx=10+c*(BW+14),by=colH[c];
el('rect',{x:bx,y:by,width:BW,height:h,class:'band',rx:6},bandsG);const t=el('text',{x:bx+8,y:by+16,class:'band-t'},bandsG);t.textContent=L+' ('+la.length+')';
la.forEach((a,i)=>{a.x=bx+8+(i%NC)*(CW+GX);a.y=by+24+Math.floor(i/NC)*(CH+GX)});colH[c]+=h+12});
let y=Math.max(...colH)+6;const FW=COLS*(BW+14)-4;
const groups=[['db','Bases de datos'],['mw','Middleware, mensajería y plataforma'],['ext','Sistemas externos y repositorios']];
groups.forEach(([k,lab])=>{const ge=exts.filter(e=>e.group===k);if(!ge.length)return;const per=Math.floor((FW-16)/158);const rows=Math.ceil(ge.length/per);const h=rows*60+28;el('rect',{x:10,y:y,width:FW,height:h,class:'band',rx:6},bandsG);
const t=el('text',{x:18,y:y+16,class:'band-t'},bandsG);t.textContent=lab;ge.forEach((e,i)=>{e.x=18+(i%per)*158;e.y=y+22+Math.floor(i/per)*60;e.w=148;e.h=50});y+=h+10});
const W=FW+20,H=y;
function clip(t,txt,w){t.textContent=txt;if(t.getComputedTextLength()<=w)return;let lo=0,hi=txt.length;while(lo<hi){const m=(lo+hi+1)>>1;t.textContent=txt.slice(0,m)+'…';if(t.getComputedTextLength()<=w)lo=m;else hi=m-1}t.textContent=txt.slice(0,lo)+'…';const ti=el('title',{},t.parentNode);ti.textContent=txt}
function center(n){return n.w?[n.x+n.w/2,n.y+n.h/2]:[n.x+CW/2,n.y+CH/2]}
edges.forEach(e=>{const a=N[e.s],b=N[e.t];if(!a||!b)return;const [x1,y1]=center(a),[x2,y2]=center(b);const mx=(x1+x2)/2+(y1===y2?0:40);
e.el=el('path',{d:`M${x1},${y1} Q${mx},${(y1+y2)/2-30} ${x2},${y2}`,class:'edge '+e.type},edgesG);const tt=el('title',{},e.el);tt.textContent=`${e.s} → ${e.t} (${e.type}, ${e.n})`});
apps.forEach(a=>{const g=el('g',{class:'card',transform:`translate(${a.x},${a.y})`,tabindex:0,role:'button','aria-label':a.id+' '+a.name},nodesG);a.el=g;
el('rect',{class:'bg',width:CW,height:CH,rx:8},g);const sevc=a.maxsev?{CRITICAL:'#8e1b1b',HIGH:'#c0392b',MEDIUM:'#d68910',LOW:'#2e86c1',INFORMATIONAL:'#7f8c8d'}[a.maxsev]:'#1e8449';el('rect',{width:6,height:CH,rx:3,fill:sevc},g);
const tx=(txt,yy,c)=>{const t=el('text',{x:12,y:yy,class:c},g);clip(t,txt,CW-18)};
tx(a.id,16,'t1');tx(a.name,31,'t2');tx(a.tech,46,'t3');tx(a.layer+' · '+a.status,60,'t3');tx(`Req ${a.reqs} · Integr ${a.ints} · Find ${a.nf}`,75,'t3');tx(`Críticos ${a.crit} · High ${a.high} · Med ${a.med}`,89,'t3')});
exts.forEach(e=>{const g=el('g',{class:'ext '+e.group,transform:`translate(${e.x},${e.y})`,tabindex:0,role:'button','aria-label':e.name},nodesG);e.el=g;el('rect',{width:e.w,height:e.h,rx:e.group==='db'?14:6},g);
const t=el('text',{x:6,y:18},g);clip(t,e.id,e.w-12);const t2=el('text',{x:6,y:34},g);clip(t2,e.name,e.w-12)});
// adjacency
const OUT={},IN={};edges.forEach(e=>{(OUT[e.s]=OUT[e.s]||[]).push(e);(IN[e.t]=IN[e.t]||[]).push(e)});
function reach(id,depth,dir){const nodes=new Set([id]),es=new Set();let fr=[id];for(let d=0;d<depth&&fr.length;d++){const nx=[];fr.forEach(n=>{if(dir!=='in')(OUT[n]||[]).forEach(e=>{if(!e.el.classList.contains('hide')){es.add(e);if(!nodes.has(e.t)){nodes.add(e.t);nx.push(e.t)}}});if(dir!=='out')(IN[n]||[]).forEach(e=>{if(!e.el.classList.contains('hide')){es.add(e);if(!nodes.has(e.s)){nodes.add(e.s);nx.push(e.s)}}})});fr=nx.filter(n=>N[n]&&!N[n].w)}return {nodes,es}}
let sel=null,hov=null;
function paint(){const id=hov||sel;const all=[...apps,...exts];all.forEach(n=>n.el.classList.remove('hl','dim','sel'));edges.forEach(e=>e.el&&e.el.classList.remove('hl','dim','in'));
if(sel&&N[sel])N[sel].el.classList.add('sel');if(!id)return;const r=reach(id,+depth.value,dir.value);all.forEach(n=>n.el.classList.add(r.nodes.has(n.id)?'hl':'dim'));
edges.forEach(e=>{if(!e.el)return;if(r.es.has(e)){e.el.classList.add('hl');if(r.nodes.has(e.t)&&e.t===id)e.el.classList.add('in')}else e.el.classList.add('dim')})}
function detail(id){const n=N[id];if(!n)return;let h;if(n.w){h=`<h3>${esc(n.id)}</h3><p>${esc(n.name)}</p><dl><dt>Tipo</dt><dd>${esc(n.kind)}</dd><dt>Estado</dt><dd>${esc(n.status)}</dd><dt>Aplicaciones</dt><dd>${(n.apps||[]).map(a=>`<a href="#" data-go="${a}">${a}</a>`).join(', ')}</dd><dt>Evidencias</dt><dd>${esc((n.evidence||[]).join(', '))}</dd></dl>`}
else{const o=(OUT[id]||[]).map(e=>`<a href="#" data-go="${e.t}">${esc(e.t)}</a> <span class="pill">${esc(e.type)} ×${e.n}</span>`).join('<br>'),i=(IN[id]||[]).map(e=>`<a href="#" data-go="${e.s}">${esc(e.s)}</a> <span class="pill">${esc(e.type)} ×${e.n}</span>`).join('<br>');
h=`<h3>${esc(n.id)} ${esc(n.name)}</h3><p class="muted">${esc(n.desc)}</p><dl><dt>Capa</dt><dd>${esc(n.layer)}</dd><dt>Tipo</dt><dd>${esc(n.type)}</dd><dt>Tecnología</dt><dd>${esc(n.tech)}</dd><dt>Descubrimiento</dt><dd>${esc(n.status)} (iteración ${n.iter})</dd>
<dt>Evidencia</dt><dd>${esc(n.evstatus)}</dd><dt>Requisitos</dt><dd>${n.reqs} (${esc(n.reqtypes)})</dd><dt>Findings</dt><dd>${n.nf} · ${esc(n.sevs)}</dd><dt>Ficheros / LOC</dt><dd>${n.files} / ${n.loc}</dd><dt>Endpoints</dt><dd>${n.endpoints}</dd><dt>Tablas</dt><dd>${n.tables} (FKs cruzadas ${n.xfk})</dd>
<dt>Jobs / COB</dt><dd>${n.jobs} / ${n.cob}</dd><dt>Eventos</dt><dd>${n.events}</dd><dt>Externos</dt><dd>${(n.externals||[]).map(x=>`<a href="#" data-go="${x}">${esc(x)}</a>`).join(', ')||'—'}</dd><dt>Salientes</dt><dd>${o||'—'}</dd><dt>Entrantes</dt><dd>${i||'—'}</dd>
<dt>Top findings</dt><dd>${n.top.map(f=>`<span class="sev ${f[1]}">${f[1]}</span> ${esc(f[0])} ${esc(f[2])}`).join('<br>')||'—'}</dd>
<dt>Artefactos</dt><dd><a href="${n.dir}/README.md">README</a> · <a href="${n.dir}/SDD-AS-IS-${n.id}.docx">SDD DOCX</a> · <a href="${n.dir}/findings-${n.id}.html">Findings HTML</a> · <a href="${n.dir}/requirements.csv">Requisitos</a> · <a href="${n.dir}/assessment-checklist.csv">Checklist</a> · <a href="${n.dir}/requirements.jsonl">Requisitos JSONL</a> · <a href="${n.dir}/evidence.json">Evidencias JSON</a> · <a href="${n.dir}/data-dictionary.json">Diccionario JSON</a> · <a href="${n.dir}/integration-catalogue.json">Integraciones JSON</a></dd></dl>`}
dbody.innerHTML=h;detailEl.classList.add('on')}
const detailEl=document.getElementById('detail');dclose.onclick=()=>{detailEl.classList.remove('on');sel=null;paint()};
dbody.onclick=e=>{const a=e.target.closest('[data-go]');if(a){e.preventDefault();sel=a.dataset.go;paint();detail(sel)}};
let touch=false;[...apps,...exts].forEach(n=>{n.el.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'){hov=n.id;paint()}});n.el.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'){hov=null;paint()}});
n.el.addEventListener('click',e=>{e.stopPropagation();sel=n.id;hov=null;paint();detail(n.id)});n.el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();sel=n.id;paint();detail(n.id)}})});
// filters
function fill(id,vals){const s=document.getElementById(id);vals.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;s.appendChild(o)})}
fill('f_layer',layers);fill('f_app',apps.map(a=>a.id+' '+a.name));fill('f_tech',[...new Set(apps.map(a=>a.techkey))]);fill('f_int',[...new Set(edges.map(e=>e.type))]);fill('f_status',[...new Set(apps.map(a=>a.status+' / '+a.evstatus))]);
function apply(){const q=document.getElementById('q').value.toLowerCase();const L=f_layer.value,AP=f_app.value.split(' ')[0],T=f_tech.value,I=f_int.value,ST=f_status.value,SV=f_sev.value,OB=f_obs.value,DB=f_db.value,CP=+f_cpl.value||0;
apps.forEach(a=>{const ok=(!L||a.layer===L)&&(!AP||a.id===AP)&&(!T||a.techkey===T)&&(!ST||(a.status+' / '+a.evstatus)===ST)&&(!SV||(a.maxsev&&SEVR[a.maxsev]>=SEVR[SV]))&&(!OB||a.obs)&&(!DB||(DB==='1'?a.xfk>0:a.xfk===0))&&(a.cin+a.cout>=CP);
a.el.classList.toggle('hide',!ok);a.el.classList.toggle('match',!!q&&ok&&(a.id+' '+a.name+' '+a.tech+' '+a.layer+' '+(a.kw||'')).toLowerCase().includes(q))});
exts.forEach(e=>{e.el.classList.toggle('match',!!q&&(e.id+' '+e.name+' '+(e.kw||'')).toLowerCase().includes(q));e.el.style.outline=''});
const appHidden=id=>!N[id].w&&N[id].el.classList.contains('hide');
edges.forEach(e=>{if(!e.el)return;e.el.classList.toggle('hide',!!(I&&e.type!==I)||appHidden(e.s)||appHidden(e.t))});
const nof=!L&&!AP&&!T&&!ST&&!SV&&!OB&&!DB&&!CP&&!I;exts.forEach(e=>{const vis=nof||[...(IN[e.id]||[]),...(OUT[e.id]||[])].some(x=>x.el&&!x.el.classList.contains('hide'));e.el.classList.toggle('hide',!vis)});
edges.forEach(e=>{if(e.el&&!e.el.classList.contains('hide')&&(N[e.s].el.classList.contains('hide')||N[e.t].el.classList.contains('hide')))e.el.classList.add('hide')});
exts.forEach(e=>{if(e.el.classList.contains('hide'))e.el.classList.remove('match');if(e.el.classList.contains('match'))e.el.querySelector('rect').setAttribute('stroke-width','3');else e.el.querySelector('rect').removeAttribute('stroke-width')});
const nm=[...apps,...exts].filter(n=>n.el.classList.contains('match')).length,qi=document.getElementById('qinfo');qi.className=q&&!nm?'none':'';qi.textContent=q?(nm?nm+' coincidencia'+(nm>1?'s':'')+' resaltada'+(nm>1?'s':''):'Sin resultados para «'+document.getElementById('q').value+'»'):'';paint()}
['q','f_layer','f_app','f_tech','f_int','f_status','f_sev','f_obs','f_db','f_cpl'].forEach(i=>document.getElementById(i).addEventListener('input',apply));depth.oninput=paint;dir.oninput=paint;
// zoom & pan (mouse, wheel, touch pinch)
const svg=document.getElementById('svg'),vp=document.getElementById('vp');let s=1,tx=0,ty=0;function setT(){vp.setAttribute('transform',`translate(${tx},${ty}) scale(${s})`)}
function sizeStage(){const st=document.getElementById('stage'),top=st.getBoundingClientRect().top+window.scrollY;st.style.height=Math.max(420,window.innerHeight-top-12)+'px';document.getElementById('side').style.maxHeight=st.style.height}
function fit(){const r=svg.getBoundingClientRect();s=Math.min(r.width/W,r.height/H)*0.98;tx=(r.width-W*s)/2;ty=6;setT()}
function zoomAt(f,cx,cy){const ns=Math.max(0.2,Math.min(4,s*f));tx=cx-(cx-tx)*ns/s;ty=cy-(cy-ty)*ns/s;s=ns;setT()}
svg.addEventListener('wheel',e=>{e.preventDefault();const r=svg.getBoundingClientRect();zoomAt(e.deltaY<0?1.12:1/1.12,e.clientX-r.left,e.clientY-r.top)},{passive:false});
zin.onclick=()=>{const r=svg.getBoundingClientRect();zoomAt(1.25,r.width/2,r.height/2)};zout.onclick=()=>{const r=svg.getBoundingClientRect();zoomAt(0.8,r.width/2,r.height/2)};zfit.onclick=fit;
const pts=new Map();let last=null,pinch=null,moved=false;
svg.addEventListener('pointerdown',e=>{pts.set(e.pointerId,[e.clientX,e.clientY]);moved=false;if(pts.size===1){last=[e.clientX,e.clientY];svg.classList.add('drag')}if(pts.size===2){const p=[...pts.values()];pinch=Math.hypot(p[0][0]-p[1][0],p[0][1]-p[1][1])}});
svg.addEventListener('pointermove',e=>{if(!pts.has(e.pointerId))return;if(e.pointerType==='mouse'&&e.buttons===0){up(e);return}pts.set(e.pointerId,[e.clientX,e.clientY]);if(pts.size===2&&pinch){const p=[...pts.values()];const d=Math.hypot(p[0][0]-p[1][0],p[0][1]-p[1][1]);const r=svg.getBoundingClientRect();zoomAt(d/pinch,(p[0][0]+p[1][0])/2-r.left,(p[0][1]+p[1][1])/2-r.top);pinch=d;moved=true;return}
if(last){const dx=e.clientX-last[0],dy=e.clientY-last[1];if(Math.abs(dx)+Math.abs(dy)>3)moved=true;if(moved){tx+=dx;ty+=dy;setT();last=[e.clientX,e.clientY]}}});
function up(e){pts.delete(e.pointerId);if(pts.size<2)pinch=null;if(!pts.size){last=null;svg.classList.remove('drag')}}window.addEventListener('pointerup',up);window.addEventListener('pointercancel',up);svg.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'&&e.buttons===0)up(e)});window.addEventListener('blur',()=>{pts.clear();pinch=null;last=null;svg.classList.remove('drag')});
svg.addEventListener('click',e=>{if(moved){e.stopPropagation();return}if(e.target===svg||e.target.classList.contains('band')){sel=null;hov=null;paint();detailEl.classList.remove('on')}},true);
reset.onclick=()=>{['q','f_layer','f_app','f_tech','f_int','f_status','f_sev','f_obs','f_db'].forEach(i=>document.getElementById(i).value='');f_cpl.value=0;depth.value='1';dir.value='both';sel=null;hov=null;detailEl.classList.remove('on');apply();fit()};
document.addEventListener('keydown',e=>{if(e.key==='Escape'){sel=null;paint();detailEl.classList.remove('on')}});
document.getElementById('foot').innerHTML=esc(DATA.footer);window.addEventListener('resize',()=>{sizeStage();fit()});sizeStage();apply();fit();
"""


def build():
    apps = []
    for a in APPS:
        aid = a[0]
        c = P.CTX[aid]
        fs = collections.Counter(f["severity"] for f in P.FND[aid])
        maxsev = next((s for s in P.SEV_ORDER if fs[s]), None)
        rq = collections.Counter(r["type"] for r in P.REQ[aid])
        nev = sum(1 for r in P.REQ[aid] if r["evidence_ids"])
        obs = any(f["category"] in ("TEC",) or "vulnerabilidad" in f["title"] for f in P.FND[aid])
        apps.append({"id": aid, "name": a[2], "layer": a[3], "type": a[4], "desc": a[5], "tech": P.main_tech(aid), "techkey": P.main_tech(aid).split(" · ")[0],
                     "status": "ANALYZED", "iter": P.D["applications"][aid]["iteration"],
                     "evstatus": "CONFIRMED" if nev == len(P.REQ[aid]) else f"PARCIAL ({nev}/{len(P.REQ[aid])})",
                     "reqs": len(P.REQ[aid]), "reqtypes": ", ".join(f"{k} {v}" for k, v in rq.most_common()), "ints": c["endpoints"] + len(c["externals"]) + c["events"],
                     "nf": len(P.FND[aid]), "crit": fs["CRITICAL"], "high": fs["HIGH"], "med": fs["MEDIUM"], "maxsev": maxsev,
                     "sevs": ", ".join(f"{k} {fs[k]}" for k in P.SEV_ORDER if fs[k]) or "sin findings",
                     "top": [[f["finding_id"], f["severity"], f["title"]] for f in sorted(P.FND[aid], key=lambda f: P.SEV_ORDER.index(f["severity"]))[:5]],
                     "files": c["files"], "loc": c["loc_prod"], "endpoints": c["endpoints"], "tables": c["tables"], "xfk": len(c["cross_fk"]), "jobs": c["jobs"],
                     "cob": c["cob_steps"], "events": c["events"], "externals": c["externals"], "cin": len(c["in"]), "cout": len(c["out"]), "obs": obs,
                     "kw": a[5] + " " + " ".join(c["externals"]) + " " + " ".join(c["modules"]),
                     "dir": app_folder(aid).replace(" ", "%20")})
    exts = []
    for k, v in P.EXTS.items():
        grp = "db" if k in ("EXT-RDBMS", "EXT-QUARTZ-STORE") or "RDBMS" in k else ("mw" if any(x in k for x in ("KAFKA", "ACTIVEMQ", "S3", "SMTP", "OTEL", "LOCALSTACK", "PROXY")) else "ext")
        exts.append({"id": k, "name": v["name"], "kind": v["kind"], "kw": v["kind"], "group": grp, "apps": v.get("apps", []), "evidence": v["evidence"],
                     "status": "NOT_ACCESSIBLE" if v["kind"] == "EXTERNAL_APPLICATION" else "REFERENCED (evidencia en código/configuración)"})
    agg = collections.defaultdict(int)
    for d in P.DEPS:
        agg[(d["source"], d["target"], d["type"])] += d["count"] or 1
    for e in exts:
        for ap in e["apps"]:
            if (ap, e["id"], "EXTERNAL_INTEGRATION") not in agg and not any(k[0] == ap and k[1] == e["id"] for k in agg):
                agg[(ap, e["id"], "EXTERNAL_INTEGRATION")] += 1
    edges = [{"s": s, "t": t, "type": ty, "n": n} for (s, t, ty), n in agg.items() if s != t]
    sev = collections.Counter(f["severity"] for f in P.A["findings"])
    data = {"apps": apps, "exts": exts, "edges": edges,
            "stats": [["Aplicaciones lógicas", len(apps)], ["Sistemas externos / plataforma", len(exts)], ["Dependencias materiales / total", f"{sum(1 for d in P.DEPS if d['material'])} / {len(P.DEPS)}"],
                      ["Requisitos AS-IS", len(P.R)], ["Findings", len(P.A["findings"])], ["Críticos", sev["CRITICAL"]], ["High", sev["HIGH"]], ["Medium", sev["MEDIUM"]],
                      ["Iteraciones", len(P.D["iterations"])], ["Convergencia", "sí" if P.D["converged"] else "no"]],
            "footer": f"apache/fineract@{COMMIT[:12]} · generado {TODAY} · análisis estático. Sistemas externos NOT_ACCESSIBLE no se han analizado internamente."}
    html = page("Landscape AS-IS — Apache Fineract", "Aplicaciones lógicas por capa bancaria, dependencias, bases de datos, middleware y sistemas externos", BODY, data, SCRIPT)
    (ASIS / "as-is-landscape.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
    print("ok")
