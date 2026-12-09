"""Hoja de ruta HTML autocontenida (sin peticiones externas) del plan de transición."""
import collections as C
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "findings as-is_fineract" / "_generator"))

import plan_model as M  # noqa: E402
from html_common import page  # noqa: E402

EXTRA_CSS = """<style>
.waves{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
.wave{background:#fff;border:1px solid var(--line);border-left:6px solid var(--acc);border-radius:8px;padding:10px;cursor:pointer}
.wave:hover{background:var(--acc2)}.wave h3{margin:0 0 4px;font-size:14px}.wave .k{font-size:11px;color:var(--muted)}
.grid{border-collapse:collapse}.grid td,.grid th{border:1px solid var(--line);text-align:center;font-size:11px;padding:3px 5px}
.c-act{background:#1f5fa8;color:#fff}.c-co{background:#d6eaf8}.c-as{background:#f9ebea}.c-off{background:#eee;color:#999}
#wd ul{margin:4px 0 8px 18px;padding:0}#wd li{margin:2px 0}
</style>"""

BODY = EXTRA_CSS + """<main>
<div class="stats" id="stats"></div>
<p class="muted">Estado: <b>PROPOSED</b>. Nada de este plan está aprobado ni implementado. Valores no observados: UNKNOWN / a medir en W0.</p>
<div class="tabs" id="tabs"></div>
<section class="panel on" id="p-road"><div class="waves" id="waves"></div><div id="wd" style="margin-top:12px"></div></section>
<section class="panel" id="p-apps"><p class="muted">Ciclo de vida de cada aplicación AS-IS por oleada: <span class="c-as">&nbsp;AS-IS SoR&nbsp;</span> <span class="c-act">&nbsp;oleada con traspaso&nbsp;</span> <span class="c-co">&nbsp;convivencia (réplica/legacy)&nbsp;</span> <span class="c-off">&nbsp;decomisionada&nbsp;</span></p><div class="wrap"><table class="grid" id="agrid"></table></div></section>
<section class="panel" id="p-tab"><div class="bar"><select id="ds"></select><input type="search" id="q" placeholder="Filtrar…"><select id="wf"><option value="">Todas las oleadas</option></select><span id="qinfo" class="muted"></span></div>
<div class="pager"><button class="btn" id="prev">◀</button><span id="pg"></span><button class="btn" id="next">▶</button></div><div class="wrap"><table id="tbl"></table></div></section>
</main><aside id="detail"><button class="btn" onclick="document.getElementById('detail').classList.remove('on')">Cerrar</button><div id="dc"></div></aside>
<footer>Generado de forma determinista a partir de findings as-is_fineract y dominios to-be_fineract. Detalle completo en PLAN-TRANSICION-FINERACT.docx y en los CSV.</footer>"""

SCRIPT = r"""
const W=DATA.wave_ids, WI=Object.fromEntries(W.map((w,i)=>[w,i]));
const st=document.getElementById('stats');
for(const [k,v] of Object.entries(DATA.stats)) st.insertAdjacentHTML('beforeend',`<div class="stat"><b>${esc(v)}</b><span>${esc(k)}</span></div>`);
const tabs=[['p-road','Hoja de ruta'],['p-apps','Decomisión de aplicaciones'],['p-tab','Matrices']];
const tb=document.getElementById('tabs');
tabs.forEach(([id,l],i)=>{const b=document.createElement('button');b.textContent=l;if(!i)b.className='on';b.onclick=()=>{document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('on'));b.classList.add('on');document.querySelectorAll('.panel').forEach(p=>p.classList.toggle('on',p.id===id))};tb.appendChild(b)});
const wv=document.getElementById('waves');
DATA.waves.forEach(w=>{const d=document.createElement('div');d.className='wave';d.tabIndex=0;
d.innerHTML=`<h3>${esc(w.id)} · ${esc(w.name)}</h3><div class="k">${esc(w.domains.join(', ')||'—')}</div><div class="k">${w.n_req} requisitos · ${w.n_tab} tablas · ${w.n_routes} rutas · ${w.n_jobs} jobs/COB</div>`;
d.onclick=d.onkeydown=e=>{if(e.type==='keydown'&&e.key!=='Enter')return;showWave(w)};wv.appendChild(d)});
function ul(a){return '<ul>'+a.map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>'}
function showWave(w){document.getElementById('wd').innerHTML=`<h2>${esc(w.id)} — ${esc(w.name)}</h2><p><b>Objetivo:</b> ${esc(w.objective)}</p><p><b>Justificación:</b> ${esc(w.rationale)}</p>`+
(w.subwaves.length?'<h3>Anillos de tenants</h3>'+ul(w.subwaves.map(s=>s[0]+': '+s[1])):'')+
'<h3>Criterios de entrada</h3>'+ul(w.entry)+'<h3>Actividades</h3>'+ul(w.activities)+'<h3>Convivencia</h3>'+ul(w.coexistence)+'<h3>Pruebas</h3>'+ul(w.tests)+
`<p><b>Paralelo:</b> ${esc(w.parallel)}</p>`+'<h3>Cutover</h3>'+ul(w.cutover)+`<p><b>Rollback:</b> ${esc(w.rollback)}</p><p><b>PONR:</b> ${esc(w.ponr)}</p>`+'<h3>Criterios de salida</h3>'+ul(w.exit)}
showWave(DATA.waves[0]);
const g=document.getElementById('agrid');
g.innerHTML='<tr><th>App</th><th>Nombre</th>'+W.map(w=>`<th>${w}</th>`).join('')+'</tr>'+DATA.apps.map(a=>{
 const f=WI[a.first_wave||W[W.length-1]],fd=WI[a.functional_decommission_wave],lr=WI[a.legacy_data_retirement_wave];
 return `<tr><td>${esc(a.application_id)}</td><td style="text-align:left">${esc(a.name)}</td>`+W.map((w,i)=>{
  const n=(a.requirements_by_wave||{})[w]||0;let c='c-as',t='AS-IS';
  if(n){c='c-act';t=n+' req.'} else if(i>fd && i<=lr && i<W.length-1){c='c-co';t='réplica'} else if(i>Math.max(fd,lr)||(i>fd&&i===W.length-1)){c='c-off';t='off'} else if(i>f){c='c-co';t='convive'}
  if(i===W.length-1) {c=n?'c-act':'c-off';t=n?n+' req. · apagado':'apagado'}
  return `<td class="${c}" title="${esc(a.application_id+' '+w)}">${t}</td>`}).join('')+'</tr>'}).join('');
const ds=document.getElementById('ds'),q=document.getElementById('q'),wf=document.getElementById('wf'),qi=document.getElementById('qinfo');
W.forEach(w=>wf.insertAdjacentHTML('beforeend',`<option>${w}</option>`));
Object.keys(DATA.tables).forEach(k=>ds.insertAdjacentHTML('beforeend',`<option value="${esc(k)}">${esc(DATA.tables[k].label)}</option>`));
let page=0,rows=[];const PS=100;
function render(){const t=DATA.tables[ds.value],s=q.value.toLowerCase(),w=wf.value;
 rows=t.rows.filter(r=>(!s||r.join(' ').toLowerCase().includes(s))&&(!w||t.wave_col<0||String(r[t.wave_col]).split(/[–\-\/ ,;]/).includes(w)||(String(r[t.wave_col]).includes('–')&&WI[w]>=WI[String(r[t.wave_col]).split('–')[0]]&&WI[w]<=WI[String(r[t.wave_col]).split('–')[1]])));
 const np=Math.max(1,Math.ceil(rows.length/PS));page=Math.min(page,np-1);
 qi.textContent=rows.length?`${rows.length} filas`:'Sin resultados';document.getElementById('pg').textContent=`${page+1}/${np}`;
 document.getElementById('tbl').innerHTML='<tr>'+t.cols.map(c=>`<th>${esc(c)}</th>`).join('')+'</tr>'+rows.slice(page*PS,page*PS+PS).map((r,i)=>`<tr data-i="${page*PS+i}">`+r.map(v=>`<td>${esc(String(v).length>160?String(v).slice(0,159)+'…':v)}</td>`).join('')+'</tr>').join('')}
document.getElementById('tbl').onclick=e=>{const tr=e.target.closest('tr[data-i]');if(!tr)return;const t=DATA.tables[ds.value],r=rows[+tr.dataset.i];
 document.getElementById('dc').innerHTML='<dl>'+t.cols.map((c,i)=>`<dt>${esc(c)}</dt><dd>${esc(r[i])}</dd>`).join('')+'</dl>'+(t.file?`<p><a href="${esc(t.file)}">${esc(t.file)}</a></p>`:'');document.getElementById('detail').classList.add('on')};
ds.onchange=wf.onchange=()=>{page=0;render()};q.oninput=()=>{page=0;render()};
document.getElementById('prev').onclick=()=>{if(page>0){page--;render()}};document.getElementById('next').onclick=()=>{page++;render()};
render();
"""


def tab(label, rows, cols, file, wave_col):
    return dict(label=label, cols=[c for c, _ in cols], rows=[[("; ".join(map(str, r[k])) if isinstance(r[k], list) else r[k]) for _, k in cols] for r in rows],
                file=file, wave_col=[k for _, k in cols].index(wave_col) if wave_col else -1)


def main(model=None):
    model, reqs, tables, routes, ints, jobs = M.build()
    waves = []
    for w in model["waves"]:
        waves.append(dict(w, domains=[k for k, v in M.DOMAIN_WAVE.items() if v == w["id"]], n_req=sum(1 for r in reqs if r["wave"] == w["id"]),
                          n_tab=sum(1 for t in tables if t["migration_wave"] == w["id"]), n_routes=sum(1 for r in routes if r["cutover_wave"] == w["id"]),
                          n_jobs=sum(1 for j in jobs if j["transfer_wave"] == w["id"])))
    tc = model["counts"]
    data = dict(wave_ids=M.WAVE_IDS, waves=waves, apps=model["apps"],
                stats={"oleadas": len(M.WAVES), "aplicaciones AS-IS": tc["apps"], "dominios TO-BE": tc["domains"], "requisitos con oleada": tc["requirements"],
                       "tablas": tc["tables"], "rutas API": tc["routes"], "integraciones": tc["integrations"], "jobs + COB": tc["jobs"] + tc["cob_steps"],
                       "sagas": len(model["sagas"]), "riesgos": len(model["risks"])},
                tables={
                    "dom": tab("Dominios y secuenciación", model["metrics"], [("Dominio", "domain_id"), ("Nombre", "name"), ("Oleada", "wave"), ("Req.", "requirements"), ("Tablas", "tables"), ("APIs", "apis"), ("Eventos", "events"), ("Jobs/COB", "jobs_and_cob"), ("Fan-in", "fan_in"), ("Fan-out", "fan_out"), ("Dinero", "money")], "transition-plan.json", "wave"),
                    "data": tab("Migración de datos (tablas)", tables, [("Tabla", "table"), ("Dominio", "owner_domain"), ("App AS-IS", "as_is_application"), ("Categoría", "category"), ("Oleada", "migration_wave"), ("CDC desde", "cdc_to_to_be_from"), ("Sinc. inversa hasta", "reverse_sync_until"), ("Estrategia", "strategy"), ("Reconciliación", "reconciliation")], "data-migration-plan.csv", "migration_wave"),
                    "route": tab("Enrutamiento de APIs", routes, [("ID", "route_id"), ("Método", "method"), ("Ruta", "path"), ("Dominio", "target_domain"), ("App AS-IS", "as_is_application"), ("Oleada", "cutover_wave"), ("Durante observación", "during_observation"), ("Después", "after"), ("Clave", "routing_key"), ("Evidencia", "evidence")], "routing-plan.csv", "cutover_wave"),
                    "int": tab("Integraciones en convivencia", ints, [("ID", "integration_id"), ("Origen", "source_domain"), ("Destino", "target"), ("Oleada origen", "source_wave"), ("Oleada destino", "target_wave"), ("Ventana cruzada", "cross_system_window"), ("Nativa desde", "native_to_be_from"), ("Estilos", "proposed_styles"), ("Puente", "bridge")], "integration-coexistence.csv", "cross_system_window"),
                    "ext": tab("Sistemas externos", model["externals"], [("Sistema", "system_id"), ("Nombre", "name"), ("Oleada", "switch_wave"), ("Enfoque", "approach")], "external-systems-transition.csv", "switch_wave"),
                    "job": tab("Jobs y COB", jobs, [("Tipo", "kind"), ("Nombre", "name"), ("App AS-IS", "as_is_application"), ("Dominio", "target_domain"), ("Oleada", "transfer_wave"), ("Regla", "rule"), ("Evidencia", "evidence")], "batch-transition.csv", "transfer_wave"),
                    "saga": tab("Sagas (operaciones cruzadas)", model["sagas"], [("ID", "saga_id"), ("Flujo", "flow"), ("Origen", "source_domain"), ("Destino", "target_domain"), ("Desde", "cross_system_from"), ("Hasta", "cross_system_until"), ("Tratamiento", "handling"), ("Evidencia", "evidence")], "cross-system-sagas.csv", ""),
                    "risk": tab("Registro de riesgos", model["risks"], [("ID", "risk_id"), ("Oleadas", "waves"), ("Riesgo", "risk"), ("P", "probability"), ("I", "impact"), ("Mitigación", "mitigation"), ("Contingencia", "contingency"), ("Findings", "source_findings")], "risk-register.csv", "waves"),
                    "test": tab("Estrategia de pruebas", model["tests"], [("ID", "test_id"), ("Tipo", "type"), ("Alcance", "scope"), ("Oleadas", "waves"), ("Responsable", "owner_role"), ("Criterio", "exit_criterion")], "test-strategy.csv", "waves"),
                    "app": tab("Decomisión de aplicaciones", model["apps"], [("App", "application_id"), ("Nombre", "name"), ("Req.", "requirements"), ("Primera", "first_wave"), ("Decomisión funcional", "functional_decommission_wave"), ("Retirada datos legacy", "legacy_data_retirement_wave"), ("Consumidores AS-IS", "as_is_consumers"), ("Rol residual", "hosts")], "application-decommission.csv", "functional_decommission_wave"),
                })
    html = page("Plan de transición por oleadas — Apache Fineract", f"AS-IS (27 aplicaciones) → TO-BE (17 dominios BIAN 12.0.0) por dominios completos, con convivencia hasta {M.LAST} · PROPOSED", BODY, data, SCRIPT)
    (M.OUT / "roadmap.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
    print("html ok")
