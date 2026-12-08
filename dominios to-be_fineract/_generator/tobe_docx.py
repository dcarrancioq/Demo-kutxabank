"""TO-BE DOCX per domain: SDD funcional, SDD técnico y especificación de integración (python-docx)."""
import collections
import multiprocessing

import tobe_publish as TP
from tobe_model import DOM, DOMAINS, P, BIAN, BIAN_VERSION, BIAN_URL, domain_folder
from common import APP_BY_ID, COMMIT, TOBE, TODAY
from docx_builder import Doc
import functional_doc as FD
import functional_model as FM
from functional_catalog import NARRATIVE


class F:
    G = FM.G
    ucfirst = staticmethod(FM.ucfirst)


def meta(d, kind):
    return [("Documento", f"{kind} — {d}"), ("Dominio", DOM[d][2]), ("Tipo de dominio", DOM[d][3]), ("Estado", "PROPOSED (no implementado)"),
            ("Versión", "0.1"), ("Fecha", TODAY), ("Referencia BIAN", BIAN_VERSION), ("Origen AS-IS", f"apache/fineract@{COMMIT}"),
            ("Aplicaciones AS-IS principales", ", ".join(DOM[d][5])), ("Autor", "Devin (generación automatizada a partir de evidencias)")]


def control(doc, d):
    doc.h1("Control documental")
    doc.table(["Versión", "Fecha", "Cambio", "Estado"], [["0.1", TODAY, "Versión inicial generada desde el corpus AS-IS y el mapping atómico", "PROPOSED"]])
    doc.p("Todas las propuestas de este documento están en estado PROPOSED. Las retiradas, divisiones y sustituciones técnicas requieren aprobación (PENDING_APPROVAL).")


def owned(d):
    return [m for m in TP.DOM_REQS[d] if m["role"] == "OWNER"]


def req_table(doc, ms, types=None, limit=None):
    rows = [[m["requirement_id"], m["requirement_type"], m["capability"], m["title"], m["mapping_type"], m["role"]] for m in ms if not types or m["requirement_type"] in types]
    doc.table(["Requisito AS-IS", "Tipo", "Capacidad", "Título", "Mapping", "Rol"], rows[:limit] if limit else rows, widths=[3.2, 1.2, 3, 6.5, 2.4, 1.6], limit=160, font=7)
    if limit and len(rows) > limit:
        doc.p(f"Se muestran {limit} de {len(rows)}; el listado completo está en inherited-requirements.csv.", italic=True)


_FR_CACHE = {}


def app_frs(a):
    if a not in _FR_CACHE:
        _FR_CACHE[a] = FM.build_app(a)[0]
    return _FR_CACHE[a]


ROLES = collections.defaultdict(list)
for _m in TP.MAP:
    if _m["role"] != "OWNER":
        ROLES[_m["requirement_id"]].append(f"{_m['target_domain']} ({_m['role']})")
ADAPT = {"PRESERVED": "Se conserva sin cambios de comportamiento en el dominio.",
         "RELOCATED": "Se reubica en el dominio conservando el comportamiento; cambia sólo el propietario.",
         "CONSOLIDATED": "Se consolida con requisitos equivalentes de otras aplicaciones bajo la misma capacidad del dominio, sin perder variantes.",
         "SPLIT": "Se divide: este dominio es propietario y otros dominios participan o consumen (ver «Otros dominios»). Requiere aprobación.",
         "CROSS_CUTTING": "Comportamiento transversal: este dominio lo provee y otros lo consumen.",
         "TECHNICAL_REPLACEMENT_PROPOSED": "Se propone sustituir la implementación técnica manteniendo el comportamiento observable. Requiere aprobación.",
         "RETIREMENT_CANDIDATE": "Candidato a retirada; se mantiene trazado y NO se retira sin aprobación."}


def tobe_rows(m):
    rows = [("Adaptación TO-BE", f"{m['mapping_type']}: {ADAPT.get(m['mapping_type'], '')}"),
            ("Service Domain BIAN", f"{m['bian_service_domains']} (alineamiento {m['bian_alignment']})"),
            ("Justificación", m["justification"]), ("Aprobación", f"{m['approval_status']} · estado {m['status']}")]
    if ROLES.get(m["requirement_id"]):
        rows.append(("Otros dominios", ", ".join(ROLES[m["requirement_id"]])))
    return rows


def functional(d, factory=None, hooks=None, out_path=None):
    rs = owned(d)
    own_ids = {m["requirement_id"] for m in rs}
    mrow = {m["requirement_id"]: m for m in rs}
    tc = collections.Counter(m["requirement_type"] for m in rs)
    mt = collections.Counter(m["mapping_type"] for m in rs)
    apps = collections.Counter(m["as_is_application"] for m in rs)
    reqs = [TP.REQ_BY_ID[i] for i in sorted(own_ids)]
    frs = []
    for a in apps:
        for f in app_frs(a):
            if f["requirement_id"] in own_ids:
                f = dict(f)
                f["group"] = f"{f['capability']} — {a}"
                frs.append(f)
    idx = FD.rule_index(frs)
    covered = set(idx) | {f["requirement_id"] for f in frs}
    dn = DOM[d][2]
    doc = (factory or Doc)(f"SDD Funcional TO-BE — {d}", f"{dn} — Especificación funcional", meta(d, "SDD funcional"))
    ctx = dict(d=d, rs=rs, frs=frs, reqs=reqs, tc=tc, mt=mt, apps=apps, mrow=mrow, covered=covered, own_ids=own_ids)

    def hk(k):
        if hooks and k in hooks:
            hooks[k](doc, ctx)
    hk("front")
    doc.h1("Control documental y versiones")
    doc.table(["Versión", "Fecha", "Cambio", "Estado"], [["0.1", TODAY, "Versión inicial generada desde el corpus AS-IS y el mapping atómico", "PROPOSED"],
                                                         ["0.2", TODAY, "Reestructuración funcional (patrón SPEC-001): requisitos heredados detallados con datos, reglas, resultado y criterios Given/When/Then; IDs AS-IS conservados", "PROPOSED"]])
    doc.p("Todas las propuestas están en estado PROPOSED. Divisiones, sustituciones técnicas y retiradas requieren aprobación (PENDING_APPROVAL).")
    doc.h1("Identificación del dominio")
    doc.kv([("ID", d), ("Nombre", dn), ("Tipo", DOM[d][3]), ("Descripción", DOM[d][4]), ("Aplicaciones AS-IS principales", ", ".join(DOM[d][5])),
            ("Requisitos AS-IS como propietario", len(rs)), ("Requisitos de soporte (otros propietarios)", len(TP.DOM_REQS[d]) - len(rs)),
            ("Referencia BIAN", f"{BIAN_VERSION} ({BIAN_URL})")])
    hk("identity_after")
    doc.h1("Descripción funcional")
    doc.p(DOM[d][4])
    for a, n in apps.most_common():
        nar = NARRATIVE.get(a, {})
        if nar.get("narrative"):
            doc.p(f"Desde {a} ({APP_BY_ID[a][2]}, {n} requisitos): {nar['narrative']}")
    doc.h1("Propósito")
    doc.p(f"{dn} es el propietario funcional de: {'; '.join(sorted({m['capability'] for m in rs}))}. Debe preservar el comportamiento AS-IS observado de esas capacidades.")
    doc.h1("Alcance")
    caps = collections.Counter(f["capability"] for f in frs)
    doc.table(["Capacidad", "Requisitos funcionales", "Requisitos heredados"], [[k, caps.get(k, 0), v] for k, v in collections.Counter(m["capability"] for m in rs).most_common()])
    doc.h1("Responsabilidades")
    doc.bullets([f"{F.ucfirst(f['operation'])} ({f['requirement_id']})." for f in sorted(frs, key=lambda x: x["requirement_id"])][:400] or ["Sin requisitos funcionales propios: dominio de soporte."])
    doc.h1("Responsabilidades excluidas")
    ex = collections.Counter((m["capability"], m["target_domain"]) for m in TP.MAP if m["role"] == "OWNER" and m["as_is_application"] in apps and m["target_domain"] != d)
    doc.table(["Capacidad de las aplicaciones de origen", "Dominio propietario", "Requisitos"], [[c, f"{t} {DOM[t][2]}", n] for (c, t), n in ex.most_common()])
    doc.bullets(["UI y self-service: NOT_ACCESSIBLE (ADR-008).", "Capacidades BIAN sin evidencia AS-IS: no se añaden (ADR-010); cualquier ampliación sería PROPOSED."])
    doc.h1("Alineación BIAN")
    doc.p(f"Fuente: {BIAN_URL} ({BIAN_VERSION}). Los Service Domains son una referencia funcional, no microservicios ni despliegues.")
    doc.table(["Service Domain", "Business Domain", "Business Area", "Alineamiento", "Justificación"], [[s, BIAN[s]["parents"][0], BIAN[s]["parents"][-1], al, n] for s, al, n in DOM[d][6]])
    hk("bian_after")
    doc.h1("Justificación de límites")
    js = collections.Counter(m["justification"] for m in rs)
    doc.table(["Justificación", "Requisitos"], js.most_common(40))
    doc.h1("Aplicaciones AS-IS de origen")
    doc.table(["Aplicación", "Nombre", "Requisitos heredados", "Requisitos funcionales"], [[a, APP_BY_ID[a][2], n, sum(1 for f in frs if f["application_id"] == a)] for a, n in apps.most_common()])
    doc.h1("Capacidades heredadas")
    capt = collections.defaultdict(collections.Counter)
    for m in rs:
        capt[(m["capability"], m["as_is_application"])][m["requirement_type"]] += 1
    doc.table(["Capacidad", "Origen", "FR", "BR", "VAL+FLD", "AUTH", "ERR", "Otros"],
              [[c, a, v["FR"], v["BR"], v["VAL"] + v["FLD"], v["AUTH"], v["ERR"], sum(v.values()) - sum(v[t] for t in ("FR", "BR", "VAL", "FLD", "AUTH", "ERR"))]
               for (c, a), v in sorted(capt.items(), key=lambda x: -sum(x[1].values()))])
    hk("part2")
    doc.h1("Catálogo de funcionalidades")
    doc.table(["ID", "Funcionalidad", "Tipo", "Actor", "Mapping"], [[f["requirement_id"], F.ucfirst(f["operation"]), "Consulta" if f["kind"] in ("query", "report") else "Operación",
                                                                       f["actor"], mrow[f["requirement_id"]]["mapping_type"]] for f in sorted(frs, key=lambda x: x["requirement_id"])], widths=[3, 6.5, 1.8, 3, 2.7], font=7.5)
    hk("catalog_after")
    doc.h1("Actores")
    acts = collections.OrderedDict()
    for a, _ in apps.most_common():
        for name, need in NARRATIVE.get(a, {}).get("actors", []):
            acts.setdefault(name, (need, a))
    doc.table(["Actor", "Necesidad", "Origen"], [[k, v[0], v[1]] for k, v in acts.items()], widths=[4.5, 10, 2.5])
    doc.h1("Roles")
    perms = sorted({TP.REQ_BY_ID[m["requirement_id"]].get("permission") for m in rs if TP.REQ_BY_ID[m["requirement_id"]].get("permission")})
    if hasattr(doc, "perm_table"):
        doc.p(f"Los actores se materializan como roles con permisos ACCIÓN_ENTIDAD (DOM-T01). El dominio usa {len(perms)} permisos, agrupados por entidad:")
        doc.perm_table(perms)
    else:
        doc.p(f"Los actores se materializan como roles con permisos ACCIÓN_ENTIDAD (DOM-T01). Permisos del dominio ({len(perms)}): " + ", ".join(perms))
    doc.h1("Procesos")
    hk("processes")
    n = 0
    for a in apps:
        for name, steps in FM.processes(a, app_frs(a)):
            st = [(s, rid) for s, rid in steps if rid in own_ids]
            if st:
                n += 1
                doc.h2(f"{name} ({a})")
                if hooks and "process" in hooks:
                    hooks["process"](doc, ctx, name, st)
                else:
                    doc.table(["Paso", "Actividad", "Requisito"], [[i, s, rid] for i, (s, rid) in enumerate(st, 1)], widths=[1.4, 10, 5.6])
    if not n:
        doc.p("Sin procesos de varios pasos: las operaciones del dominio son de mantenimiento independiente.")
    hk("processes_after")
    doc.h1("Casos de uso")
    uc = collections.defaultdict(list)
    for f in frs:
        uc[f["group"]].append(f)
    doc.table(["ID", "Caso de uso", "Actores", "Acciones", "Requisitos"],
              [[f"UC-{d[-3:]}-{i:02d}", g, ", ".join(sorted({f["actor"] for f in lst})), "; ".join(F.ucfirst(f["operation"]) for f in lst)[:900], ", ".join(f["requirement_id"] for f in lst)]
               for i, (g, lst) in enumerate(sorted(uc.items()), 1)], widths=[1.6, 3, 3, 6.4, 3], font=7.5)
    hk("usecases_after")
    doc.h1("Requerimientos funcionales")
    FD.fr_section(doc, frs, group_key="group", extra=lambda f: tobe_rows(mrow[f["requirement_id"]]),
                  intro="Requisitos heredados del AS-IS con su ID persistente, especificados en lenguaje de negocio y con su adaptación al dominio TO-BE. "
                        "El comportamiento descrito es el observado en el AS-IS y debe preservarse.")
    doc.h1("Reglas de negocio")
    FD.rules_section(doc, [r for r in reqs if r["type"] in ("BR", "ERR") and FM.rule_text(r)], idx)
    doc.h1("Validaciones")
    FD.field_section(doc, frs, [r for r in reqs if r["type"] in ("VAL", "FLD")], idx)
    doc.h1("Cálculos")
    calc = [r for r in reqs if r["type"] in ("BR", "ERR") and any(k in (r.get("component") or "") for k in ("Calculator", "Strategy", "Processor", "Generator", "Interest", "Allocation"))]
    doc.table(["ID", "Regla de cálculo", "Componente AS-IS"], [[r["requirement_id"], FM.rule_text(r) or r["title"], r.get("component")] for r in calc], widths=[3, 9.5, 4.5], font=7.5)
    if not calc:
        doc.p("No se observan reglas de cálculo propias del dominio.")
    doc.h1("Estados y transiciones")
    st = [s for a in apps for s in FM.state_models(a) if any(k in s[0] for k in ("Loan", "Client", "Group", "Savings", "Share", "Deposit", "Transfer", "Status"))]
    doc.table(["Ciclo de vida", "Estados (código → significado)", "Fuente"], [[n_, "; ".join(f"{k} → {v}" for k, v in vals), src] for n_, vals, src in st], widths=[4, 10, 3], font=7.5)
    if d == "DOM-F03":
        doc.table(["Desde", "Evento", "Hacia", "Línea"], [[", ".join(F.G.status_es(x) for x in t["from"]) or "(calculado)", t["event"], F.G.status_es(t["to"]) if t.get("to") else "(calculado)", t["line"]]
                                                       for t in P.X["loan_state_machine"]])
    hk("states_after")
    doc.h1("Datos gestionados")
    hk("data_after")
    doc.table(["Requisito", "Información", "Descripción funcional"], [[r["requirement_id"], *FM.data_text(r)] for r in reqs if r["type"] == "DATA"], widths=[3, 4, 10], font=7.5)
    tabs = sorted(t for t, o in TP.TAB_OWNER.items() if o == d)
    doc.table(["Tabla propia", "Columnas", "Dominios consumidores"], [[t, len(TP.TABLES[t]["columns"]) if t in TP.TABLES else "", ", ".join(sorted(TP.TAB_CONS.get(t, ())))] for t in tabs])
    doc.h1("Eventos de negocio")
    doc.table(["Evento", "Significado", "Origen"], [[e["class"], F.G.event_es(e["class"]), e["file"].split("/")[-1]] for e in TP.EVT[d]], font=7.5)
    hk("events_after")
    doc.h1("Operaciones")
    doc.table(["Método", "Ruta", "Funcionalidad", "Permisos"], [[e["method"], e["path"], F.ucfirst(FM.G.method_phrase(e["java_method"], e["class"])[0]), ", ".join(e.get("permissions") or [])] for e in TP.EP[d]], font=7)
    doc.h1("Integraciones funcionales")
    out = [x for x in TP.DEPS if x["source_domain"] == d]
    doc.table(["Destino", "Motivo (base AS-IS)", "Estilo propuesto"], [[x["target"], ", ".join(f"{k} {v}" for k, v in x["as_is_basis"].items()), ", ".join(x["proposed_styles"])] for x in out])
    doc.table(["ID", "Interfaz heredada", "Descripción"], [[r["requirement_id"], r["title"], r["functional_description"]] for r in reqs if r["type"] == "INT"], font=7)
    hk("integrations_after")
    doc.h1("Excepciones")
    doc.table(["ID", "Estado", "Comportamiento", "Respuesta", "Evidencia"], FD.RESPONSE_STATES, widths=[1.3, 3, 6.2, 2.8, 3.7], font=7.5)
    tech = [r for r in reqs if r["type"] in ("BR", "ERR") and not FM.rule_text(r)]
    doc.table(["ID", "Error técnico heredado", "Contexto"], [[r["requirement_id"], r["title"], r.get("component")] for r in tech], font=7)
    hk("part3")
    doc.h1("Criterios de aceptación")
    doc.p("Criterios Given/When/Then heredados del AS-IS; el dominio TO-BE debe satisfacerlos todos (regresión funcional). No son pruebas ejecutadas.", italic=True)
    FD.ac_section(doc, frs, group_key="group")
    doc.h1("Escenarios de prueba")
    doc.table(["Requisito", "Funcionalidad", "Escenarios", "Prueba existente AS-IS"], FD.scenario_rows(frs), widths=[3, 4, 6.5, 3.5], font=7)
    doc.h1("Requerimientos no funcionales heredados")
    doc.table(["ID", "Tipo", "Requisito", "Descripción"], [[r["requirement_id"], r["type"], r["title"], r["functional_description"]] for r in reqs if r["type"] in ("NFR", "OPS", "TRX", "BAT", "CFG", "SEC")], font=7)
    doc.p("Volumetría, SLA y rendimiento objetivo: UNKNOWN/NOT_ACCESSIBLE en el AS-IS; deben acordarse antes de implementar.")
    doc.h1("Matriz de trazabilidad")
    doc.table(["Tipo", "Heredados", "Vinculados a un requisito funcional", "Con evidencia"],
              [[t, n_, sum(1 for r in reqs if r["type"] == t and r["requirement_id"] in covered), sum(1 for r in reqs if r["type"] == t and r["evidence_ids"])] for t, n_ in tc.most_common()])
    doc.table(["Tipo de mapping", "Requisitos"], mt.most_common())
    doc.p("Trazabilidad completa en inherited-requirements.csv, traceability.csv y ../as-is-to-to-be-traceability.csv.")
    hk("trace_after")
    doc.h1("Decisiones y propuestas")
    doc.table(["ADR", "Decisión", "Estado"], [[x[0], x[1], x[4]] for x in TP.ADRS if d in x[3] or "*" in x[3]])
    pend = [m for m in rs if m["approval_status"] == "PENDING_APPROVAL"]
    doc.table(["Requisito", "Mapping", "Título", "Estado"], [[m["requirement_id"], m["mapping_type"], m["title"], m["approval_status"]] for m in pend], font=7)
    doc.h1("Knowledge gaps")
    doc.bullets(TP.open_questions(d))
    kg = collections.Counter(g for r in reqs for g in (r.get("knowledge_gaps") or []))
    doc.table(["Gap heredado", "Requisitos"], kg.most_common(30))
    doc.h1("Evaluación de cobertura")
    doc.table(["Indicador", "Valor"], [("Requisitos AS-IS como propietario", len(rs)), ("Requisitos funcionales detallados", f"{len(frs)} / {tc['FR']}"),
                                       ("Requisitos vinculados a una ficha funcional", f"{len(covered & own_ids)} / {len(rs)}"),
                                       ("Requisitos sin propietario", 0), ("Pendientes de aprobación", len(pend)),
                                       ("Retirados", 0)])
    doc.h1("Requisitos de soporte (otros propietarios)")
    req_table(doc, [m for m in TP.DOM_REQS[d] if m["role"] != "OWNER"], limit=800)
    hk("annex")
    doc.landscape()
    doc.h1("Anexo — Requisitos heredados como propietario")
    req_table(doc, rs)
    hk("end")
    doc.save(out_path or TOBE / domain_folder(d) / f"SDD-FUNCIONAL-{d}.docx")
    return doc


def technical(d):
    rs, tr = owned(d), TP.tr_rows(d)
    apps = DOM[d][5]
    doc = Doc(f"SDD Técnico TO-BE — {d}", DOM[d][2], meta(d, "SDD técnico"))
    control(doc, d)
    doc.h1("Resumen técnico")
    doc.p(f"Arquitectura propuesta para {DOM[d][2]}: componente lógico dentro de un monolito modular en una primera etapa (ADR-001), con fronteras de "
          f"datos y contratos explícitos que permitan su extracción posterior si se justifica.")
    doc.h1("Arquitectura lógica propuesta")
    doc.image(TOBE / domain_folder(d) / "diagrams" / "context.png", 16, "Contexto del dominio (PROPOSED)")
    doc.bullets(["Capa API: recursos REST heredados (contracts/openapi.json).", "Capa de aplicación: handlers tipados CommandDispatcher (FSIP-5) para escrituras; servicios de lectura.",
                 "Capa de dominio: entidades y reglas heredadas.", "Persistencia: tablas propias en el esquema del tenant (Liquibase).",
                 "Eventos: outbox + Avro hacia Kafka/JMS (contracts/asyncapi.json)."])
    doc.h1("Componentes AS-IS de origen")
    doc.table(["Aplicación", "Módulos", "Clases prod.", "LOC", "Handlers legacy", "Handlers tipados"],
              [[a, ", ".join(list(P.CTX[a]["modules"])[:6]), P.CTX[a]["classes"], P.CTX[a]["loc_prod"], P.CTX[a]["handlers_legacy"], P.CTX[a]["handlers_typed"]] for a in apps])
    doc.h1("Tecnología")
    doc.p("Se conserva el stack observado (Java/Spring Boot, JAX-RS, JPA/EclipseLink, Liquibase, Spring Batch, Avro). No se proponen cambios de stack sin ADR.")
    doc.h1("Modelo de datos y propiedad")
    tabs = sorted(t for t, o in TP.TAB_OWNER.items() if o == d)
    doc.table(["Tabla", "Columnas", "FKs", "Consumidores", "Requisito AS-IS"],
              [[t, len(TP.TABLES[t]["columns"]) if t in TP.TABLES else "", len(TP.TABLES.get(t, {}).get("fks") or []), ", ".join(sorted(TP.TAB_CONS.get(t, ()))), TP.TAB_REQ[t]] for t in tabs])
    doc.h1("Transacciones")
    req_table(doc, rs, ("TRX",), limit=600)
    doc.h1("Seguridad técnica")
    doc.bullets(["Autenticación y autorización delegadas en DOM-T01 con los mismos códigos de permiso.", "Cabecera Fineract-Platform-TenantId obligatoria (ADR-006).",
                 "TLS, WAF, rate limiting y cifrado en reposo: responsabilidad del operador (ADR-007, SECURITY.md)."])
    doc.h1("Batch y COB")
    req_table(doc, rs, ("BAT",))
    doc.h1("Configuración")
    req_table(doc, rs, ("CFG",), limit=600)
    doc.h1("Requisitos no funcionales")
    req_table(doc, rs, ("NFR", "OPS"))
    doc.p("Volumetría, SLA y objetivos de rendimiento: UNKNOWN/NOT_ACCESSIBLE en el AS-IS; deben acordarse antes de implementar.")
    doc.h1("Requisitos técnicos")
    doc.table(["ID", "Título", "Descripción", "Requisitos/Findings origen"], [[t["requirement_id"], t["title"], t["description"], len(t["source_requirements"])] for t in tr])
    doc.h1("Findings AS-IS a remediar")
    fnd = [f for a in apps for f in P.FND[a]]
    doc.table(["Finding", "Severidad", "Título", "Recomendación"], [[f["finding_id"], f["severity"], f["title"], f["recommendation"]] for f in fnd], limit=220)
    doc.h1("Decisiones de arquitectura")
    doc.table(["ADR", "Decisión", "Estado"], [[a[0], a[1], a[4]] for a in TP.ADRS if d in a[3] or "*" in a[3]])
    doc.h1("Estrategia de migración")
    doc.bullets(["Etapa 1: fronteras de paquete/módulo verificadas por pruebas de arquitectura; sin cambios funcionales.",
                 "Etapa 2: escrituras por pipeline tipado; publicación de eventos para cada cambio de estado.",
                 "Etapa 3: sustituir FKs cruzadas por referencias por ID y APIs de consulta (ADR-004).",
                 "Cada etapa se valida con los escenarios derivados de los requisitos heredados (regresión funcional)."])
    doc.h1("Riesgos")
    doc.bullets(["Ciclos de dependencia AS-IS entre aplicaciones (finding ARQ).", "Consistencia transaccional al separar datos.", "Comportamiento no observable estáticamente (UNKNOWN)."])
    doc.h1("Open questions")
    doc.bullets(TP.open_questions(d))
    doc.save(TOBE / domain_folder(d) / f"SDD-TECNICO-{d}.docx")


def integration(d):
    doc = Doc(f"Especificación de integración TO-BE — {d}", DOM[d][2], meta(d, "Especificación de integración"))
    control(doc, d)
    doc.h1("Resumen")
    out = [x for x in TP.DEPS if x["source_domain"] == d]
    inn = [x for x in TP.DEPS if x["target"] == d]
    doc.p(f"{len(TP.EP[d])} APIs heredadas, {len(TP.EVT[d])} eventos, {len(out)} dependencias salientes y {len(inn)} entrantes. Todo en estado PROPOSED.")
    doc.h1("Dependencias salientes")
    doc.table(["ID", "Destino", "Peso", "Base AS-IS", "Estilo propuesto"], [[x["dependency_id"], x["target"], x["weight"], ", ".join(f"{k} {v}" for k, v in x["as_is_basis"].items()), ", ".join(x["proposed_styles"])] for x in out])
    doc.h1("Dependencias entrantes (consumidores)")
    doc.table(["ID", "Origen", "Peso", "Base AS-IS", "Estilo propuesto"], [[x["dependency_id"], x["source_domain"], x["weight"], ", ".join(f"{k} {v}" for k, v in x["as_is_basis"].items()), ", ".join(x["proposed_styles"])] for x in inn])
    doc.h1("APIs síncronas (contrato OpenAPI)")
    doc.p("Contrato: contracts/openapi.json (OpenAPI 3.0.3). Rutas preservadas del AS-IS bajo /fineract-provider/api; cabecera Fineract-Platform-TenantId obligatoria.")
    doc.landscape()
    doc.table(["Método", "Ruta", "Operación", "Permisos", "Tipado", "Origen"],
              [[e["method"], e["path"], e.get("operation_id") or e["java_method"], ", ".join(e.get("permissions") or []), "sí" if e.get("typed_dispatch") else "no", f"{e['app_id']} {e['class']}"] for e in TP.EP[d]], font=7)
    doc.h1("Eventos asíncronos (contrato AsyncAPI)")
    doc.table(["Evento", "Clase", "Extiende", "Origen"], [[e["type"], e["class"], e.get("extends"), e["file"]] for e in TP.EVT[d]], font=7)
    doc.h1("Integraciones externas")
    ext = [x for x in out if x["target_kind"] == "EXTERNAL_SYSTEM"]
    doc.table(["Sistema", "Nombre", "Estilo"], [[x["target"], P.EXTS[x["target"]]["name"], "ADAPTER"] for x in ext if x["target"] in P.EXTS])
    doc.h1("Datos compartidos")
    tabs = [(t, c) for t, c in TP.TAB_CONS.items() if TP.TAB_OWNER.get(t) == d]
    doc.table(["Tabla propia", "Dominios que la referencian"], [[t, ", ".join(sorted(c))] for t, c in sorted(tabs)])
    doc.h1("Modelo de errores")
    doc.bullets(["400: PlatformApiDataValidationException (errores de validación por campo).", "403: falta de permiso.", "404: recurso inexistente.",
                 "403/409 de dominio: PlatformDomainRuleException con código de regla heredado (requisitos ERR)."])
    doc.h1("Seguridad de integraciones")
    doc.bullets(["Autenticación básica u OAuth2 (IdP externo).", "Webhooks: destinos configurados por el operador.", "Transporte TLS gestionado por el operador."])
    doc.h1("Secuencias de integración")
    doc.p("Las secuencias heredadas se describen en los requisitos INT del dominio; el diagrama de contexto está en diagrams/context.mmd.")
    doc.h1("Pendientes")
    doc.bullets(TP.open_questions(d))
    doc.save(TOBE / domain_folder(d) / f"ESPEC-INTEGRACION-{d}.docx")


def build(d):
    functional(d)
    technical(d)
    integration(d)
    return d


if __name__ == "__main__":
    with multiprocessing.Pool(4) as pool:
        for r in pool.imap_unordered(build, [d[0] for d in DOMAINS]):
            print("docx", r, flush=True)
    print("DONE")
