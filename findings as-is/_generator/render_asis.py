"""Genera el SDD AS-IS (.docx real) por aplicación. El informe HTML tecnológico y de seguridad lo genera tech_report.py."""
import collections, re
from docx import Document
from docx.shared import Pt, RGBColor
from common import *
from docstyle import new_doc, grid, kv, box, label, bullets

SEVCOL = {"CRITICAL": "#b00020", "HIGH": "#e65100", "MEDIUM": "#f9a825", "LOW": "#2e7d32", "INFO": "#607d8b"}

def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Light Grid Accent 1"
    for i, h in enumerate(headers): t.rows[0].cells[i].text = str(h)
    for r in rows:
        c = t.add_row().cells
        for i, v in enumerate(r): c[i].text = "" if v is None else str(v)[:1200]
    return t

def _doc_parts(r):
    m = re.match(r"\[Doc ([A-Z]+-\d+)(?: \(([^)]*)\))?\]\s*(.*)", r["title"])
    ref, prio, module = (m.group(1), m.group(2) or "", m.group(3)) if m else ("", "", r["title"])
    stmt, _, rule = r["description"].partition(" Regla/validación documentada: ")
    return ref, prio, module, stmt, rule

def _src(path, line): return f"{path}:{line}"

def _v(x): return x if x and x.strip() not in ("—", "-", "N/A") else ""

def _user_how(st):
    return f"[{st['id']} · {st['element']} · {st['lane']}] {st['description']}" + (f" Datos: {st['data']}." if _v(st["data"]) else "")

def _sys_how(st):
    x = f"[{st['id']} · {st['element']} · {st['lane']}] {st['description']}"
    if _v(st["data"]): x += f" Datos: {st['data']}."
    if _v(st["exception"]): x += f" Si falla: {st['exception']}."
    if _v(st["sla"]): x += f" SLA: {st['sla']}."
    return x

def _code_how(c):
    x = f"{c['name']} ({c['file']}:{c['line']})"
    if c["inputs"] not in ("UNKNOWN", None, ""): x += f" — entradas: {c['inputs']}"
    if c["calls"]: x += f" — invoca: {', '.join(c['calls'])}"
    if c["returns"]: x += f" — devuelve: {' | '.join(c['returns'])}"
    if c["lifecycle"] != "ACTIVE": x += f" — ciclo de vida {c['lifecycle']}"
    return x

def _screen_user(s):
    parts = [f"Accede a la pantalla «{s['title']}»" + (f" (ruta {s['route']})" if s["route"] else " (sin ruta declarada en el router)")]
    if s["fields"]: parts.append("introduce " + ", ".join(f"«{f[0]}» ({f[1] or 'tipo UNKNOWN'})" for f in s["fields"]))
    if s["actions"]: parts.append("pulsa " + ", ".join(f"«{a[0]}»" for a in s["actions"]))
    return "; ".join(parts) + f". Evidencia: {s['file']}:{s['line']}."

def _screen_system(s):
    out = [f"Al pulsar «{a[0]}» invoca {a[1]}." for a in s["actions"] if a[1]]
    out += [f"Ejecuta {_code_how(f)}" for f in s["functions"]]
    return out or ["Renderiza el componente " + s["component"] + "; no se observa lógica de llamada adicional en el fichero."]

def sdd_docx(a, R, F, I, E, chk, comps, ents, jobs, scr, path, fs):
    aid = a["id"]; num = aid[4:]
    d = new_doc(f"SPEC-{num} · {a['name']} — Especificación de requisitos AS-IS",
                f"SDD AS-IS reconstruido por ingeniería inversa basada en evidencias · {REPO_URL} · rama {BRANCH} · commit {COMMIT[:12]} · {TODAY}")
    byid = {r["id"]: r for r in R}; sdd = fs["sdd"]; bp = fs["bpmn"]; links = fs["links"]
    steps = {s["id"]: s for s in bp["steps"]}; scs = {s["id"]: s for s in sdd["scenarios"]}; codes = {c["req"]: c for c in fs["code"]}; scrs = {s["req"]: s for s in fs["screens"]}
    docfr = [r for r in R if r["type"] == "FR" and r["evidence_source"] == "DOCUMENTATION_SDD"]
    d.add_heading("Control del documento", 1)
    kv(d, [["Aplicación", f"{aid} {a['name']}"], ["Capa (CMDB)", a["layer"]], ["Tecnología (CMDB)", a["cmdb_tech"]], ["Tier", a["tier"]], ["Runtime", a["runtime"]],
           ["Estado de análisis", a["analysis_status"]], ["Iteración de descubrimiento", f"{a['discovered_iteration']} — {a['discovery_reason']}"],
           ["Requisitos", len(R)], ["Findings", len(F)], ["Evidencias", len(E)],
           ["Fuentes funcionales", "\n".join(sdd["sources"] + ([bp["source"]] if bp["source"] else [])) or "Ninguna (solo código)"],
           ["Convención", "CONFIRMED = observado en código o documento citado. DOCUMENTAL = descrito en SDD/BPMN y no localizado en código propio (pendiente de validación). INFERRED = deducido. UNKNOWN = sin evidencia. Los pasos BPMN (E0, T1…) y escenarios (AC-…) son trazas documentales, no requisitos nuevos."]])
    # 1
    d.add_heading("1. Propósito y narrativa de negocio", 1)
    purpose = next((r["description"] for r in R if r["title"].startswith("Propósito declarado")), "UNKNOWN")
    label(d, "Propósito declarado (README):", purpose)
    for txt, p, l in sdd["context"]: label(d, "Contexto funcional (SDD):", f"{txt} [{_src(p, l)}]")
    if bp["processes"]:
        d.add_paragraph(f"La aplicación soporta {len(bp['processes'])} procesos de negocio documentados. Para cada uno se indica qué lo dispara, con qué volumen y SLA, y qué resultado produce:")
        bullets(d, [f"{p['process']}: se inicia cuando {p['trigger'][:1].lower() + p['trigger'][1:]}; volumen {p['volume']}; SLA {p['sla']}; resultado: {p['result']}." for p in bp["processes"]])
    if sdd["regulation"]:
        label(d, "Marco normativo:", ", ".join(x[0] for x in sdd["regulation"]))
    sev = collections.Counter(f["severity"] for f in F)
    d.add_heading("1.1 Resumen técnico", 2)
    d.add_paragraph(f"Código propio: {a['custom_files']} ficheros / {a['custom_lines']} líneas ({', '.join(a['custom_languages'])}). "
                    f"Componentes upstream embebidos: {', '.join(a['upstream_components']) or 'ninguno'} ({a['upstream_files']} ficheros, análisis funcional pendiente). "
                    f"Findings por severidad: {dict(sev)}.")
    # 2
    d.add_heading("2. Fuentes, cobertura y limitaciones", 1)
    d.add_paragraph("Fuentes analizadas al 100 %: código propio de la carpeta y documentación SDD/BPMN de docs-arquitectura-funcional. Los componentes upstream se inventarían (manifiesto, versión, licencia, volumen) y su análisis funcional queda como lote pendiente; los requisitos documentales no confirmados en código propio se marcan con gap explícito.")
    conf = sum(1 for r in docfr if links.get(r["id"], {}).get("code") or links.get(r["id"], {}).get("screens"))
    grid(d, ["Fuente", "Elementos", "Uso en este documento"], [
        ["SDD funcional (HTML)", f"{len(docfr)} RF · {sum(r['type']=='BR' and r['evidence_source']=='DOCUMENTATION_SDD' for r in R)} RN · {len(sdd['scenarios'])} escenarios · {len(sdd['entities'])} entidades", "Requisitos, reglas, modelo conceptual, criterios de aceptación"],
        ["BPMN (HTML)", f"{len(bp['processes'])} procesos · {len(bp['steps'])} actividades", "Qué hace el usuario y qué hace el sistema, excepciones y SLA"],
        ["Código propio", f"{len(fs['code'])} funciones/reglas/pasos · {len(fs['screens'])} pantallas", "Comportamiento implementado y literal de código"],
        ["Descriptores de integración", f"{len(fs['inbound'])} entrantes · {len(fs['outbound'])} salientes", "Interfaces expuestas y consumidas"],
        ["Cobertura código ↔ RF documental", f"{conf}/{len(docfr)} RF con implementación localizada", "El resto queda pendiente de validación"]], [2400, 3800, 3880])
    # 3
    d.add_heading("3. Actores", 1)
    if fs["actors"]:
        grid(d, ["Actor", "Tipo", "Necesidad / participación", "Pasos BPMN", "Fuente"],
             [[x["actor"], x["kind"], x["need"] or "Participación no detallada en el BPMN (UNKNOWN)", ", ".join(x["steps"]), _src(x["path"], x["line"])] for x in fs["actors"]], [1900, 1200, 4300, 900, 1780])
    else:
        d.add_paragraph("No se han documentado actores (UNKNOWN).")
    # 4
    d.add_heading("4. Alcance", 1)
    d.add_heading("Dentro de alcance", 2)
    inside = [f"{_doc_parts(r)[2]} ({r['id']})" for r in docfr] + [f"Pantalla «{s['title']}» ({s['req']})" for s in fs["screens"]] + \
             [f"{c['name']} ({c['req']})" for c in fs["code"] if not c["linked_req"] and c["kind"] == "FR"]
    bullets(d, inside or ["Funcionalidad no documentada; ver comportamiento de código en la sección 7."])
    d.add_heading("Fuera de alcance / no reconstruir sin validación", 2)
    out = [f"Análisis funcional de componentes upstream embebidos: {', '.join(a['upstream_components'])}." ] if a["upstream_components"] else []
    out += [f"{r['id']} {r['title']} — ciclo de vida {r['lifecycle']} (candidato a retirar)." for r in R if r["lifecycle"] != "ACTIVE"]
    out += [f"Integración {i['id']} {i['source']} → {i['target']} ({i['protocol']}) — {i['status']}." for i in I if i["status"] == "CONFIRMED_DISABLED"]
    out += ["Diseño TO-BE: se especifica en `dominios to-be/` (PROPOSED)."]
    bullets(d, out)
    # 5
    d.add_heading("5. Modelo conceptual", 1)
    rows = []
    for e in sdd["entities"]:
        used = [r["id"] for r in R if e["entity"] in (r["data_operations"] or "") or e["entity"] in r["description"]]
        rows.append([e["entity"], ", ".join(e["attributes"]), "Documental. Usada en: " + (", ".join(used) or "—"), _src(e["path"], e["line"])])
    code_ent = collections.OrderedDict()
    for x in ents: code_ent.setdefault(x["entity"], []).append(x)
    for k, xs in code_ent.items():
        attrs = [f"{x['attribute']} {x['type']}" for x in xs if x["attribute"]]; ops = sorted({x["type"] for x in xs if not x["attribute"]})
        rows.append([k, ", ".join(attrs) or "UNKNOWN", "Código: " + (", ".join(ops) if ops else "estructura declarada"), _src(xs[0]["path"], xs[0]["line"])])
    grid(d, ["Entidad", "Atributos", "Definición / uso", "Fuente"], rows, [2000, 4000, 2300, 1780]) if rows else d.add_paragraph("No se han observado entidades (UNKNOWN).")
    for s in sdd["states"]:
        label(d, f"Ciclo de vida de {s['object']}:", " → ".join(s["states"]) + f" [{_src(s['path'], s['line'])}]")
    # 6
    d.add_heading("6. Procesos y flujo usuario–sistema", 1)
    if bp["steps"]:
        d.add_paragraph("Flujo operativo documentado en el BPMN. Cada actividad indica quién actúa (usuario o sistema), qué hace y cómo, con qué datos, qué ocurre si falla y su SLA.")
        grid(d, ["Paso", "Quién", "Qué hace y cómo", "Datos", "Excepción", "SLA", "Requisito"],
             [[s["id"], f"{s['actor_kind']} · {s['lane']}", f"{s['element']}: {s['description']}", s["data"], s["exception"], s["sla"], s["linked_req"] or "—"] for s in bp["steps"]],
             [560, 1350, 3100, 1500, 1700, 700, 1170])
        if bp["evolution"]:
            d.add_heading("Evolución documentada AS-IS → TO-BE", 2); bullets(d, bp["evolution"])
    else:
        d.add_paragraph("No hay BPMN documentado para esta aplicación (UNKNOWN).")
    # 7
    d.add_heading("7. Requisitos funcionales", 1)
    cat = []
    for r in docfr:
        ref, prio, module, stmt, rule = _doc_parts(r); L = links.get(r["id"], {})
        impl = ("Relacionada (INFERRED): " + ", ".join(L.get("code", []) + L.get("screens", []))) if (L.get("code") or L.get("screens")) else "Solo documental — pendiente de validación"
        cat.append([r["id"], f"{ref} {prio}".strip(), module, stmt, rule, r["data_operations"] if r["data_operations"] != "No observadas" else "", impl])
    for s in fs["screens"]:
        if not s["linked_req"]: cat.append([s["req"], "Código", f"Pantalla {s['title']}", _screen_user(s), "", ", ".join(f[0] for f in s["fields"]), s["req"]])
    for c in fs["code"]:
        if not c["linked_req"] and c["kind"] == "FR": cat.append([c["req"], "Código", c["name"], c["summary"], " | ".join(c["rules"]), "", f"{c['file']}:{c['line']}"])
    d.add_heading("7.1 Catálogo de requisitos funcionales", 2)
    grid(d, ["ID", "Ref.", "Módulo", "Requisito", "Regla / validación", "Entidades", "Implementación AS-IS"], cat, [1300, 800, 1400, 3000, 1700, 1000, 880]) if cat else d.add_paragraph("Sin requisitos funcionales (UNKNOWN).")
    d.add_heading("7.2 Especificación detallada: qué hace el usuario y qué hace el sistema", 2)
    for r in docfr:
        ref, prio, module, stmt, rule = _doc_parts(r); L = links.get(r["id"], {})
        us = [_user_how(steps[x]) for x in L.get("user_steps", [])] + [_screen_user(scrs[x]) for x in L.get("screens", [])]
        ss = [_sys_how(steps[x]) for x in L.get("system_steps", [])]
        for x in L.get("screens", []): ss += _screen_system(scrs[x])
        cs = [codes[x] for x in L.get("code", [])]
        d.add_heading(f"{r['id']} — {module}", 3)
        kv(d, [["Enunciado", stmt], ["Referencia / prioridad", f"{ref} {prio} · {r['status']} / {r['confidence']} · capacidad {r['capability']}"],
               ["Qué puede hacer el usuario y cómo", "\n".join(f"• {x}" for x in us) or "Sin interacción de usuario documentada: comportamiento de sistema, disparado por proceso, integración o batch."],
               ["Qué hace el sistema y cómo", "\n".join(f"{i}. {x}" for i, x in enumerate(ss, 1)) or "Pasos de sistema no detallados en el BPMN (UNKNOWN); ver enunciado y reglas."],
               ["Implementación relacionada en código", ("Asociación por similitud de términos (INFERRED); confirmar equivalencia funcional:\n" + "\n".join("• " + _code_how(c) for c in cs)) if cs else "No localizada en el código propio: pendiente de validación."],
               ["Reglas y validaciones", "\n".join(x for x in [rule] + [b for b in r["business_rules"] if b != rule] + [b for c in cs for b in c["rules"]] if x) or "—"],
               ["Datos / entidades", r["data_operations"]],
               ["Excepciones y errores", "\n".join(f"• {steps[x]['id']}: {steps[x]['exception']}" for x in L.get("user_steps", []) + L.get("system_steps", []) if _v(steps[x]["exception"])) or r["error_handling"]],
               ["Criterios de aceptación", "\n".join(f"{x} — {scs[x]['title']} (ver sección 9)" for x in L.get("scenarios", [])) or "Sin escenario documental asociado: definir en la validación."],
               ["Evidencia", "\n".join([r["source_refs"][0]["permalink"]] + [c["permalink"] for c in cs])],
               ["Gaps", "\n".join(r["gaps"]) or "—"]])
        for c in cs:
            if c["logic"]: d.add_paragraph(f"Literal de código — {c['name']} ({c['file']}:{c['line']}):").runs[0].italic = True; box(d, c["logic"].splitlines()[:30], mono=True)
    extra_scr = [s for s in fs["screens"] if not s["linked_req"]]; extra_code = [c for c in fs["code"] if not c["linked_req"]]
    if extra_scr or extra_code:
        d.add_heading("7.3 Comportamiento implementado en código sin requisito documental", 2)
        for s in extra_scr:
            d.add_heading(f"{s['req']} — Pantalla {s['title']}", 3)
            kv(d, [["Qué puede hacer el usuario y cómo", _screen_user(s)], ["Qué hace el sistema y cómo", "\n".join(_screen_system(s))], ["Ciclo de vida", s["lifecycle"]], ["Evidencia", s["permalink"]]])
        for c in extra_code:
            r = byid[c["req"]]
            d.add_heading(f"{c['req']} — {c['name']}", 3)
            kv(d, [["Qué hace el sistema", c["summary"]], ["Disparador", r["trigger"]], ["Entradas", c["inputs"]], ["Cómo lo hace", _code_how(c)],
                   ["Reglas", " | ".join(c["rules"]) or "—"], ["Salidas", r["outputs"]], ["Gestión de errores", r["error_handling"]], ["Ciclo de vida", c["lifecycle"]], ["Evidencia", c["permalink"]]])
            if c["logic"]: box(d, c["logic"].splitlines()[:30], mono=True)
    # 8
    d.add_heading("8. Reglas de negocio y cálculo", 1)
    br = []
    for r in R:
        if r["type"] == "BR":
            ref = _doc_parts(r)[0] if r["evidence_source"] == "DOCUMENTATION_SDD" else "Código"
            body = r["description"] if r["evidence_source"] == "DOCUMENTATION_SDD" else (" | ".join(x for x in r["business_rules"] if x) or r["description"])
            br.append([r["id"], ref, body, r["source_refs"][0]["path"] + f":{r['source_refs'][0]['line_start']}"])
    for r in docfr:
        rule = _doc_parts(r)[4]
        if rule: br.append([r["id"], "Validación de " + _doc_parts(r)[0], rule, r["source_refs"][0]["path"] + f":{r['source_refs'][0]['line_start']}"])
    grid(d, ["ID", "Origen", "Regla", "Fuente"], br, [1500, 1300, 5500, 1780]) if br else d.add_paragraph("No se han observado reglas de negocio (UNKNOWN).")
    # 9
    d.add_heading("9. Criterios de aceptación", 1)
    if sdd["scenarios"]:
        for s in sdd["scenarios"]:
            d.add_heading(f"{s['id']} — {s['title']}", 3)
            box(d, [f"{k} {v}" for k, v in s["steps"]])
            d.add_paragraph(f"Verifica: {s['linked_req'] or 'requisito no asociado'} · fuente {_src(s['path'], s['line'])}").runs[0].italic = True
    ca = [[r["id"], "\n".join(r["acceptance_criteria"]), "\n".join(r["test_scenarios"])] for r in R if r["evidence_source"] == "CODE" and (r["acceptance_criteria"] or r["test_scenarios"])]
    if ca:
        d.add_heading("Criterios derivados del código", 2); grid(d, ["Requisito", "Criterio", "Escenario de prueba"], ca, [1500, 4600, 3980])
    if not sdd["scenarios"] and not ca: d.add_paragraph("Sin criterios observados (UNKNOWN).")
    # 10
    d.add_heading("10. Pantallas, estados de interfaz y ciclo de vida", 1)
    if fs["screens"]:
        grid(d, ["Pantalla", "Ruta", "Título", "Campos", "Acciones", "Fuente"],
             [[s["component"], s["route"] or "—", s["title"], ", ".join(f"{f[0]} ({f[1]})" for f in s["fields"]), ", ".join(f"{x[0]} → {x[1] or 'UNKNOWN'}" for x in s["actions"]), _src(s["file"], s["line"])] for s in fs["screens"]],
             [1700, 1100, 2000, 2200, 1600, 1480])
        d.add_paragraph("Estados de interfaz (carga, vacío, error, detalle): no se observan en el código propio; deben definirse en la reconstrucción (UNKNOWN).")
    elif scr:
        grid(d, ["Componente", "Ruta", "Fuente"], [[s["component"], s["route"] or "—", f"{s['path']}:{s['line']}"] for s in scr])
    else:
        d.add_paragraph("La aplicación no tiene interfaz de usuario propia en el código analizado.")
    for s in sdd["states"]:
        grid(d, ["Objeto", "Estado", "Orden"], [[s["object"], x, i] for i, x in enumerate(s["states"], 1)], [2500, 6000, 1580])
    # 11
    d.add_heading("11. Interfaces e integraciones", 1)
    d.add_heading("11.1 Servicios que expone (consumidores declarados)", 2)
    grid(d, ["Consumidor", "Protocolo", "Contrato / endpoint", "Propósito", "Simétrica", "Fuente"],
         [[i["source"], i["protocol"], i["contract"] or i["endpoint"] or "—", i["purpose"], "Sí" if i.get("counterpart_declared") else "No", _src(i["evidence_path"], i["evidence_line"])] for i in fs["inbound"]], [1700, 1000, 2000, 2700, 800, 1880]) if fs["inbound"] else d.add_paragraph("Sin consumidores declarados en descriptor.")
    d.add_heading("11.2 Dependencias que consume", 2)
    grid(d, ["Destino", "Protocolo", "Endpoint", "Propósito", "Simétrica", "Fuente"],
         [[i["target"], i["protocol"], i["endpoint"] or "—", i["purpose"], "Sí" if i.get("counterpart_declared") else "No", _src(i["evidence_path"], i["evidence_line"])] for i in fs["outbound"]], [1700, 1000, 2300, 2400, 800, 1880]) if fs["outbound"] else d.add_paragraph("Sin dependencias declaradas en descriptor.")
    d.add_heading("11.3 Inventario completo de integraciones", 2)
    grid(d, ["ID", "Origen", "Destino", "Protocolo", "Mecanismo", "Estado", "Fuente"], [[i["id"], i["source"], i["target"], i["protocol"], i["mechanism"], i["status"], f"{i['evidence_path']}:{i['evidence_line']}"] for i in I])
    # 12
    d.add_heading("12. Requisitos no funcionales", 1)
    nfr = [[r["id"], r["title"], r["description"], _src(r["source_refs"][0]["path"], r["source_refs"][0]["line_start"])] for r in R if r["type"] == "NFR"]
    nfr += [[f"{p['process'][:40]}", "Rendimiento y volumen del proceso (BPMN)", f"SLA {p['sla']} · volumen {p['volume']}", _src(p["path"], p["line"])] for p in bp["processes"] if p.get("sla")]
    nfr += [[s["id"], f"SLA de actividad «{s['element']}»", f"{s['sla']} — {s['description'][:120]}", _src(s["path"], s["line"])] for s in bp["steps"] if _v(s["sla"])]
    grid(d, ["ID", "Requisito", "Métrica / criterio", "Fuente"], nfr, [1500, 2600, 4200, 1780]) if nfr else d.add_paragraph("Sin requisitos no funcionales observados (UNKNOWN).")
    # 13
    d.add_heading("13. Datos de ejemplo, referencia y configuración", 1)
    if sdd["scenarios"]:
        d.add_heading("13.1 Datos de partida de los escenarios (para pruebas y demo)", 2)
        grid(d, ["Escenario", "Datos de partida (Given)", "Resultado esperado (Then)"],
             [[s["id"], " / ".join(v for k, v in s["steps"] if k == "Given"), " / ".join(v for k, v in s["steps"] if k in ("Then", "And"))] for s in sdd["scenarios"]], [1200, 4400, 4480])
    cfg = [[r["id"], r["title"], r["description"], _src(r["source_refs"][0]["path"], r["source_refs"][0]["line_start"])] for r in R if r["type"] == "CFG"]
    if cfg:
        d.add_heading("13.2 Configuración y constantes observadas", 2); grid(d, ["ID", "Elemento", "Valor observado", "Fuente"], cfg, [1500, 2600, 4200, 1780])
    # 14-15
    d.add_heading("14. Datos y batch", 1)
    d.add_heading("14.1 Estructuras y operaciones de datos (código)", 2)
    grid(d, ["Entidad", "Atributo", "Tipo/operación", "Fuente"], [[x["entity"], x["attribute"] or "", x["type"], f"{x['path']}:{x['line']}"] for x in ents]) if ents else d.add_paragraph("No se han observado estructuras de datos en el código propio (UNKNOWN).")
    d.add_heading("14.2 Batch y planificación", 2)
    grid(d, ["Job", "Tipo", "Planificación", "Fuente"], [[j["job"], j["kind"], j["schedule"], f"{j['path']}:{j['line']}"] for j in jobs]) if jobs else d.add_paragraph("No se han observado jobs en el código propio.")
    d.add_heading("15. Seguridad y findings tecnológicos", 1)
    sec = [[r["id"], r["title"], r["description"], _src(r["source_refs"][0]["path"], r["source_refs"][0]["line_start"])] for r in R if r["type"] == "SEC"]
    if sec: d.add_heading("15.1 Comportamiento de seguridad observado", 2); grid(d, ["ID", "Control", "Comportamiento", "Fuente"], sec, [1500, 2400, 4400, 1780])
    d.add_heading("15.2 Findings", 2)
    grid(d, ["ID", "Severidad", "Título", "Impacto", "Recomendación", "Fuente"], [[f["id"], f["severity"], f["title"], f["impact"], f["recommendation"], f"{f['path']}:{f['line'] or ''}"] for f in F]) if F else d.add_paragraph("Sin findings.")
    d.add_heading("16. Checklist tecnológico (Anexo A, 341 puntos)", 1)
    c = collections.Counter(x["status"] for x in chk); d.add_paragraph(f"Resultado: {dict(c)}. Detalle completo en technology-checklist.csv.")
    grid(d, ["Punto", "Estado", "Evidencia", "Observación"], [[x["check_id"], x["status"], x["evidence"], x["observation"]] for x in chk if x["status"] != "UNKNOWN"])
    d.add_heading("17. Gaps y preguntas abiertas", 1)
    qs = [f"¿{_doc_parts(r)[2]} ({r['id']}) sigue vigente? No se ha localizado implementación en el código propio." for r in docfr if not (links.get(r['id'], {}).get('code') or links.get(r['id'], {}).get('screens'))]
    qs += [f"Participación de «{x['actor']}» no detallada en el BPMN." for x in fs["actors"] if x["kind"] == "Humano" and not x["steps"]]
    bullets(d, qs + sorted({g for r in R for g in r["gaps"]}))
    d.add_heading("Anexo A. Detalle atómico de requisitos", 1)
    for tp, title in [("FR", "Funcionales"), ("UI", "Interfaz de usuario"), ("FLD", "Campos"), ("BR", "Reglas de negocio"), ("INT", "Integración"), ("DATA", "Datos"),
                      ("BAT", "Batch"), ("SEC", "Seguridad"), ("CFG", "Configuración"), ("NFR", "No funcionales")]:
        rs = [r for r in R if r["type"] == tp]
        if not rs: continue
        d.add_heading(f"A.{tp} Requisitos {title} ({len(rs)})", 2)
        for r in rs:
            d.add_heading(f"{r['id']} — {r['title']}", 3)
            rows = [["Descripción", r["description"]], ["Estado / confianza", f"{r['status']} / {r['confidence']} — fuente {r['evidence_source']}"], ["Ciclo de vida", r["lifecycle"]],
                    ["Capacidad", r["capability"]], ["Entradas", r["inputs"]], ["Disparador", r["trigger"]], ["Lógica observada", r["processing_logic"]],
                    ["Reglas", " | ".join(x for x in r["business_rules"] if x)], ["Operaciones de datos", r["data_operations"]], ["Salidas", r["outputs"]],
                    ["Gestión de errores", r["error_handling"]], ["Seguridad", r["security"]], ["Integraciones", ", ".join(r["integrations"])],
                    ["Criterios de aceptación", "\n".join(r["acceptance_criteria"])], ["Escenarios de prueba", "\n".join(r["test_scenarios"])],
                    ["Evidencias", ", ".join(r["evidence_ids"])], ["Fuente", r["source_refs"][0]["permalink"]], ["Gaps", "\n".join(r["gaps"])]]
            kv(d, [x for x in rows if x[1] not in ("", None, "UNKNOWN") or x[0] in ("Descripción", "Fuente")])
    d.add_heading("Anexo B. Componentes", 1)
    grid(d, ["Componente", "Tipo", "Lenguaje", "Líneas", "Versión"], [[c["component"], c["type"], c["language"], c["lines"], c.get("version", "")] for c in comps])
    d.save(path)

def main():
    apps = rjson(GEN / "_work/apps.json"); reqs = rjsonl(ASIS / "requirements-master.jsonl"); fnd = rjson(GEN / "_work/findings.json"); ints = rjson(GEN / "_work/integrations.json")
    evid = rjson(GEN / "_work/evidence.json"); FS = rjson(GEN / "_work/functional_spec.json"); ents = rjson(GEN / "_work/entities.json"); jobs = rjson(GEN / "_work/jobs.json"); scr = rjson(GEN / "_work/screens.json")
    import csv
    for a in apps:
        aid = a["id"]; d = app_folder(a)
        R = [r for r in reqs if r["app_id"] == aid]; F = [f for f in fnd if f["app_id"] == aid]; I = [i for i in ints if aid in (i["source_id"], i["target_id"])]
        E = [e for e in evid if e.get("app_id") == aid]; chk = list(csv.DictReader(open(d / "technology-checklist.csv", encoding="utf-8")))
        comps = list(csv.DictReader(open(d / "components.csv", encoding="utf-8")))
        sdd_docx(a, R, F, I, E, chk, comps, [x for x in ents if x["app_id"] == aid], [x for x in jobs if x["app_id"] == aid], [x for x in scr if x["app_id"] == aid], d / f"SDD-AS-IS-{aid}.docx", FS[aid])
    print("rendered", len(apps))

if __name__ == "__main__":
    main()
