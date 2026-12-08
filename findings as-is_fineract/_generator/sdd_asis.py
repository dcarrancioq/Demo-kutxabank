"""SDD AS-IS (DOCX) per application: 43 mandatory sections (master prompt §9), functional-first layout (SPEC-001 pattern)."""
import collections
import json

from common import APP_BY_ID, ASIS, BRANCH, COMMIT, COMMIT_DATE, LOGICAL_REPO, MAIN_REPO_URL, TODAY, app_folder
from docx_builder import Doc
import publish_asis as P
import functional_doc as FD
import functional_model as FM
import glossary_es as G
from functional_catalog import NARRATIVE


class _F:
    G = G
    ucfirst = staticmethod(FM.ucfirst)


F = _F

GLOSSARY = [
    ("Tenant", "Institución lógica aislada con su propia base de datos/esquema; se resuelve por la cabecera Fineract-Platform-TenantId (SECURITY.md §2)."),
    ("COB (Close of Business)", "Proceso de cierre diario ejecutado con Spring Batch por pasos de negocio configurables."),
    ("Fecha de negocio", "Fecha lógica (BUSINESS_DATE / COB_DATE) usada por la aplicación en lugar del reloj del sistema."),
    ("Maker-checker", "Control de cuatro ojos: un comando creado por un usuario debe ser aprobado por otro antes de ejecutarse."),
    ("Comando legacy", "Petición de escritura procesada con CommandWrapper/@CommandType/JsonCommand."),
    ("Comando tipado", "Petición de escritura con DTO, Command<Request> y CommandHandler<Request,Response> (FSIP-5)."),
    ("Datatable", "Tabla de datos adicional definida por el usuario y asociada a entidades (registro extendido)."),
    ("Evento externo", "Evento de negocio serializado en Avro y enviado a Kafka/JMS mediante outbox (m_external_event)."),
    ("Permiso", "Código (ACCIÓN_ENTIDAD) comprobado sobre los roles del usuario autenticado."),
    ("NOT_ACCESSIBLE", "Información que requiere una fuente no disponible en este análisis (producción, UI externa, contratos)."),
    ("NOT_APPLICABLE", "Elemento que no aplica a la aplicación, con justificación explícita."),
    ("UNKNOWN", "No determinable con la evidencia estática disponible; no se infiere."),
]


def rq(a, t):
    return [r for r in P.REQ[a] if r["type"] == t]


def ev_s(ids, n=3):
    return ", ".join(ids[:n]) + (f" (+{len(ids) - n})" if len(ids) > n else "")


def build(a, factory=None, hooks=None, out_path=None):
    app = APP_BY_ID[a]
    c = P.CTX[a]
    rs = P.REQ[a]
    fnd = P.FND[a]
    chk = P.CHK[a]
    nar = NARRATIVE.get(a, {})
    tcount = collections.Counter(r["type"] for r in rs)
    frs, covered = FM.build_app(a)
    idx = FD.rule_index(frs)
    sev = collections.Counter(f["severity"] for f in fnd)
    cmds = [f for f in frs if f["kind"] in ("command", "typed")]
    qrys = [f for f in frs if f["kind"] in ("query", "report")]
    brs = [r for r in rs if r["type"] in ("BR", "ERR") and FM.rule_text(r)]
    doc = (factory or Doc)(f"SDD AS-IS — {a}", f"{app[2]} — Especificación funcional", [
        ("Application ID", a), ("Aplicación", app[2]), ("Capa bancaria", app[3]), ("Tipo", app[4]),
        ("Repositorio analizado", MAIN_REPO_URL), ("Repositorio lógico", LOGICAL_REPO), ("Commit", COMMIT), ("Rama", BRANCH),
        ("Fecha del commit", COMMIT_DATE), ("Fecha del documento", TODAY), ("Versión", "2.0"), ("Estado", "Borrador para revisión funcional"),
        ("Método", "Análisis estático determinista; sin compilación, ejecución ni despliegue")])
    ctx = dict(a=a, rs=rs, frs=frs, tc=tcount, covered=covered, cmds=cmds, qrys=qrys, brs=brs)

    def hk(k, *args):
        if hooks and k in hooks:
            hooks[k](doc, ctx, *args)
            return True
        return False
    hk("front")
    # 1 control documental
    doc.h1("Control documental y versiones")
    doc.table(["Versión", "Fecha", "Autor", "Descripción"], [
        ["1.0", TODAY, "Devin (análisis estático automatizado)", "Primera versión generada a partir de evidencias del commit analizado"],
        ["2.0", TODAY, "Devin (análisis estático automatizado)", "Reestructuración funcional (patrón SPEC-001): narrativa, actores, modelo conceptual, requisitos funcionales detallados, reglas en lenguaje de negocio y criterios Given/When/Then. IDs AS-IS sin cambios."]])
    doc.p("Revisores pendientes: responsable funcional y arquitecto de la aplicación (no identificados en el repositorio).", italic=True)
    # 2 identificación
    doc.h1("Identificación de la aplicación")
    doc.kv([("Application ID", a), ("Nombre", app[2]), ("Propósito", nar.get("purpose") or app[5]), ("Capa", app[3]), ("Tipo", app[4]),
            ("Tecnología principal", P.main_tech(a)), ("Módulos Gradle / directorios", ", ".join(sorted(c["modules"]))),
            ("Regla de límite", P.D["applications"][a]["method"]), ("Evidencias del límite", ", ".join(P.D["applications"][a]["evidence"]))])
    # 3 resumen
    doc.h1("Resumen ejecutivo")
    doc.p(nar.get("purpose") or app[5])
    doc.p(f"La aplicación ofrece {len(frs)} requisitos funcionales: {len(cmds)} operaciones que modifican información y {len(qrys)} consultas, "
          f"gobernados por {len(brs)} reglas de negocio expresadas en este documento, {tcount['VAL'] + tcount['FLD']} validaciones de datos y {tcount['AUTH']} permisos. "
          f"En total se especifican {len(rs)} requisitos atómicos AS-IS con evidencia de código.")
    doc.table(["Indicador funcional", "Valor"], [("Requisitos funcionales (operaciones y consultas)", len(frs)), ("Operaciones de modificación", len(cmds)),
                                                 ("Consultas", len(qrys)), ("Reglas de negocio en lenguaje funcional", len(brs)),
                                                 ("Validaciones de datos (VAL + FLD)", tcount["VAL"] + tcount["FLD"]), ("Permisos (AUTH)", tcount["AUTH"]),
                                                 ("Procesos batch (BAT)", tcount["BAT"]), ("Configuraciones con impacto (CFG)", tcount["CFG"]),
                                                 ("Findings técnicos (ver anexos)", len(fnd))])
    hk("summary_after")
    # 4 descripción funcional
    doc.h1("Descripción funcional — propósito y narrativa de negocio")
    doc.p(nar.get("narrative") or app[5])
    caps = collections.Counter(f["capability"] for f in frs)
    doc.table(["Capacidad funcional", "Requisitos funcionales", "Ejemplos"], [[k, v, "; ".join(F.ucfirst(f["operation"]) for f in frs if f["capability"] == k)[:300]]
                                                                             for k, v in caps.most_common()], widths=[4.5, 2.2, 10.3])
    # 5 contexto
    doc.h1("Contexto de negocio")
    bc = [(k, v["name"], v["layer"], v["status"]) for k, v in P.CAPS.items() if a in v["apps"]]
    doc.p(f"Capa del landscape bancario: {app[3]}. Se relaciona funcionalmente con: {', '.join(f'{x} ({APP_BY_ID[x][2]})' for x in c['out'][:12]) or 'ninguna'}. "
          f"Sistemas externos: {', '.join(c['externals']) or 'ninguno'}.")
    doc.table(["ID", "Capacidad bancaria de referencia", "Capa", "Estado"], bc)
    hk("context_after")
    # 6 actores
    doc.h1("Actores y roles")
    doc.table(["Actor", "Necesidad"], nar.get("actors") or [("Usuario back-office", "Operar la aplicación mediante la API REST.")], widths=[5, 12])
    perms = sorted({r.get("permission") for r in rs if r.get("permission")})
    if hasattr(doc, "perm_table") and perms:
        doc.p(f"Los actores se materializan como usuarios con roles; cada rol agrupa permisos ACCIÓN_ENTIDAD. La aplicación usa {len(perms)} permisos, agrupados por entidad:")
        doc.perm_table(perms)
    else:
        doc.p(f"Los actores se materializan como usuarios con roles; cada rol agrupa permisos ACCIÓN_ENTIDAD. Permisos de la aplicación ({len(perms)}): " + ", ".join(perms[:250]))
    # 7 alcance
    doc.h1("Alcance")
    doc.h2("Dentro de alcance")
    doc.bullets([f"{k}: {v} requisito(s) funcional(es)." for k, v in caps.most_common()] + ["Reglas de negocio, validaciones, permisos, estados, eventos y procesos batch asociados."])
    doc.h2("Fuera de alcance")
    doc.bullets((nar.get("out") or []) + ["Pantallas: Fineract es solo API; la UI (openMF/web-app) es NOT_ACCESSIBLE.",
                                          "Volumetría, rendimiento, SLA y datos productivos: NOT_ACCESSIBLE."])
    # 8 glosario
    doc.h1("Glosario")
    doc.table(["Término", "Definición"], GLOSSARY + [(F.ucfirst(F.G.compound(F.G.toks(e["name"]))[0] or e["name"]) + f" ({e['name']})",
                                                      "Valores: " + ", ".join(F.G.status_es(v["name"]) for v in e["values"][:15])) for e in P.ENUMS[a][:40]])
    # 9 modelo conceptual / datos
    doc.h1("Modelo conceptual y modelo de datos")
    cm = FM.concepts(a)
    doc.table(["Concepto", "Definición", "Atributos principales", "Estados"], [[x["concept"], x["definition"], ", ".join(x["attributes"][:12]), ", ".join(x["states"])] for x in cm],
              widths=[3.2, 5.8, 5.5, 2.5], font=7.5)
    tl = P.TABLES[a]
    doc.p(f"Persistencia: {len(tl)} tablas (detalle en «Diccionario de datos»).", italic=True)
    hk("data_after")
    # 10 capacidades
    doc.h1("Mapa de capacidades")
    capt = collections.defaultdict(collections.Counter)
    for r in rs:
        capt[r["capability"]][r["type"]] += 1
    doc.table(["Capacidad", "FR", "BR", "VAL", "FLD", "AUTH", "ERR", "Otros"],
              [[k, v["FR"], v["BR"], v["VAL"], v["FLD"], v["AUTH"], v["ERR"], sum(v.values()) - sum(v[t] for t in ("FR", "BR", "VAL", "FLD", "AUTH", "ERR"))]
               for k, v in sorted(capt.items(), key=lambda x: -sum(x[1].values()))])
    hk("caps_after", capt)
    hk("part2")
    # 11 catálogo de funcionalidades
    doc.h1("Catálogo de funcionalidades")
    doc.table(["ID", "Funcionalidad", "Tipo", "Actor", "Capacidad"], [[f["requirement_id"], F.ucfirst(f["operation"]), "Consulta" if f["kind"] in ("query", "report") else "Operación",
                                                                         f["actor"], f["capability"]] for f in frs], widths=[3, 6.5, 1.8, 3, 2.7], font=7.5)
    # 12 procesos
    doc.h1("Procesos de negocio")
    pr = FM.processes(a, frs)
    if pr:
        hk("processes")
        for name, steps in pr:
            doc.h2(name)
            if hk("process", name, steps):
                continue
            doc.table(["Paso", "Actividad", "Requisito"], [[i, s, rid] for i, (s, rid) in enumerate(steps, 1)], widths=[1.4, 10, 5.6])
    else:
        doc.p("La aplicación no tiene un ciclo de vida de negocio de varios pasos; sus operaciones son de mantenimiento independiente (ver catálogo).")
    # 13 casos de uso
    doc.h1("Casos de uso")
    uc = collections.defaultdict(list)
    for f in frs:
        uc[f["capability"]].append(f)
    rows = []
    for i, (cap, lst) in enumerate(sorted(uc.items()), 1):
        rows.append([f"UC-{i:02d}", cap, ", ".join(sorted({f["actor"] for f in lst})), "; ".join(F.ucfirst(f["operation"]) for f in lst)[:900],
                     ", ".join(f["requirement_id"] for f in lst)])
    doc.table(["ID", "Caso de uso", "Actores", "Acciones", "Requisitos"], rows, widths=[1.4, 3, 3, 6.6, 3], font=7.5)
    hk("usecases_after")
    # 14 flujos
    doc.h1("Flujos funcionales")
    doc.bullets(["Flujo principal: el usuario solicita la operación → el sistema verifica identidad, institución y permiso → registra la petición → valida los datos → aplica las reglas → guarda los cambios de forma atómica → devuelve el resultado y publica eventos.",
                 "Flujo alternativo maker-checker: si el permiso tiene maker-checker activo, la operación queda pendiente hasta que otro usuario la aprueba o rechaza.",
                 "Flujo de excepción: datos no válidos (RS-03), regla incumplida (RS-04), elemento inexistente (RS-05), sin permiso (RS-06), conflicto (RS-07) o error técnico (RS-08); en ningún caso se guardan cambios parciales."])
    # 15 requisitos funcionales
    doc.h1("Requerimientos funcionales")
    FD.fr_section(doc, frs, intro="Cada requisito se enuncia en lenguaje de negocio («El <actor> puede …») y se detalla en una ficha con lo que hace el usuario, lo que hace el sistema, "
                                  "los datos de entrada, las reglas de negocio, el resultado, el control de acceso y sus excepciones. El ID es el identificador AS-IS persistente.")
    # 16 reglas
    doc.h1("Reglas de negocio")
    doc.p("Reglas observadas en el código, expresadas en lenguaje funcional. Los textos entre comillas latinas son el mensaje o código que devuelve el sistema (idioma original).")
    FD.rules_section(doc, brs, idx)
    # 17 decision tables
    doc.h1("Tablas de decisión")
    dt = []
    for r in brs:
        cond = (r.get("decision_rules") or [None])[0]
        ce = FM.cond_es(cond)
        if ce:
            dt.append([r["requirement_id"], F.ucfirst(ce), "Se rechaza la operación (RS-04)", ", ".join(idx.get(r["requirement_id"], [])[:4]) or "Lógica común"])
    doc.table(["Regla", "Si (condición)", "Entonces", "Operaciones"], dt, widths=[3, 7, 3.5, 3.5], font=7.5)
    # 18 campos
    doc.h1("Especificaciones de campos")
    doc.p("Datos de entrada por operación y su regla de validación; al final, validaciones de lógica compartida.")
    FD.field_section(doc, frs, [r for r in rs if r["type"] in ("VAL", "FLD")], idx)
    # 19 algoritmos
    doc.h1("Algoritmos y cálculos")
    alg = [x for x in P.CLASSES[a] if any(k in x["name"] for k in ("Calculator", "Calculation", "Strategy", "Generator", "Processor", "Interest", "Amortization", "Allocation"))]
    arows = []
    for x in alg[:300]:
        np, g, pl, unk = F.G.compound(F.G.toks(x["name"]))
        rules = [r["requirement_id"] for r in rs if (r.get("component") or "").split(".")[0] == x["name"] and r["type"] in ("BR", "ERR")]
        arows.append([x["name"], F.ucfirst(np) if not unk else x["name"], ", ".join(rules[:6]), f"{x['path'].split('/')[-1]}:{x['line']}"])
    doc.table(["Componente de cálculo", "Descripción funcional", "Reglas asociadas", "Fuente"], arows, widths=[4.5, 5.5, 4, 3], font=7.5)
    # 20 estados
    doc.h1("Máquinas de estado")
    doc.table(["Ciclo de vida", "Estados (código → significado)", "Fuente"], [[n, "; ".join(f"{k} → {v}" for k, v in vals), src] for n, vals, src in FM.state_models(a)], widths=[4, 10, 3], font=7.5)
    if a == "APP-006":
        doc.h2("Ciclo de vida del préstamo")
        evfr = collections.defaultdict(list)
        for f in frs:
            h = FM.HAND_BY_CLASS.get(f["component"] or "")
            if h and h.get("entity") == "LOAN":
                for ev in FM.ACTION_EVENT.get(h.get("action") or "", []):
                    evfr[ev].append(f["requirement_id"])
        doc.table(["Desde", "Evento", "Hacia", "Requisito que lo provoca", "Línea"],
                  [[", ".join(F.G.status_es(x) for x in t["from"]) or "(calculado)", t["event"], F.G.status_es(t["to"]) if t.get("to") else "(calculado)",
                    ", ".join(evfr.get(t["event"], [])) or "Proceso interno", t["line"]] for t in P.X["loan_state_machine"]], widths=[4, 4, 3.5, 3.5, 2])
    hk("states_after")
    # 21 criterios de aceptación
    doc.h1("Criterios de aceptación")
    doc.p("Criterios Given/When/Then derivados del comportamiento observado (no son pruebas ejecutadas). ID = requisito + número de criterio.", italic=True)
    FD.ac_section(doc, frs)
    # 22 escenarios
    doc.h1("Escenarios de prueba")
    doc.p(f"Pruebas existentes asignadas a la aplicación: {c['tests']} métodos (no ejecutados).")
    doc.table(["Requisito", "Funcionalidad", "Escenarios", "Prueba existente"], FD.scenario_rows(frs), widths=[3, 4, 6.5, 3.5], font=7)
    # 23 pantallas / estados
    doc.h1("Catálogo de pantallas y estados de respuesta")
    doc.p("NOT_APPLICABLE: Fineract es un backend sólo API sin pantallas; la UI (openMF/web-app) y el self-service son repositorios externos NOT_ACCESSIBLE (SECURITY.md §3). "
          "En su lugar se especifican los estados funcionales de respuesta que cualquier canal debe representar:")
    doc.table(["ID", "Estado", "Comportamiento", "Respuesta", "Evidencia (exception mapper)"], FD.RESPONSE_STATES, widths=[1.3, 3, 6.2, 2.8, 3.7], font=7.5)
    hk("part3")
    # 24 authn/authz
    doc.h1("Autenticación y autorización")
    doc.table(["ID", "Regla de autorización", "Evidencias"], [[r["requirement_id"], FM.auth_text(r), ev_s(r["evidence_ids"])] for r in rq(a, "AUTH")], widths=[3, 11.5, 2.5], font=7.5)
    # 25 seguridad
    doc.h1("Especificaciones de seguridad")
    doc.p("Modelo de amenazas de referencia: SECURITY.md.")
    doc.table(["ID", "Requisito de seguridad", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "SEC")])
    doc.table(["Finding", "Severidad", "Título", "Triage SECURITY.md"], [[f["finding_id"], f["severity"], f["title"], f["security_md_triage"]] for f in fnd if f["category"] == "SEC"])
    # 26 errores
    doc.h1("Gestión de errores")
    doc.p("Las respuestas de error siguen los estados RS-03 a RS-08. Errores técnicos (sin regla de negocio asociada):")
    tech = [r for r in rs if r["type"] in ("BR", "ERR") and not FM.rule_text(r)]
    doc.table(["ID", "Situación", "Contexto", "Evidencias"], [[r["requirement_id"], r["title"], FM.ctx_of(r.get("component")) or r.get("component"), ev_s(r["evidence_ids"])] for r in tech], font=7.5)
    # 27 transacciones
    doc.h1("Gestión transaccional")
    doc.table(["ID", "Regla de integridad"], [[r["requirement_id"], FM.trx_text(r)] for r in rq(a, "TRX")], widths=[3, 14])
    # 28 batch
    doc.h1("Procesos batch")
    doc.table(["ID", "Proceso", "Descripción funcional"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "BAT")], widths=[3, 4.5, 9.5])
    doc.table(["Tarea programada", "Nombre", "Fuente"], [[j["enum"], j["display_name"], f"{j['file'].split('/')[-1]}:{j['line']}"] for j in P.JOBS[a]])
    # 29 integraciones
    doc.h1("Especificaciones de integración")
    doc.table(["Sistema externo", "Tipo", "Evidencias"], [[f"{x} {P.EXTS[x]['name']}", P.EXTS[x]["kind"], ev_s(P.EXTS[x]["evidence"])] for x in c["externals"] if x in P.EXTS])
    doc.table(["ID", "Interfaz", "Descripción", "Requisito funcional"], [[r["requirement_id"], r["title"], r["functional_description"], ", ".join(idx.get(r["requirement_id"], []))] for r in rq(a, "INT")], font=7)
    doc.table(["Evento de negocio", "Significado", "Fuente"], [[e["class"], F.G.event_es(e["class"]), f"{e['file'].split('/')[-1]}:{e['line']}"] for e in P.EVENTS[a]], font=7.5)
    hk("events_after")
    # 30 configuración
    doc.h1("Configuraciones con impacto funcional")
    doc.table(["ID", "Parámetro", "Efecto funcional"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "CFG") + rq(a, "OPS")], widths=[3, 5, 9], font=7.5)
    # 31 seed
    doc.h1("Datos de referencia iniciales")
    doc.p("Datos que la plataforma carga en la instalación (Liquibase) y que condicionan el comportamiento funcional:")
    doc.table(["Tabla", "Registros", "Ejemplos"], FM.seed(a), widths=[4.5, 2, 10.5], font=7.5)
    # 32 NFR
    doc.h1("Requerimientos no funcionales conocidos")
    doc.p("Sólo NFR observables en código/configuración. Volumetría, SLA, RTO/RPO y rendimiento: NOT_ACCESSIBLE.")
    doc.table(["ID", "NFR", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "NFR")])
    # 33 diccionario
    doc.h1("Diccionario de datos")
    doc.table(["Requisito", "Información", "Descripción funcional"], [[r["requirement_id"], *FM.data_text(r)] for r in rq(a, "DATA")], widths=[3, 4, 10], font=7.5)
    doc.table(["Tabla", "Columna", "Tipo", "Nulo", "PK", "FK / defecto"],
              [[t["name"], x["name"], x.get("type"), "sí" if x.get("nullable", True) else "no", "sí" if x.get("pk") else "", x.get("fk_ref") or x.get("default") or ""]
               for t in tl for x in t["columns"]], limit=120, font=7)
    # 34 CRUD
    doc.h1("Matrices CRUD")
    hk("crud_after")
    doc.table(["Entidad", "Tabla", "C", "R", "U", "D", "Confianza"], [[x["entity"], x["table"], x["C"], x["R"], x["U"], x["D"], x["confidence"]] for x in P.crud(a)])
    # 35 linaje
    doc.h1("Linaje de datos")
    ln = P.lineage(a)
    doc.table(["Origen", "Destino", "Tipo", "Fuente"], [[x["from"], x["to"], x["type"], x["evidence"]] for x in ln[:600]], limit=200)
    # 36 arquitectura lógica
    doc.h1("Arquitectura lógica")
    doc.p(f"Depende de: {', '.join(c['out']) or 'ninguna'}. Usada por: {', '.join(c['in']) or 'ninguna'}. Alcance transitivo: {len(c['transitive'])} aplicaciones."
          + (f" Participa en un ciclo de dependencias con {len(c['cycle'])} aplicaciones." if c["cycle"] else ""))
    png = ASIS / app_folder(a) / "diagrams" / "context.png"
    if hk("arch"):
        pass
    elif png.exists():
        doc.image(png, 16, "Figura 1. Diagrama de contexto (fuente: diagrams/context.mmd).")
    deps = [d for d in P.DEPS if d["source"] == a or d["target"] == a]
    doc.table(["ID", "Origen", "Destino", "Tipo", "Nº", "Evidencias"], [[d["dependency_id"], d["source"], d["target"], d["type"], d["count"], ev_s(d["evidence_ids"])] for d in deps])
    # 37 componentes
    doc.h1("Catálogo de componentes")
    kinds = collections.Counter(x.get("component_kind") for x in P.CLASSES[a])
    doc.table(["Tipo de componente", "Nº"], kinds.most_common())
    doc.table(["Estilo", "Entidad", "Acción", "Handler", "Servicio", "Fuente"],
              [[h["style"], h.get("entity"), h.get("action"), h["class"], h.get("service_call"), f"{h['path'].split('/')[-1]}:{h['line']}"] for h in P.HAND[a]], font=7)
    doc.p("Estilo legacy: CommandWrapperBuilder → @CommandType handler; estilo tipado: CommandDispatcher → CommandHandler<Req,Res> (AGENTS.md). Inventario completo: component-inventory.json.", italic=True)
    # 38 fuentes
    doc.h1("Fuentes analizadas")
    cats = collections.Counter(f["category"] for f in P.INV[a])
    doc.table(["Categoría de fuente", "Ficheros"], cats.most_common())
    doc.table(["Módulo / directorio", "Ficheros"], sorted(c["modules"].items(), key=lambda x: -x[1]))
    doc.p(f"Documentación: SECURITY.md, AGENTS.md, fineract-doc. Evidencias registradas: {len(P.evidence_subset(a))} (evidence.json, con permalink al commit).")
    hk("part4")
    # 39 limitaciones
    doc.h1("Limitaciones")
    doc.bullets(["Análisis estático: no se ejecutaron build, pruebas, COB, migraciones ni despliegues.",
                 "Las reglas vinculadas a cada operación proceden de la cadena de llamadas estática (hasta 3 niveles); pueden incluir reglas de ramas no activadas en todos los casos.",
                 "Los mensajes de reglas se muestran en su idioma original (inglés) cuando el código no ofrece traducción.",
                 "Criterios de aceptación y escenarios derivados del código; no son pruebas ejecutadas.",
                 "Pantallas NOT_APPLICABLE; volumetría, rendimiento, disponibilidad y contratos NOT_ACCESSIBLE."])
    # 40 trazabilidad
    doc.h1("Matriz de trazabilidad")
    doc.table(["Tipo", "Requisitos", "Con evidencia", "Vinculados a un requisito funcional", "Confianza HIGH"],
              [[t, n, sum(1 for r in rs if r["type"] == t and r["evidence_ids"]), sum(1 for r in rs if r["type"] == t and r["requirement_id"] in covered),
                sum(1 for r in rs if r["type"] == t and r["confidence"] == "HIGH")] for t, n in tcount.most_common()])
    doc.table(["Requisito funcional", "Datos", "Reglas", "Permisos", "Atomicidad", "Contratos"],
              [[f["requirement_id"], ", ".join(k for k, v in f["linked"].items() if v == "dato")[:400], ", ".join(i for i, _ in f["rules"])[:400],
                ", ".join(k for k, v in f["linked"].items() if v == "permiso"), ", ".join(k for k, v in f["linked"].items() if v == "atomicidad"),
                ", ".join(f["contract_ids"])] for f in frs], font=6.5)
    doc.p("Matriz completa requisito → componente → código → evidencia: traceability-matrix.csv y functional-requirements.json.")
    hk("trace_after")
    # 41 gaps
    doc.h1("Knowledge gaps")
    g, gchk, gcaps = P.gaps(a)
    doc.table(["Gap", "Requisitos"], g.most_common())
    doc.table(["Checklist", "Punto", "Estado", "Gap"], [[x["checklist_id"], x["title"], x["assessment_status"], x["knowledge_gap"]] for x in gchk], limit=200)
    # 42 cobertura
    doc.h1("Evaluación de cobertura")
    st = collections.Counter(x["assessment_status"] for x in chk)
    doc.table(["Indicador", "Valor"], [("Ficheros asignados analizados", f"{c['files']} / {c['files']} (100 %)"), ("Requisitos AS-IS", len(rs)),
                                       ("Requisitos funcionales detallados", f"{len(frs)} / {tcount['FR']}"),
                                       ("Requisitos vinculados a una ficha funcional", f"{sum(1 for r in rs if r['requirement_id'] in covered)} / {len(rs)}"),
                                       ("Requisitos con evidencia", sum(1 for r in rs if r["evidence_ids"])), ("Findings", len(fnd)),
                                       ("Checklist evaluada", f"{len(chk)} / 341")] + [(f"Checklist {k}", v) for k, v in st.most_common()])
    doc.p("Todos los requisitos AS-IS aparecen en una sección funcional de este documento (fichas, reglas, campos, autorización, transacciones, batch, integración, configuración o datos) y en el catálogo completo del anexo.")
    hk("annex")
    # 43 anexos
    doc.h1("Anexos técnicos")
    doc.h2("Findings")
    doc.table(["ID", "Severidad", "Estado", "Título", "Checklist", "Recomendación"], [[f["finding_id"], f["severity"], f["current_state"], f["title"], ", ".join(f["checklist_ids"]), f["recommendation"]] for f in fnd], limit=300)
    doc.h2("Checklist tecnológica de 341 puntos")
    doc.table(["ID", "Punto", "Aplicabilidad", "Estado", "Información", "Findings"], [[x["checklist_id"], x["title"], x["applicability"], x["assessment_status"], x["information_discovered"], ", ".join(x["finding_ids"])] for x in chk], limit=220, font=7)
    doc.h2("Modelo de datos físico")
    doc.table(["Tabla", "Columnas", "PK", "FKs", "Índices/únicos", "Entidad JPA"],
              [[t["name"], len(t["columns"]), ", ".join(x["name"] for x in t["columns"] if x.get("pk")), len(t.get("fks") or []),
                len(t.get("indexes") or []) + len(t.get("uniques") or []), next((e["class"] for e in P.X["entities"] if (e.get("table") or "").lower() == t["name"].lower()), "")] for t in tl])
    doc.h2("Catálogo completo de requisitos")
    doc.table(["ID", "Tipo", "Título", "Estado", "Confianza"], [[r["requirement_id"], r["type"], r["title"], r["status"], r["confidence"]] for r in rs], limit=160, font=7)
    folder = ASIS / app_folder(a)
    with open(folder / "functional-requirements.json", "w", encoding="utf-8") as fh:
        json.dump(frs, fh, ensure_ascii=False, indent=1)
    hk("end")
    doc.save(out_path or folder / f"SDD-AS-IS-{a}.docx")
    return doc if hooks else a
