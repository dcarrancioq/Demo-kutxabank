"""Per-application interactive findings report (self-contained HTML)."""
import collections

from common import APP_BY_ID, ASIS, COMMIT, TODAY, app_folder
from html_common import page
import publish_asis as P

BODY = """<main>
<div class="stats" id="stats"></div>
<div class="tabs" id="tabs"><button data-t="f" class="on">Findings</button><button data-t="c">Checklist 341</button><button data-t="r">Requisitos</button><button data-t="d">Dependencias</button><button data-t="a">Artefactos</button></div>
<section class="panel on" id="p-f"><div class="bar"><input type="search" id="fq" placeholder="Buscar finding"><select id="fsev"><option value="">Severidad: todas</option></select><select id="fcat"><option value="">Categoría: todas</option></select><span id="fn" class="muted"></span></div>
<div class="wrap"><table id="ft"><thead><tr><th>ID</th><th>Severidad</th><th>Categoría</th><th>Estado</th><th>Título</th><th>Checklist</th></tr></thead><tbody></tbody></table></div></section>
<section class="panel" id="p-c"><div class="bar"><input type="search" id="cq" placeholder="Buscar punto"><select id="ccat"><option value="">Categoría: todas</option></select><select id="cst"><option value="">Estado: todos</option></select><span id="cn" class="muted"></span></div>
<div class="wrap"><table id="ct"><thead><tr><th>ID</th><th>Punto</th><th>Aplicabilidad</th><th>Estado</th><th>Información descubierta</th><th>Findings</th><th>Confianza</th></tr></thead><tbody></tbody></table></div></section>
<section class="panel" id="p-r"><div class="bar"><input type="search" id="rq" placeholder="Buscar requisito"><select id="rt"><option value="">Tipo: todos</option></select><span id="rn" class="muted"></span></div>
<div class="pager"><button class="btn" id="rprev">Anterior</button><span id="rpg"></span><button class="btn" id="rnext">Siguiente</button></div>
<div class="wrap"><table id="rtb"><thead><tr><th>ID</th><th>Tipo</th><th>Título</th><th>Capacidad</th><th>Estado</th><th>Confianza</th><th>Evidencias</th></tr></thead><tbody></tbody></table></div></section>
<section class="panel" id="p-d"><div class="wrap"><table id="dt"><thead><tr><th>ID</th><th>Origen</th><th>Destino</th><th>Tipo</th><th>Nº</th><th>Evidencias</th></tr></thead><tbody></tbody></table></div></section>
<section class="panel" id="p-a"><ul id="arts"></ul></section>
</main>
<aside id="detail"><button class="btn" id="dclose" style="float:right">Cerrar</button><div id="dbody"></div></aside>
<footer id="foot"></footer>"""

SCRIPT = r"""
const SEV=['CRITICAL','HIGH','MEDIUM','LOW','INFORMATIONAL'];const EV=DATA.evidence;
function evlink(id){const e=EV[id];return e&&e[0]?`<a href="${esc(e[0])}" target="_blank" rel="noopener" title="${esc(e[1])}">${esc(id)}</a>`:esc(id)}
const S=DATA.stats;document.getElementById('stats').innerHTML=S.map(s=>`<div class="stat"><b>${esc(s[1])}</b><span>${esc(s[0])}</span></div>`).join('');
document.querySelectorAll('#tabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('#tabs button').forEach(x=>x.classList.toggle('on',x===b));document.querySelectorAll('.panel').forEach(p=>p.classList.toggle('on',p.id==='p-'+b.dataset.t))});
function opts(sel,vals){const s=document.getElementById(sel);vals.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;s.appendChild(o)})}
opts('fsev',SEV);opts('fcat',[...new Set(DATA.findings.map(f=>f.category))].sort());opts('ccat',[...new Set(DATA.checklist.map(c=>c.category))]);opts('cst',[...new Set(DATA.checklist.map(c=>c.assessment_status))].sort());opts('rt',[...new Set(DATA.reqs.map(r=>r[1]))].sort());
const det=document.getElementById('detail');document.getElementById('dclose').onclick=()=>det.classList.remove('on');
function show(html){document.getElementById('dbody').innerHTML=html;det.classList.add('on')}
function dl(o,keys){return '<dl>'+keys.map(k=>`<dt>${esc(k[1])}</dt><dd>${k[2]?k[2](o[k[0]]):esc(Array.isArray(o[k[0]])?o[k[0]].join(', '):o[k[0]])}</dd>`).join('')+'</dl>'}
const evs=v=>(v||[]).map(evlink).join(', ');
function rf(){const q=fq.value.toLowerCase(),s=fsev.value,c=fcat.value;const rows=DATA.findings.filter(f=>(!s||f.severity===s)&&(!c||f.category===c)&&(!q||JSON.stringify(f).toLowerCase().includes(q)));
fn.textContent=rows.length+' de '+DATA.findings.length;document.querySelector('#ft tbody').innerHTML=rows.map((f,i)=>`<tr data-i="${DATA.findings.indexOf(f)}"><td>${esc(f.finding_id)}</td><td><span class="sev ${f.severity}">${f.severity}</span></td><td>${esc(f.category)}</td><td><span class="st">${esc(f.current_state)}</span></td><td>${esc(f.title)}</td><td>${esc(f.checklist_ids.join(', '))}</td></tr>`).join('')||'<tr><td colspan=6 class="muted">Sin findings con estos filtros (vacío esperado si la aplicación no tiene findings).</td></tr>'}
document.querySelector('#ft tbody').onclick=e=>{const tr=e.target.closest('tr[data-i]');if(!tr)return;const f=DATA.findings[tr.dataset.i];show(`<h3>${esc(f.finding_id)}</h3><p><span class="sev ${f.severity}">${f.severity}</span> ${esc(f.title)}</p>`+dl(f,[['description','Descripción'],['current_state','Estado'],['status','Confirmación'],['severity_justification','Justificación severidad'],['confidence','Confianza'],['component','Componente'],['technology','Tecnología'],['root_cause','Causa raíz'],['technical_impact','Impacto técnico'],['functional_impact','Impacto funcional'],['security_impact','Impacto seguridad'],['ecosystem_impact','Impacto ecosistema'],['modernization_impact','Impacto modernización'],['recommendation','Recomendación'],['pending_validation','Validación pendiente'],['security_md_triage','Triage SECURITY.md'],['potential_blocker','Bloqueante potencial'],['checklist_ids','Checklist'],['evidence_ids','Evidencias',evs]]))};
[fq,fsev,fcat].forEach(x=>x.oninput=rf);rf();
function rc(){const q=cq.value.toLowerCase(),c=ccat.value,s=cst.value;const rows=DATA.checklist.filter(x=>(!c||x.category===c)&&(!s||x.assessment_status===s)&&(!q||(x.checklist_id+' '+x.title+' '+x.information_discovered).toLowerCase().includes(q)));
cn.textContent=rows.length+' de '+DATA.checklist.length;document.querySelector('#ct tbody').innerHTML=rows.map(x=>`<tr data-i="${DATA.checklist.indexOf(x)}"><td>${esc(x.checklist_id)}</td><td>${esc(x.title)}</td><td>${esc(x.applicability)}</td><td><span class="st">${esc(x.assessment_status)}</span></td><td>${esc(x.information_discovered.slice(0,240))}</td><td>${esc(x.finding_ids.join(', '))}</td><td>${esc(x.confidence)}</td></tr>`).join('')}
document.querySelector('#ct tbody').onclick=e=>{const tr=e.target.closest('tr[data-i]');if(!tr)return;const x=DATA.checklist[tr.dataset.i];show(`<h3>${esc(x.checklist_id)}</h3><p>${esc(x.title)}</p>`+dl(x,[['applicability','Aplicabilidad'],['assessment_status','Estado'],['information_discovered','Información'],['finding_ids','Findings'],['evidence_ids','Evidencias',evs],['confidence','Confianza'],['knowledge_gap','Knowledge gap'],['recommendation','Recomendación']]))};
[cq,ccat,cst].forEach(x=>x.oninput=rc);rc();
let page=0;const PS=200;let RR=[];function rr(){const q=rq.value.toLowerCase(),t=rt.value;RR=DATA.reqs.filter(r=>(!t||r[1]===t)&&(!q||(r[0]+' '+r[2]+' '+r[3]).toLowerCase().includes(q)));page=Math.min(page,Math.max(0,Math.ceil(RR.length/PS)-1));
rn.textContent=RR.length+' de '+DATA.reqs.length;rpg.textContent='Página '+(page+1)+' / '+Math.max(1,Math.ceil(RR.length/PS));
document.querySelector('#rtb tbody').innerHTML=RR.slice(page*PS,(page+1)*PS).map(r=>`<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td>${esc(r[3])}</td><td>${esc(r[4])}</td><td>${esc(r[5])}</td><td>${(r[6]||[]).map(evlink).join(', ')}</td></tr>`).join('')}
rq.oninput=()=>{page=0;rr()};rt.oninput=()=>{page=0;rr()};rprev.onclick=()=>{if(page>0){page--;rr()}};rnext.onclick=()=>{if((page+1)*PS<RR.length){page++;rr()}};rr();
document.querySelector('#dt tbody').innerHTML=DATA.deps.map(d=>`<tr><td>${esc(d[0])}</td><td>${esc(d[1])}</td><td>${esc(d[2])}</td><td>${esc(d[3])}</td><td>${esc(d[4])}</td><td>${(d[5]||[]).map(evlink).join(', ')}</td></tr>`).join('');
document.getElementById('arts').innerHTML=DATA.artifacts.map(a=>`<li><a href="${esc(a[1])}">${esc(a[0])}</a></li>`).join('');
document.getElementById('foot').textContent=DATA.footer;
document.addEventListener('keydown',e=>{if(e.key==='Escape')det.classList.remove('on')});
"""


def build(a):
    rs = P.REQ[a]
    c = P.CTX[a]
    ev_ids = set()
    for r in rs:
        ev_ids.update(r["evidence_ids"][:6])
    for f in P.FND[a]:
        ev_ids.update(f["evidence_ids"])
    for x in P.CHK[a]:
        ev_ids.update(x["evidence_ids"])
    for d in P.DEPS:
        if d["source"] == a or d["target"] == a:
            ev_ids.update(d["evidence_ids"])
    evd = {i: [P.EVI[i].get("permalink"), (P.EVI[i].get("file_path") or "") + ":" + str(P.EVI[i].get("line_start") or "") + " " + (P.EVI[i].get("description") or "")[:120]]
           for i in ev_ids if i in P.EVI}
    sev = collections.Counter(f["severity"] for f in P.FND[a])
    data = {
        "stats": [["Requisitos", len(rs)], ["Findings", len(P.FND[a])], ["CRITICAL/HIGH", sev["CRITICAL"] + sev["HIGH"]], ["MEDIUM", sev["MEDIUM"]],
                  ["LOW/INFO", sev["LOW"] + sev["INFORMATIONAL"]], ["Endpoints", c["endpoints"]], ["Tablas", c["tables"]], ["Jobs + pasos COB", c["jobs"] + c["cob_steps"]],
                  ["Checklist evaluada", f"{len(P.CHK[a])}/341"]],
        "findings": P.FND[a], "checklist": P.CHK[a],
        "reqs": [[r["requirement_id"], r["type"], r["title"], r["capability"], r["status"], r["confidence"], r["evidence_ids"][:6]] for r in rs],
        "deps": [[d["dependency_id"], d["source"], d["target"], d["type"], d["count"], d["evidence_ids"][:4]] for d in P.DEPS if d["source"] == a or d["target"] == a],
        "evidence": evd,
        "artifacts": [["README", "README.md"], ["SDD AS-IS (DOCX)", f"SDD-AS-IS-{a}.docx"], ["Requisitos (CSV)", "requirements.csv"], ["Requisitos (JSONL)", "requirements.jsonl"],
                      ["Findings (CSV)", "findings.csv"], ["Checklist 341 (CSV)", "assessment-checklist.csv"], ["Evidencias", "evidence.json"],
                      ["Matriz de trazabilidad", "traceability-matrix.csv"], ["Knowledge gaps", "knowledge-gaps.md"], ["Diagrama de contexto", "diagrams/context.png"],
                      ["Landscape AS-IS", "../as-is-landscape.html"], ["Índice AS-IS", "../README.md"]],
        "footer": f"Generado {TODAY} desde apache/fineract@{COMMIT[:12]} mediante análisis estático. Los escenarios no son pruebas ejecutadas.",
    }
    html = page(f"Findings AS-IS — {a} {APP_BY_ID[a][2]}", f"{APP_BY_ID[a][3]} · {P.main_tech(a)} · commit {COMMIT[:12]}", BODY, data, SCRIPT)
    (ASIS / app_folder(a) / f"findings-{a}.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    for a in P.APP_IDS:
        build(a)
    print("ok")
