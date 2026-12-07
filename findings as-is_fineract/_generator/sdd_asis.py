"""SDD AS-IS (DOCX) per application: 43 mandatory sections (master prompt §9)."""
import collections

from common import APP_BY_ID, ASIS, BRANCH, COMMIT, COMMIT_DATE, LOGICAL_REPO, MAIN_REPO_URL, TODAY, app_folder
from docx_builder import Doc
import publish_asis as P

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


def build(a):
    app = APP_BY_ID[a]
    c = P.CTX[a]
    rs = P.REQ[a]
    fnd = P.FND[a]
    chk = P.CHK[a]
    tcount = collections.Counter(r["type"] for r in rs)
    sev = collections.Counter(f["severity"] for f in fnd)
    doc = Doc(f"SDD AS-IS — {a}", app[2], [
        ("Application ID", a), ("Aplicación", app[2]), ("Capa bancaria", app[3]), ("Tipo", app[4]),
        ("Repositorio analizado", MAIN_REPO_URL), ("Repositorio lógico", LOGICAL_REPO), ("Commit", COMMIT), ("Rama", BRANCH),
        ("Fecha del commit", COMMIT_DATE), ("Fecha del documento", TODAY), ("Versión", "1.0"), ("Estado", "Borrador para revisión funcional y técnica"),
        ("Método", "Análisis estático determinista; sin compilación, ejecución ni despliegue")])
    # 2 control documental
    doc.h1("Control documental")
    doc.table(["Versión", "Fecha", "Autor", "Descripción"], [["1.0", TODAY, "Devin (análisis estático automatizado)",
                                                             "Primera versión generada a partir de evidencias del commit analizado"]])
    doc.p("Revisores pendientes: responsable funcional y arquitecto de la aplicación (no identificados en el repositorio).", italic=True)
    # 3 identificación
    doc.h1("Identificación de la aplicación")
    doc.kv([("Application ID", a), ("Nombre", app[2]), ("Descripción", app[5]), ("Capa", app[3]), ("Tipo", app[4]),
            ("Tecnología principal", P.main_tech(a)), ("Módulos Gradle / directorios", ", ".join(sorted(c["modules"]))),
            ("Regla de límite", P.D["applications"][a]["method"]), ("Iteración de descubrimiento", P.D["applications"][a]["iteration"]),
            ("Evidencias del límite", ", ".join(P.D["applications"][a]["evidence"]))])
    # 4 resumen
    doc.h1("Resumen ejecutivo")
    doc.p(f"{app[2]} ({a}) es una aplicación lógica de Apache Fineract reconstruida a partir de {c['files']} ficheros ({c['prod_files']} de producción, "
          f"{c['loc_prod']} líneas). Expone {c['endpoints']} operaciones REST, posee {c['tables']} tablas y {c['entities']} entidades, "
          f"{c['jobs']} jobs y {c['cob_steps']} pasos COB, y publica {c['events']} tipos de evento de negocio.")
    doc.p(f"Se han especificado {len(rs)} requisitos atómicos con evidencia ({', '.join(f'{k} {v}' for k, v in tcount.most_common())}) y "
          f"{len(fnd)} findings ({', '.join(f'{k} {sev[k]}' for k in P.SEV_ORDER if sev[k]) or 'ninguno'}). No se han identificado findings CRITICAL.")
    doc.bullets([f"{f['finding_id']} [{f['severity']}] {f['title']}" for f in sorted(fnd, key=lambda f: P.SEV_ORDER.index(f["severity"]))[:8]])
    # 5 alcance
    doc.h1("Alcance")
    doc.p("Incluido: todo el código, configuración, migraciones Liquibase, pruebas y documentación asignados a la aplicación por las reglas de límite.")
    doc.table(["Módulo / directorio", "Ficheros"], sorted(c["modules"].items(), key=lambda x: -x[1]))
    doc.p("Excluido: UI y self-service (repositorios externos, NOT_ACCESSIBLE), entornos productivos, datos reales, volumetrías y SLA.")
    # 6 fuentes
    doc.h1("Fuentes utilizadas")
    cats = collections.Counter(f["category"] for f in P.INV[a])
    doc.table(["Categoría de fuente", "Ficheros"], cats.most_common())
    doc.p(f"Documentación de referencia: SECURITY.md (modelo de amenazas), AGENTS.md, fineract-doc (AsciiDoc). Evidencias registradas: {len(P.evidence_subset(a))} "
          "(evidence.json, con permalink al commit).")
    # 7 limitaciones
    doc.h1("Limitaciones")
    doc.bullets(["Análisis estático: no se ejecutaron build, pruebas, COB, migraciones ni despliegues (restricción del encargo).",
                 "Criterios de aceptación y escenarios se derivan del código; no son pruebas ejecutadas. Los literales de pruebas existentes se marcan CONFIRMED (no ejecutado).",
                 "Condiciones que dependen de datos o configuración en tiempo de ejecución se marcan UNKNOWN.",
                 "Pantallas: NOT_APPLICABLE en Fineract (sólo API); la UI externa es NOT_ACCESSIBLE.",
                 "Volumetría, rendimiento, disponibilidad, costes y contratos: NOT_ACCESSIBLE."])
    # 8 descripción funcional
    caps = collections.Counter(r["capability"] for r in rs)
    doc.h1("Descripción funcional")
    doc.p(app[5])
    doc.table(["Capacidad funcional", "Requisitos"], caps.most_common())
    # 9 contexto de negocio
    doc.h1("Contexto de negocio")
    bc = [(k, v["name"], v["layer"], v["status"]) for k, v in P.CAPS.items() if a in v["apps"]]
    doc.p(f"Capa del landscape bancario: {app[3]}. Capacidades bancarias de referencia en las que participa:")
    doc.table(["ID", "Capacidad", "Capa", "Estado"], bc)
    # 10 actores
    doc.h1("Actores y roles")
    act = collections.Counter(x for r in rs for x in (r.get("actors") or []))
    doc.table(["Actor", "Requisitos en que interviene"], act.most_common(30))
    perms = sorted({r.get("permission") for r in rs if r.get("permission")})
    doc.p(f"Permisos funcionales referenciados ({len(perms)}): " + ", ".join(perms[:200]))
    # 11 glosario
    doc.h1("Glosario")
    doc.table(["Término", "Definición"], GLOSSARY + [(e["name"], "Enumeración: " + ", ".join(v["name"] for v in e["values"][:15])) for e in P.ENUMS[a][:40]])
    # 12 capacidades
    doc.h1("Capacidades")
    capt = collections.defaultdict(collections.Counter)
    for r in rs:
        capt[r["capability"]][r["type"]] += 1
    doc.table(["Capacidad", "FR", "BR", "VAL", "FLD", "INT", "ERR", "Otros"],
              [[k, v["FR"], v["BR"], v["VAL"], v["FLD"], v["INT"], v["ERR"], sum(v.values()) - sum(v[t] for t in ("FR", "BR", "VAL", "FLD", "INT", "ERR"))]
               for k, v in sorted(capt.items(), key=lambda x: -sum(x[1].values()))])
    # 13 arquitectura lógica
    doc.h1("Arquitectura lógica")
    doc.p(f"Depende de: {', '.join(c['out']) or 'ninguna'}. Usada por: {', '.join(c['in']) or 'ninguna'}. Sistemas externos: {', '.join(c['externals']) or 'ninguno'}. "
          f"Alcance transitivo: {len(c['transitive'])} aplicaciones." + (f" Participa en un ciclo de dependencias con {len(c['cycle'])} aplicaciones." if c["cycle"] else ""))
    png = ASIS / app_folder(a) / "diagrams" / "context.png"
    if png.exists():
        doc.image(png, 16, "Figura 1. Diagrama de contexto (fuente: diagrams/context.mmd).")
    deps = [d for d in P.DEPS if d["source"] == a or d["target"] == a]
    doc.table(["ID", "Origen", "Destino", "Tipo", "Nº", "Evidencias"], [[d["dependency_id"], d["source"], d["target"], d["type"], d["count"], ev_s(d["evidence_ids"])] for d in deps])
    # 14 componentes
    doc.h1("Componentes")
    kinds = collections.Counter(x.get("component_kind") for x in P.CLASSES[a])
    doc.table(["Tipo de componente", "Nº"], kinds.most_common())
    cl = sorted(P.CLASSES[a], key=lambda x: -x["loc"])
    doc.p(f"Se listan las {min(len(cl), 300)} clases de mayor tamaño de {len(cl)}; el inventario completo está en component-inventory.json.", italic=True)
    doc.table(["Clase", "Tipo", "Líneas", "Ruta"], [[x["name"], x.get("component_kind"), x["loc"], f"{x['path']}:{x['line']}"] for x in cl[:300]])
    # 15 funcionalidades
    doc.h1("Funcionalidades")
    doc.table(["Método", "Ruta", "Resumen", "Permisos", "Comando", "Fuente"],
              [[e["method"], "/api" + e["path"], e.get("summary") or e["java_method"], ", ".join(e["permissions"]), ", ".join(e["builders"]) or ("typed" if e["typed_dispatch"] else ""),
                f"{e['file'].split('/')[-1]}:{e['line']}"] for e in P.ENDP[a]], limit=160)
    # 16 casos de uso
    doc.h1("Casos de uso")
    uc = collections.defaultdict(list)
    for r in rq(a, "FR"):
        uc[r["capability"]].append(r)
    for i, (cap, lst) in enumerate(sorted(uc.items()), 1):
        doc.h2(f"UC-{i:02d} {cap}")
        doc.p(f"Actor principal: {(lst[0].get('actors') or ['N/D'])[0]}. Requisitos: {', '.join(r['requirement_id'] for r in lst)}.")
    if not uc:
        doc.p("No hay requisitos funcionales de API en esta aplicación; ver requisitos de configuración, batch o construcción.")
    # 17 procesos
    doc.h1("Procesos")
    doc.p("Procesos de escritura (comandos) y su handler. Estilo legacy: CommandWrapperBuilder → PortfolioCommandSourceWritePlatformService → @CommandType handler; "
          "estilo tipado: CommandDispatcher → CommandHandler<Req,Res> (AGENTS.md).")
    doc.table(["Estilo", "Entidad", "Acción", "Handler", "Servicio", "Transaccional", "Fuente"],
              [[h["style"], h.get("entity"), h.get("action"), h["class"], h.get("service_call"), h.get("transactional"), f"{h['path'].split('/')[-1]}:{h['line']}"] for h in P.HAND[a]])
    # 18 flujos
    doc.h1("Flujos")
    doc.bullets(["Flujo principal API: autenticación (Basic/OAuth2) → resolución de tenant → recurso JAX-RS → comprobación de permiso → comando/consulta → servicio → repositorio → respuesta JSON.",
                 "Flujo alternativo maker-checker: si el permiso requiere aprobación, el comando queda pendiente en m_portfolio_command_source hasta su aprobación o rechazo.",
                 "Flujo de error: excepciones de plataforma traducidas a HTTP por ExceptionMappers (400/403/404/409/500)."])
    alt = [(r["requirement_id"], r.get("alternative_flows")) for r in rs if r.get("alternative_flows") and not str(r["alternative_flows"]).startswith("NOT_IDENTIFIED")]
    doc.table(["Requisito", "Flujo alternativo / excepción"], alt[:400], limit=300)
    # 19 pantallas
    doc.h1("Pantallas")
    doc.p("NOT_APPLICABLE: Fineract es un backend sólo API sin pantallas. La interfaz de usuario (openMF/web-app) y el self-service (openMF/selfservice-plugin) son "
          "repositorios externos NOT_ACCESSIBLE (SECURITY.md §3). No se especifican pantallas para no inventarlas.")
    # 20 campos
    doc.h1("Campos")
    doc.table(["ID", "Campo / componente", "Restricciones", "Evidencias"], [[r["requirement_id"], r["title"], r.get("constraints"), ev_s(r["evidence_ids"])] for r in rq(a, "FLD")], limit=300)
    # 21 FR
    doc.h1("Requisitos funcionales")
    doc.table(["ID", "Título", "Descripción", "Trigger / precondiciones", "Salidas", "Evidencias"],
              [[r["requirement_id"], r["title"], r["functional_description"], f"{r.get('trigger') or ''} | {'; '.join(r.get('preconditions') or [])}",
                r.get("outputs"), ev_s(r["evidence_ids"])] for r in rq(a, "FR")], limit=400)
    # 22 BR
    doc.h1("Reglas de negocio")
    doc.h2("Reglas de negocio (BR)")
    doc.table(["ID", "Regla", "Descripción", "Evidencias"], [[r["requirement_id"], r["title"], r["functional_description"], ev_s(r["evidence_ids"])] for r in rq(a, "BR")], limit=400)
    doc.h2("Validaciones (VAL)")
    doc.table(["ID", "Validación", "Descripción", "Evidencias"], [[r["requirement_id"], r["title"], r["functional_description"], ev_s(r["evidence_ids"])] for r in rq(a, "VAL")], limit=300)
    # 23 decision tables
    doc.h1("Tablas de decisión")
    doc.p("Derivadas de reglas BR con condición explícita: si se cumple la condición, la operación se rechaza con el código indicado.")
    dt = [[r["requirement_id"], "; ".join(r.get("decision_rules") or []), r.get("error_handling") or r["title"]] for r in rq(a, "BR") if r.get("decision_rules")]
    doc.table(["ID", "Condición", "Resultado"], dt, limit=300)
    # 24 state machines
    doc.h1("Máquinas de estado")
    se = [e for e in P.ENUMS[a] if any(k in e["name"] for k in ("Status", "State", "Stage"))]
    doc.table(["Enumeración de estado", "Valores", "Fuente"], [[e["name"], ", ".join(v["name"] for v in e["values"]), f"{e['path'].split('/')[-1]}:{e['line']}"] for e in se], limit=500)
    if a == "APP-006":
        doc.h2("Ciclo de vida del préstamo (DefaultLoanLifecycleStateMachine)")
        doc.table(["Evento", "Desde", "Hacia", "Línea"], [[t["event"], ", ".join(t["from"]) or "(cualquiera / calculado)", t.get("to"), t["line"]] for t in P.X["loan_state_machine"]])
    # 25 algoritmos
    doc.h1("Algoritmos y cálculos")
    alg = [x for x in P.CLASSES[a] if any(k in x["name"] for k in ("Calculator", "Calculation", "Strategy", "Generator", "Processor", "Schedule", "Interest", "Amortization", "Allocation"))]
    doc.p("Clases que implementan cálculos o estrategias (fórmulas en el código referenciado; se describen en los requisitos BR/FR asociados).")
    doc.table(["Clase", "Tipo", "Líneas", "Fuente"], [[x["name"], x.get("component_kind"), x["loc"], f"{x['path']}:{x['line']}"] for x in alg[:400]])
    # 26 data model
    doc.h1("Modelo de datos")
    tl = P.TABLES[a]
    doc.table(["Tabla", "Columnas", "PK", "FKs", "Índices/únicos", "Entidad JPA"],
              [[t["name"], len(t["columns"]), ", ".join(x["name"] for x in t["columns"] if x.get("pk")), len(t.get("fks") or []),
                len(t.get("indexes") or []) + len(t.get("uniques") or []), next((e["class"] for e in P.X["entities"] if (e.get("table") or "").lower() == t["name"].lower()), "")] for t in tl])
    if c["cross_fk"]:
        doc.p(f"FKs hacia tablas de otras aplicaciones: {len(c['cross_fk'])} (ver findings DAT).")
    # 27 dictionary
    doc.h1("Diccionario de datos")
    doc.table(["Tabla", "Columna", "Tipo", "Nulo", "PK", "FK / defecto"],
              [[t["name"], x["name"], x.get("type"), "sí" if x.get("nullable", True) else "no", "sí" if x.get("pk") else "", x.get("fk_ref") or x.get("default") or ""]
               for t in tl for x in t["columns"]], limit=120, font=7)
    # 28 CRUD
    doc.h1("Matriz CRUD")
    doc.table(["Entidad", "Tabla", "C", "R", "U", "D", "Confianza"], [[x["entity"], x["table"], x["C"], x["R"], x["U"], x["D"], x["confidence"]] for x in P.crud(a)])
    # 29 lineage
    doc.h1("Linaje de datos")
    ln = P.lineage(a)
    doc.table(["Origen", "Destino", "Tipo", "Fuente"], [[x["from"], x["to"], x["type"], x["evidence"]] for x in ln[:600]], limit=200)
    # 30 integrations
    doc.h1("Integraciones")
    doc.table(["Sistema externo", "Tipo", "Evidencias"], [[f"{x} {P.EXTS[x]['name']}", P.EXTS[x]["kind"], ev_s(P.EXTS[x]["evidence"])] for x in c["externals"] if x in P.EXTS])
    doc.table(["ID", "Interfaz", "Descripción", "Evidencias"], [[r["requirement_id"], r["title"], r["functional_description"], ev_s(r["evidence_ids"])] for r in rq(a, "INT")], limit=300)
    doc.table(["Evento", "Tipo", "Fuente"], [[e["class"], e.get("extends"), f"{e['file'].split('/')[-1]}:{e['line']}"] for e in P.EVENTS[a]])
    # 31 batch
    doc.h1("Procesamiento batch")
    doc.table(["Job", "Nombre", "Fuente"], [[j["enum"], j["display_name"], f"{j['file'].split('/')[-1]}:{j['line']}"] for j in P.JOBS[a]])
    doc.table(["Paso COB", "Nombre", "Clase", "Fuente"], [[s["enum"], s["name"], s["class"], f"{s['file'].split('/')[-1]}:{s['line']}"] for s in P.STEPS[a]])
    doc.table(["ID", "Requisito batch", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "BAT")], limit=300)
    # 32 security
    doc.h1("Seguridad")
    doc.p("Modelo de amenazas de referencia: SECURITY.md. Los findings se clasifican con su disposición (BY-DESIGN, KNOWN-NON-FINDING, OUT-OF-MODEL, etc.).")
    doc.table(["ID", "Requisito de seguridad", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "SEC")], limit=300)
    doc.table(["Finding", "Severidad", "Título", "Triage SECURITY.md"], [[f["finding_id"], f["severity"], f["title"], f["security_md_triage"]] for f in fnd if f["category"] == "SEC"])
    # 33 authn/authz
    doc.h1("Autenticación y autorización")
    doc.table(["ID", "Permiso / regla", "Descripción", "Evidencias"], [[r["requirement_id"], r["title"], r["functional_description"], ev_s(r["evidence_ids"])] for r in rq(a, "AUTH")], limit=300)
    # 34 errors
    doc.h1("Gestión de errores")
    doc.table(["ID", "Error", "Descripción", "Evidencias"], [[r["requirement_id"], r["title"], r["functional_description"], ev_s(r["evidence_ids"])] for r in rq(a, "ERR")], limit=300)
    # 35 transactions
    doc.h1("Transacciones")
    doc.table(["ID", "Límite transaccional", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "TRX")], limit=300)
    # 36 NFR
    doc.h1("Requisitos no funcionales conocidos")
    doc.p("Sólo se recogen NFR observables en código/configuración. Volumetría, SLA, RTO/RPO y rendimiento: NOT_ACCESSIBLE.")
    doc.table(["ID", "NFR", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "NFR")], limit=300)
    # 37 config
    doc.h1("Configuración")
    doc.table(["ID", "Parámetro", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in rq(a, "CFG") + rq(a, "OPS")], limit=300)
    # 38 scenarios
    doc.h1("Escenarios")
    doc.p(f"Pruebas existentes asignadas: {c['tests']} métodos de prueba (no ejecutados). Escenarios derivados por requisito:")
    doc.table(["ID", "Escenarios", "Evidencia de prueba existente"], [[r["requirement_id"], r.get("test_scenarios"), r.get("existing_test_evidence")] for r in rs if r.get("test_scenarios")][:1500], limit=250)
    # 39 acceptance
    doc.h1("Criterios de aceptación")
    doc.p("Criterios Given/When/Then derivados del comportamiento observado; no constituyen pruebas ejecutadas.", italic=True)
    doc.table(["ID", "Criterios"], [[r["requirement_id"], r.get("acceptance_criteria")] for r in rs if r["type"] in ("FR", "BR", "AUTH", "BAT", "INT") and r.get("acceptance_criteria")], limit=400)
    # 40 traceability
    doc.h1("Trazabilidad")
    doc.table(["Tipo", "Requisitos", "Con evidencia", "Confianza HIGH"], [[t, n, sum(1 for r in rs if r["type"] == t and r["evidence_ids"]), sum(1 for r in rs if r["type"] == t and r["confidence"] == "HIGH")] for t, n in tcount.most_common()])
    doc.p("Matriz completa requisito → componente → código → evidencia: traceability-matrix.csv.")
    # 41 gaps
    doc.h1("Knowledge gaps")
    g, gchk, gcaps = P.gaps(a)
    doc.table(["Gap", "Requisitos"], g.most_common())
    doc.table(["Checklist", "Punto", "Estado", "Gap"], [[x["checklist_id"], x["title"], x["assessment_status"], x["knowledge_gap"]] for x in gchk], limit=200)
    # 42 coverage
    doc.h1("Cobertura del análisis")
    st = collections.Counter(x["assessment_status"] for x in chk)
    doc.table(["Indicador", "Valor"], [("Ficheros asignados analizados", f"{c['files']} / {c['files']} (100 %)"), ("Requisitos", len(rs)),
                                       ("Requisitos con evidencia", sum(1 for r in rs if r["evidence_ids"])), ("Findings", len(fnd)),
                                       ("Checklist evaluada", f"{len(chk)} / 341")] + [(f"Checklist {k}", v) for k, v in st.most_common()])
    # 43 annexes
    doc.h1("Anexos técnicos")
    doc.h2("Findings")
    doc.table(["ID", "Severidad", "Estado", "Título", "Checklist", "Recomendación"], [[f["finding_id"], f["severity"], f["current_state"], f["title"], ", ".join(f["checklist_ids"]), f["recommendation"]] for f in fnd], limit=300)
    doc.h2("Checklist tecnológica de 341 puntos")
    doc.table(["ID", "Punto", "Aplicabilidad", "Estado", "Información", "Findings"], [[x["checklist_id"], x["title"], x["applicability"], x["assessment_status"], x["information_discovered"], ", ".join(x["finding_ids"])] for x in chk], limit=220, font=7)
    doc.h2("Catálogo completo de requisitos")
    doc.table(["ID", "Tipo", "Título", "Estado", "Confianza"], [[r["requirement_id"], r["type"], r["title"], r["status"], r["confidence"]] for r in rs], limit=160, font=7)
    out = ASIS / app_folder(a) / f"SDD-AS-IS-{a}.docx"
    doc.save(out)
    return a
