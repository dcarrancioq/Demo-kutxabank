"""Interactive AS-IS landscape (self-contained SVG + vanilla JS; no network)."""
import collections

from common import APPS, APP_BY_ID, ASIS, COMMIT, TODAY, app_folder
from html_common import page
import publish_asis as P

LCSS = """
header{background:linear-gradient(115deg,#0b1220 0%,#1e1b4b 45%,#155e75 100%);padding:18px 22px 16px;position:relative;overflow:hidden}
header:after{content:"";position:absolute;right:-60px;top:-80px;width:340px;height:340px;border-radius:50%;background:radial-gradient(circle,rgba(99,102,241,.45),transparent 65%)}
header h1{font-size:21px;letter-spacing:-.01em}header p{color:#c7d2fe}
body{background:#eef2f8}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(132px,1fr));gap:10px;margin:0}
.stat{position:relative;background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:10px 14px 10px 16px;box-shadow:0 1px 2px rgba(15,23,42,.05),0 6px 18px -10px rgba(15,23,42,.18);overflow:hidden}
.stat:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--k)}
.stat b{font-size:21px;letter-spacing:-.02em;color:#0f172a}.stat.long b{font-size:14px;line-height:1.25;padding:3px 0 2px}.stat span{font-size:11px;color:#64748b;font-weight:500}
#wrap{display:grid;grid-template-columns:286px 1fr;gap:12px;padding:12px 14px}
#side{background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:12px;max-height:calc(100vh - 90px);overflow:auto;box-shadow:0 8px 24px -14px rgba(15,23,42,.25)}
#side .sec{border:1px solid #eef2f7;background:#f8fafc;border-radius:12px;padding:8px 10px 10px;margin-bottom:10px}
#side h4{margin:0 0 2px;font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:#4f46e5}
#side label{display:block;font-size:11px;color:#475569;font-weight:600;margin-top:8px}
#side select,#side input{width:100%;border:1px solid #cbd5e1;border-radius:9px;padding:6px 8px;background:#fff;transition:border-color .15s,box-shadow .15s}
#side select:focus,#side input:focus{outline:none;border-color:#6366f1;box-shadow:0 0 0 3px rgba(99,102,241,.18)}
#side input[type=search]{padding-left:28px;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' fill='none' stroke='%2364748b' stroke-width='2'%3E%3Ccircle cx='6' cy='6' r='4.5'/%3E%3Cpath d='m9.5 9.5 3.5 3.5'/%3E%3C/svg%3E") no-repeat 9px 50%}
#side .hint{font-size:11px;line-height:1.5}
#qinfo{font-size:11px;margin-top:5px;color:#4f46e5;font-weight:600}#qinfo.none{color:#dc2626}
.btn{border:1px solid #cbd5e1;border-radius:9px;background:#fff;padding:5px 11px;font-weight:600;color:#1e293b;transition:all .15s}
.btn:hover{background:#eef2ff;border-color:#a5b4fc;color:#3730a3}
#reset{width:100%;background:linear-gradient(90deg,#4f46e5,#7c3aed);color:#fff;border:0;padding:8px}#reset:hover{filter:brightness(1.08);color:#fff}
#stage{position:relative;border:1px solid #e2e8f0;border-radius:16px;height:calc(100vh - 200px);min-height:420px;overflow:hidden;touch-action:none;
background:radial-gradient(circle at 1px 1px,#d8dee9 1px,transparent 0) 0 0/22px 22px,linear-gradient(180deg,#fbfcfe,#f3f6fb);box-shadow:inset 0 1px 0 #fff,0 10px 30px -18px rgba(15,23,42,.35)}
#svg{width:100%;height:100%;cursor:grab;user-select:none}#svg.drag{cursor:grabbing}
.band{fill-opacity:.055;stroke-opacity:.35;stroke-width:1.2}.band-t{font-size:12px;font-weight:700;fill:#fff;letter-spacing:.02em}.band-p{pointer-events:none}
.card{cursor:pointer}.card rect.bg{fill:#fff;stroke:#cbd5e1;stroke-width:1.2;filter:drop-shadow(0 2px 3px rgba(15,23,42,.10)) drop-shadow(0 8px 14px rgba(15,23,42,.07));transition:stroke .15s}
.card:hover rect.bg,.card:focus rect.bg{stroke:#6366f1}.card:focus{outline:none}
.card.hl rect.bg{stroke:#2563eb!important;stroke-width:2.8;fill:#f5f8ff}
.card.sel rect.bg{stroke:#e11d48!important;stroke-width:3.4;filter:drop-shadow(0 0 10px rgba(225,29,72,.45))}
.card.match rect.bg{stroke:#f59e0b!important;stroke-width:3.4;filter:drop-shadow(0 0 10px rgba(245,158,11,.6))}
.card.dim,.ext.dim{opacity:.16}.edge.dim{opacity:.04}.card.hide,.ext.hide,.edge.hide{display:none}
.card text{pointer-events:none;fill:#0f172a}.card .t1{font-weight:800;font-size:13px;fill:#fff;letter-spacing:.03em}
.card .t2{font-weight:700;font-size:14.5px}.card .t3{fill:#475569;font-size:12.5px}.card .t3m{fill:#334155;font-size:12px;font-weight:600;font-variant-numeric:tabular-nums}
.card .chip-t{font-size:9.5px;font-weight:800;fill:#fff;letter-spacing:.05em}.card .hd2{pointer-events:none}
.edge{fill:none;stroke:#94a3b8;stroke-width:1.1;opacity:.24;transition:opacity .15s}
.edge.hl{stroke:#2563eb!important;stroke-width:2.6;opacity:1;stroke-dasharray:7 5!important;animation:flow .9s linear infinite}
.edge.in.hl{stroke:#16a34a!important}@keyframes flow{to{stroke-dashoffset:-24}}
.edge.CODE_IMPORT{stroke:#64748b}.edge.BUILD_MODULE{stroke:#0ea5e9;stroke-dasharray:8 3}.edge.DATA_FOREIGN_KEY{stroke:#d97706;stroke-dasharray:4 3}
.edge.EVENT_PUBLICATION{stroke:#7c3aed;stroke-dasharray:1 3}.edge.EXTERNAL_INTEGRATION{stroke:#059669;stroke-dasharray:6 2}.edge.RUNTIME_INFRASTRUCTURE{stroke:#db2777;stroke-dasharray:2 4}
.ext{cursor:pointer}.ext rect{fill:#fff;stroke-width:1.4;filter:drop-shadow(0 2px 4px rgba(15,23,42,.08))}.ext:focus{outline:none}
.ext.hl rect{stroke-width:2.8;fill:#f5f8ff}.ext.sel rect{stroke:#e11d48!important;stroke-width:3}.ext.match rect{stroke:#f59e0b!important;stroke-width:3.2;filter:drop-shadow(0 0 8px rgba(245,158,11,.6))}
.ext text{pointer-events:none}.ext .e1{font-size:12.5px;font-weight:700;fill:#0f172a}.ext .e2{font-size:12px;fill:#475569}.ext .ic{font-size:13px;fill:#fff;text-anchor:middle;font-weight:700}
#zoombar{position:absolute;right:12px;top:12px;display:flex;gap:4px;z-index:5;background:rgba(255,255,255,.85);backdrop-filter:blur(6px);padding:4px;border-radius:12px;border:1px solid #e2e8f0;box-shadow:0 6px 16px -10px rgba(15,23,42,.4)}
#zoombar .btn{min-width:32px}
#legend{position:absolute;left:12px;bottom:12px;display:flex;flex-wrap:wrap;gap:4px;align-items:center;max-width:calc(100% - 250px);background:rgba(255,255,255,.88);backdrop-filter:blur(6px);border:1px solid #e2e8f0;border-radius:12px;padding:6px 8px;font-size:11px;box-shadow:0 6px 16px -10px rgba(15,23,42,.4)}
#legend b{margin-right:4px;color:#334155}#legend svg{vertical-align:middle;margin-right:4px}
#legend .lg{border:1px solid transparent;background:transparent;border-radius:8px;padding:2px 6px;cursor:pointer;font-size:11px;color:#334155}
#legend .lg:hover{background:#eef2ff}#legend .lg.on{background:#eef2ff;border-color:#a5b4fc;color:#3730a3;font-weight:700}
#legend .lgh{margin-left:6px;color:#64748b}#legend .lgh i{display:inline-block;width:10px;height:3px;border-radius:2px;margin:0 3px 2px 4px;vertical-align:middle}
#mini{position:absolute;right:12px;bottom:12px;width:220px;height:150px;background:rgba(255,255,255,.9);border:1px solid #e2e8f0;border-radius:12px;box-shadow:0 6px 16px -10px rgba(15,23,42,.4);cursor:crosshair}
#mini use{pointer-events:none}#mview{fill:rgba(99,102,241,.12);stroke:#4f46e5;stroke-width:2.5;vector-effect:non-scaling-stroke}
#tip{position:absolute;left:0;top:0;z-index:8;max-width:310px;pointer-events:none;opacity:0;transition:opacity .12s;background:rgba(15,23,42,.94);color:#e2e8f0;border-radius:12px;padding:9px 12px;font-size:11.5px;box-shadow:0 12px 30px -10px rgba(0,0,0,.5)}
#tip.on{opacity:1}#tip b{display:block;color:#fff;font-size:12.5px;margin-bottom:2px}#tip span{display:block;color:#a5b4fc;margin-bottom:4px}#tip em{display:block;font-style:normal}#tip i{display:block;margin-top:5px;color:#94a3b8;font-size:10.5px}
#detail{width:min(500px,100%);border-left:0;border-radius:18px 0 0 18px;box-shadow:-20px 0 50px -20px rgba(15,23,42,.45);padding:0 0 18px}
#detail #dclose{position:absolute;top:14px;right:14px;float:none!important;z-index:2;background:rgba(255,255,255,.2);color:#fff;border-color:rgba(255,255,255,.4)}
#detail h3{margin:0;padding:20px 96px 16px 18px;background:linear-gradient(115deg,#1e1b4b,#4338ca 60%,#0e7490);color:#fff;font-size:17px;line-height:1.3}
#detail h3+p{margin:0;padding:10px 18px;background:#f8fafc;border-bottom:1px solid #e2e8f0}
#detail dl{padding:12px 18px;grid-template-columns:140px 1fr;gap:7px 10px}#detail dt{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#64748b;padding-top:1px}
#detail dd{font-size:12.5px}#detail a{color:#4338ca;font-weight:600;text-decoration:none}#detail a:hover{text-decoration:underline}
.pill{display:inline-block;margin:2px 3px 0 0;padding:1px 7px;border-radius:10px;background:#eef2ff;color:#3730a3;font-size:10.5px;font-weight:600}
@media (max-width:820px){#wrap{grid-template-columns:1fr}#stage{height:70vh}#mini{display:none}#legend{max-width:calc(100% - 24px)}}
"""

BODY = """<style>""" + LCSS + """</style>
<div class="stats" id="stats" style="padding:10px 14px 0"></div>
<div id="wrap"><div id="side">
<div class="sec"><h4>Buscar</h4><input type="search" id="q" placeholder="Buscar aplicación, sistema o tecnología" aria-label="Buscar"><div id="qinfo" role="status" aria-live="polite"></div></div>
<div class="sec"><h4>Relaciones</h4><label>Profundidad de dependencias</label><select id="depth"><option value="1">Directas</option><option value="2">Dos niveles</option><option value="99">Transitivas</option></select>
<label>Dirección</label><select id="dir"><option value="both">Entrantes y salientes</option><option value="out">Sólo salientes</option><option value="in">Sólo entrantes</option></select></div>
<div class="sec"><h4>Filtros</h4><label>Capa bancaria</label><select id="f_layer"><option value="">Todas</option></select>
<label>Aplicación</label><select id="f_app"><option value="">Todas</option></select>
<label>Tecnología</label><select id="f_tech"><option value="">Todas</option></select>
<label>Tipo de integración (aristas)</label><select id="f_int"><option value="">Todos</option></select>
<label>Estado de descubrimiento / evidencia</label><select id="f_status"><option value="">Todos</option></select>
<label>Severidad mínima de findings</label><select id="f_sev"><option value="">Cualquiera</option><option>CRITICAL</option><option>HIGH</option><option>MEDIUM</option><option>LOW</option><option>INFORMATIONAL</option></select>
<label>Obsolescencia / dependencias vulnerables</label><select id="f_obs"><option value="">Todas</option><option value="1">Con findings TEC/SEC de dependencias</option></select>
<label>Base de datos compartida (FKs cruzadas)</label><select id="f_db"><option value="">Todas</option><option value="1">Con FKs a otras aplicaciones</option><option value="0">Sin FKs cruzadas</option></select>
<label>Acoplamiento (entrantes + salientes ≥)</label><input type="number" id="f_cpl" min="0" value="0"></div>
<button class="btn" id="reset">Restablecer</button>
<p class="muted hint">Pasar el ratón (o pulsar una vez en táctil) resalta relaciones; clic fija la selección y abre el detalle. Rueda/pellizco o botones para zoom; arrastrar para desplazar. Los tipos de la leyenda filtran las aristas; el minimapa permite saltar a cualquier zona.</p>
</div>
<div id="stage"><div id="zoombar"><button class="btn" id="zin" aria-label="Acercar">+</button><button class="btn" id="zout" aria-label="Alejar">−</button><button class="btn" id="zfit">Ajustar</button></div>
<svg id="svg" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="gloss" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".12"/></linearGradient></defs><g id="vp"><g id="bands"></g><g id="edges"></g><g id="nodes"></g></g></svg>
<svg id="mini" xmlns="http://www.w3.org/2000/svg" aria-label="Minimapa"></svg>
<div id="legend"></div><div id="tip" role="tooltip"></div>
</div></div>
<aside id="detail"><button class="btn" id="dclose" style="float:right">Cerrar</button><div id="dbody"></div></aside>
<footer id="foot"></footer>"""

SCRIPT = r"""
const SEVR={CRITICAL:5,HIGH:4,MEDIUM:3,LOW:2,INFORMATIONAL:1};
const apps=DATA.apps,exts=DATA.exts,edges=DATA.edges;const N={};apps.forEach(a=>N[a.id]=a);exts.forEach(e=>N[e.id]=e);
const PAL=['#4f46e5','#0891b2','#7c3aed','#db2777','#ea580c','#16a34a','#2563eb','#ca8a04','#0d9488','#9333ea','#dc2626','#475569','#0284c7'];
document.getElementById('stats').innerHTML=DATA.stats.map((s,i)=>`<div class="stat${String(s[1]).length>11?' long':''}" style="--k:${PAL[i%PAL.length]}"><b>${esc(s[1])}</b><span>${esc(s[0])}</span></div>`).join('');
const layers=[...new Set(apps.map(a=>a.layer))];const CW=236,CH=118,GX=14,NC=3,COLS=3;const BW=NC*(CW+GX)+18;const bandsG=document.getElementById('bands'),nodesG=document.getElementById('nodes'),edgesG=document.getElementById('edges');
const NS='http://www.w3.org/2000/svg';function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
const LC={};layers.forEach((L,i)=>LC[L]=PAL[i%PAL.length]);
function bandPill(x,y,label,c0){const g=el('g',{class:'band-p',transform:`translate(${x},${y})`},bandsG);const r=el('rect',{height:22,rx:11,fill:c0},g);const t=el('text',{x:11,y:15,class:'band-t'},g);t.textContent=label;r.setAttribute('width',t.getComputedTextLength()+22)}
const colH=Array(COLS).fill(10);layers.forEach(L=>{const la=apps.filter(a=>a.layer===L);const rows=Math.ceil(la.length/NC);const h=rows*(CH+GX)+44;let c=colH.indexOf(Math.min(...colH));const bx=10+c*(BW+18),by=colH[c];const c0=LC[L];
el('rect',{x:bx,y:by,width:BW,height:h,class:'band',rx:16,style:`fill:${c0};stroke:${c0}`},bandsG);bandPill(bx+10,by+9,L+' · '+la.length,c0);
la.forEach((a,i)=>{a.color=c0;a.x=bx+9+(i%NC)*(CW+GX);a.y=by+40+Math.floor(i/NC)*(CH+GX)});colH[c]+=h+16});
let y=Math.max(...colH)+6;const FW=COLS*(BW+18)-8;
const groups=[['db','Bases de datos'],['mw','Middleware, mensajería y plataforma'],['ext','Sistemas externos y repositorios']];
const GC={db:'#d97706',mw:'#7c3aed',ext:'#059669',asis:'#64748b'},GI={db:'DB',mw:'⇄',ext:'↗',asis:'AS'};
groups.forEach(([k,lab])=>{const ge=exts.filter(e=>e.group===k);if(!ge.length)return;const EW=176,EH=56;const per=Math.floor((FW-20)/(EW+10));const rows=Math.ceil(ge.length/per);const h=rows*(EH+10)+46;const c0=GC[k]||'#475569';
el('rect',{x:10,y:y,width:FW,height:h,class:'band',rx:16,style:`fill:${c0};stroke:${c0}`},bandsG);bandPill(20,y+9,lab+' · '+ge.length,c0);
ge.forEach((e,i)=>{e.x=20+(i%per)*(EW+10);e.y=y+40+Math.floor(i/per)*(EH+10);e.w=EW;e.h=EH});y+=h+14});
const W=FW+20,H=y;
function clip(t,txt,w){t.textContent=txt;if(t.getComputedTextLength()<=w)return;let lo=0,hi=txt.length;while(lo<hi){const m=(lo+hi+1)>>1;t.textContent=txt.slice(0,m)+'…';if(t.getComputedTextLength()<=w)lo=m;else hi=m-1}t.textContent=txt.slice(0,lo)+'…';const ti=el('title',{},t.parentNode);ti.textContent=txt}
function center(n){return n.w?[n.x+n.w/2,n.y+n.h/2]:[n.x+CW/2,n.y+CH/2]}
edges.forEach(e=>{const a=N[e.s],b=N[e.t];if(!a||!b)return;const [x1,y1]=center(a),[x2,y2]=center(b);const mx=(x1+x2)/2+(y1===y2?0:40);
e.el=el('path',{d:`M${x1},${y1} Q${mx},${(y1+y2)/2-30} ${x2},${y2}`,class:'edge '+e.type},edgesG);const tt=el('title',{},e.el);tt.textContent=`${e.s} → ${e.t} (${e.type}, ${e.n})`});
const SEVC={CRITICAL:'#7f1d1d',HIGH:'#dc2626',MEDIUM:'#d97706',LOW:'#2563eb',INFORMATIONAL:'#64748b'};
function cardLines(a){return [[a.name,'t2'],[a.tech,'t3'],[a.layer+' · '+a.status,'t3'],[`Req ${a.reqs} · Integr ${a.ints} · Find ${a.nf}`,'t3m'],[`Críticos ${a.crit} · High ${a.high} · Med ${a.med}`,'t3m']]}
function cardChip(a){return a.maxsev?[a.maxsev,SEVC[a.maxsev]]:['SIN FINDINGS','#16a34a']}
const HD=`M0,12 a12,12 0 0 1 12,-12 h${CW-24} a12,12 0 0 1 12,12 v16 h-${CW} z`;
apps.forEach(a=>{const g=el('g',{class:'card'+(DATA.view==='tobe'?' dom '+a.type:''),transform:`translate(${a.x},${a.y})`,tabindex:0,role:'button','aria-label':a.id+' '+a.name},nodesG);a.el=g;
el('rect',{class:'bg',width:CW,height:CH,rx:12,style:DATA.view==='tobe'?`stroke:${a.color}`:''},g);el('path',{class:'hd',d:HD,fill:a.color},g);el('path',{class:'hd2',d:HD,fill:'url(#gloss)'},g);
const idt=el('text',{x:12,y:19,class:'t1'},g);idt.textContent=a.id;
const [chipTxt,chipFill]=cardChip(a);const cr=el('rect',{y:6,height:16,rx:8,fill:chipFill,stroke:'rgba(255,255,255,.55)'},g);const ct=el('text',{y:17.5,class:'chip-t'},g);ct.textContent=chipTxt;const cw=ct.getComputedTextLength()+14;cr.setAttribute('x',CW-cw-7);cr.setAttribute('width',cw);ct.setAttribute('x',CW-cw-7+7);
cardLines(a).forEach(([txt,c],i)=>{const t=el('text',{x:12,y:[47,64,80,96,111][i],class:c},g);clip(t,txt,CW-22)})});
exts.forEach(e=>{const c0=GC[e.group]||'#475569';const g=el('g',{class:'ext '+e.group,transform:`translate(${e.x},${e.y})`,tabindex:0,role:'button','aria-label':e.name},nodesG);e.el=g;
el('rect',{width:e.w,height:e.h,rx:e.group==='db'?18:10,style:`stroke:${c0}`},g);el('circle',{cx:20,cy:e.h/2,r:12,fill:c0},g);const ic=el('text',{x:20,y:e.h/2+4.5,class:'ic'},g);ic.textContent=GI[e.group]||'•';
const t=el('text',{x:38,y:23,class:'e1'},g);clip(t,e.id,e.w-46);const t2=el('text',{x:38,y:40,class:'e2'},g);clip(t2,e.name,e.w-46)});
const stageEl=document.getElementById('stage'),tip=document.getElementById('tip');
function tipHtml(n){return n.w?`<b>${esc(n.id)}</b><span>${esc(n.name)}</span><em>${esc(n.kind)} · ${esc(n.status)}</em><i>Clic para fijar y ver el detalle</i>`:`<b>${esc(n.id)} · ${esc(n.name)}</b><span>${esc(n.layer)}</span>${cardLines(n).slice(1).map(l=>`<em>${esc(l[0])}</em>`).join('')}<i>Clic para fijar y ver el detalle</i>`}
[...apps,...exts].forEach(n=>{n.el.addEventListener('pointerenter',e=>{if(e.pointerType!=='mouse')return;tip.innerHTML=tipHtml(n);tip.classList.add('on')});
n.el.addEventListener('pointermove',e=>{const r=stageEl.getBoundingClientRect();let x=e.clientX-r.left+18,yy=e.clientY-r.top+18;if(x+320>r.width)x-=340;if(yy+160>r.height)yy-=180;tip.style.transform=`translate(${x}px,${yy}px)`});
n.el.addEventListener('pointerleave',()=>tip.classList.remove('on'))});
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
const nm=[...apps,...exts].filter(n=>n.el.classList.contains('match')).length,qi=document.getElementById('qinfo');qi.className=q&&!nm?'none':'';qi.textContent=q?(nm?nm+' coincidencia'+(nm>1?'s':'')+' resaltada'+(nm>1?'s':''):'Sin resultados para «'+document.getElementById('q').value+'»'):'';paint();syncLg()}
['q','f_layer','f_app','f_tech','f_int','f_status','f_sev','f_obs','f_db','f_cpl'].forEach(i=>document.getElementById(i).addEventListener('input',apply));depth.oninput=paint;dir.oninput=paint;
// zoom & pan (mouse, wheel, touch pinch)
const svg=document.getElementById('svg'),vp=document.getElementById('vp');let s=1,tx=0,ty=0;function setT(){vp.setAttribute('transform',`translate(${tx},${ty}) scale(${s})`);if(typeof miniUpd==='function')miniUpd()}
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
// legend (clickable edge-type filter) & minimap
const LG=document.getElementById('legend');LG.innerHTML='<b>Relaciones</b>'+DATA.legend.map(([t,l,c,d])=>`<button class="lg" data-t="${t}" title="Filtrar aristas ${esc(t)}"><svg width="26" height="8"><line x1="0" y1="4" x2="26" y2="4" stroke="${c}" stroke-width="2.4"${d?` stroke-dasharray="${d}"`:''}/></svg>${esc(l)}</button>`).join('')+'<span class="lgh">resaltado:<i style="background:#2563eb"></i>saliente<i style="background:#16a34a"></i>entrante</span>';
function syncLg(){if(typeof LG==='undefined')return;LG.querySelectorAll('.lg').forEach(x=>x.classList.toggle('on',x.dataset.t===f_int.value))}
LG.addEventListener('click',e=>{const b=e.target.closest('.lg');if(!b)return;f_int.value=f_int.value===b.dataset.t?'':b.dataset.t;apply()});
const mini=document.getElementById('mini');mini.setAttribute('viewBox',`0 0 ${W} ${H}`);el('use',{href:'#bands'},mini);el('use',{href:'#nodes'},mini);const mv=el('rect',{id:'mview'},mini);
function miniUpd(){const r=svg.getBoundingClientRect();mv.setAttribute('x',-tx/s);mv.setAttribute('y',-ty/s);mv.setAttribute('width',r.width/s);mv.setAttribute('height',r.height/s)}
function miniGo(e){const p=mini.getBoundingClientRect(),k=Math.min(p.width/W,p.height/H),ox=(p.width-W*k)/2,oy=(p.height-H*k)/2;const wx=(e.clientX-p.left-ox)/k,wy=(e.clientY-p.top-oy)/k;const r=svg.getBoundingClientRect();tx=r.width/2-wx*s;ty=r.height/2-wy*s;setT()}
let miniDrag=false;mini.addEventListener('pointerdown',e=>{e.stopPropagation();miniDrag=true;mini.setPointerCapture(e.pointerId);miniGo(e)});mini.addEventListener('pointermove',e=>{if(miniDrag)miniGo(e)});mini.addEventListener('pointerup',()=>{miniDrag=false});
reset.onclick=()=>{['q','f_layer','f_app','f_tech','f_int','f_status','f_sev','f_obs','f_db'].forEach(i=>document.getElementById(i).value='');f_cpl.value=0;depth.value='1';dir.value='both';sel=null;hov=null;detailEl.classList.remove('on');apply();fit()};
document.addEventListener('keydown',e=>{if(e.key==='Escape'){sel=null;paint();detailEl.classList.remove('on')}});
document.getElementById('foot').innerHTML=esc(DATA.footer);window.addEventListener('resize',()=>{sizeStage();fit()});sizeStage();apply();fit();
"""


LEGEND = [["CODE_IMPORT", "código", "#64748b", ""], ["BUILD_MODULE", "build", "#0ea5e9", "8 3"], ["DATA_FOREIGN_KEY", "FK de datos", "#d97706", "4 3"],
          ["EVENT_PUBLICATION", "evento", "#7c3aed", "1 3"], ["EXTERNAL_INTEGRATION", "externa", "#059669", "6 2"], ["RUNTIME_INFRASTRUCTURE", "infraestructura", "#db2777", "2 4"]]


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
    data = {"apps": apps, "exts": exts, "edges": edges, "view": "asis", "legend": LEGEND,
            "stats": [["Aplicaciones lógicas", len(apps)], ["Sistemas externos / plataforma", len(exts)], ["Dependencias materiales / total", f"{sum(1 for d in P.DEPS if d['material'])} / {len(P.DEPS)}"],
                      ["Requisitos AS-IS", len(P.R)], ["Findings", len(P.A["findings"])], ["Críticos", sev["CRITICAL"]], ["High", sev["HIGH"]], ["Medium", sev["MEDIUM"]],
                      ["Iteraciones", len(P.D["iterations"])], ["Convergencia", "sí" if P.D["converged"] else "no"]],
            "footer": f"apache/fineract@{COMMIT[:12]} · generado {TODAY} · análisis estático. Sistemas externos NOT_ACCESSIBLE no se han analizado internamente."}
    html = page("Landscape AS-IS — Apache Fineract", "Aplicaciones lógicas por capa bancaria, dependencias, bases de datos, middleware y sistemas externos", BODY, data, SCRIPT)
    (ASIS / "as-is-landscape.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
    print("ok")
