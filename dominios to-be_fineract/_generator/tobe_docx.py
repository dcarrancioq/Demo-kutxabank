"""TO-BE DOCX per domain: SDD funcional, SDD técnico y especificación de integración (python-docx)."""
import collections
import multiprocessing

import tobe_publish as TP
from tobe_model import DOM, DOMAINS, P, BIAN, BIAN_VERSION, BIAN_URL, domain_folder
from common import APP_BY_ID, COMMIT, TOBE, TODAY
from docx_builder import Doc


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


def functional(d):
    rs, fr = owned(d), TP.fr_rows(d)
    tc = collections.Counter(m["requirement_type"] for m in rs)
    mt = collections.Counter(m["mapping_type"] for m in rs)
    doc = Doc(f"SDD Funcional TO-BE — {d}", DOM[d][2], meta(d, "SDD funcional"))
    control(doc, d)
    doc.h1("Resumen ejecutivo")
    doc.p(f"{DOM[d][2]}: {DOM[d][4]} El dominio hereda {len(rs)} requisitos AS-IS como propietario y {len(TP.DOM_REQS[d]) - len(rs)} como soporte "
          f"(consumidor, participante u orquestador). Se consolidan en {len(fr)} requisitos funcionales por capacidad.")
    doc.h1("Alcance y fuera de alcance")
    doc.bullets([f"Incluye: {', '.join(sorted({m['capability'] for m in rs}))}.", "Fuera de alcance: UI y self-service (NOT_ACCESSIBLE, ADR-008).",
                 "Fuera de alcance: capacidades BIAN sin evidencia AS-IS (ADR-010)."])
    doc.h1("Alineamiento BIAN")
    doc.p(f"Fuente: {BIAN_URL} ({BIAN_VERSION}), consultada el {TODAY}. Los nombres de Service Domain son oficiales; el nombre del dominio TO-BE es propio.")
    doc.table(["Service Domain", "Business Domain", "Business Area", "Alineamiento", "Justificación"],
              [[s, BIAN[s]["parents"][0], BIAN[s]["parents"][-1], al, n] for s, al, n in DOM[d][6]])
    doc.h1("Aplicaciones AS-IS de origen")
    apps = collections.Counter(m["as_is_application"] for m in rs)
    doc.table(["Aplicación", "Nombre", "Requisitos heredados"], [[a, APP_BY_ID[a][2], n] for a, n in apps.most_common()])
    doc.h1("Actores y roles")
    act = collections.Counter(a for m in rs for a in (TP.REQ_BY_ID[m["requirement_id"]].get("actors") or []))
    doc.table(["Actor", "Requisitos"], [[a, n] for a, n in act.most_common(30)])
    doc.h1("Capacidades y requisitos funcionales")
    doc.table(["ID", "Capacidad", "Heredados", "Tipos de mapping", "Aplicaciones"],
              [[f["requirement_id"], f["title"], len(f["source_requirements"]), ", ".join(f"{k} {v}" for k, v in f["mapping_types"].items()), ", ".join(f["source_applications"])] for f in fr])
    doc.h1("Casos de uso y funcionalidades heredadas")
    req_table(doc, rs, ("FR",))
    doc.h1("Reglas de negocio")
    req_table(doc, rs, ("BR",))
    doc.h1("Validaciones y campos")
    req_table(doc, rs, ("VAL", "FLD"), limit=1500)
    doc.h1("Máquinas de estado")
    if d == "DOM-F03":
        doc.table(["Desde", "Evento", "Hacia"], [[", ".join(t.get("from") or []) if isinstance(t.get("from"), list) else t.get("from"), t.get("event"), t.get("to")] for t in P.X["loan_state_machine"]])
    else:
        st = [m for m in rs if TP.REQ_BY_ID[m["requirement_id"]].get("state_transitions")]
        doc.table(["Requisito", "Transiciones"], [[m["requirement_id"], TP.REQ_BY_ID[m["requirement_id"]]["state_transitions"]] for m in st[:300]], limit=300)
    doc.h1("Errores funcionales")
    req_table(doc, rs, ("ERR",), limit=1500)
    doc.h1("Seguridad funcional (permisos)")
    req_table(doc, rs, ("AUTH", "SEC"), limit=1000)
    doc.h1("Datos funcionales")
    tabs = sorted(t for t, o in TP.TAB_OWNER.items() if o == d)
    doc.table(["Tabla", "Columnas", "Consumidores"], [[t, len(TP.TABLES[t]["columns"]) if t in TP.TABLES else "", ", ".join(sorted(TP.TAB_CONS.get(t, ())))] for t in tabs])
    doc.h1("Criterios de aceptación")
    doc.p("Criterio general de preservación: cada requisito heredado debe superar el escenario derivado del AS-IS (no son pruebas ejecutadas).")
    ac = [[m["requirement_id"], "; ".join(TP.REQ_BY_ID[m["requirement_id"]].get("acceptance_criteria") or [])] for m in rs if m["requirement_type"] in ("FR", "BR")]
    doc.table(["Requisito", "Criterio"], ac[:600], limit=300)
    doc.h1("Preservación funcional")
    doc.table(["Tipo de mapping", "Requisitos"], [[k, v] for k, v in mt.most_common()])
    doc.table(["Tipo de requisito", "Requisitos"], [[k, v] for k, v in tc.most_common()])
    doc.p("Ningún requisito se retira sin aprobación; los RETIREMENT_CANDIDATE permanecen trazados con approval_status PENDING_APPROVAL.")
    doc.h1("Requisitos de soporte (otros propietarios)")
    req_table(doc, [m for m in TP.DOM_REQS[d] if m["role"] != "OWNER"], limit=800)
    doc.h1("Open questions")
    doc.bullets(TP.open_questions(d))
    doc.h1("Trazabilidad")
    doc.p("Trazabilidad completa en inherited-requirements.csv, traceability.csv y ../as-is-to-to-be-traceability.csv.")
    doc.landscape()
    doc.h1("Anexo — Requisitos heredados como propietario")
    req_table(doc, rs)
    doc.save(TOBE / domain_folder(d) / f"SDD-FUNCIONAL-{d}.docx")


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
