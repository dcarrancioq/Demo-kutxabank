"""Genera el DOCX del plan de transición por oleadas a partir de plan_model."""
import collections as C
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "findings as-is_fineract" / "_generator"))

import plan_diagrams  # noqa: E402
import plan_model as M  # noqa: E402
from docx_builder import Doc  # noqa: E402

FILE = "PLAN-TRANSICION-FINERACT.docx"


def wave_slice(w, reqs, tables, routes, ints, jobs, apps):
    rq = [r for r in reqs if r["wave"] == w]
    return dict(reqs=rq, tables=[t for t in tables if t["migration_wave"] == w], routes=[r for r in routes if r["cutover_wave"] == w],
                ints=[i for i in ints if i["native_to_be_from"] == w and i["cross_system_window"]],
                bridges=[i for i in ints if i["cross_system_window"] and M.WI[i["cross_system_window"].split("–")[0]] <= M.WI[w] <= M.WI[i["cross_system_window"].split("–")[-1]]],
                jobs=[j for j in jobs if j["transfer_wave"] == w], apps_func=[a for a in apps if a["functional_decommission_wave"] == w],
                apps_touch=sorted({r["as_is_application"] for r in rq}))


def prefixes(routes):
    c = C.Counter("/".join(r["path"].split("/")[:3]) for r in routes)
    return [f"{k} ({v})" for k, v in sorted(c.items(), key=lambda x: -x[1])]


def main():
    model, reqs, tables, routes, ints, jobs = M.publish()
    out = M.OUT
    (out / "diagrams").mkdir(exist_ok=True)
    plan_diagrams.roadmap(out / "diagrams" / "roadmap.png", M.WAVES, M.DOMAIN_WAVE, {}, model["apps"])
    plan_diagrams.coexistence(out / "diagrams" / "coexistence.png")
    cnt = model["counts"]
    d = Doc("Plan de transición por oleadas AS-IS → TO-BE", "Apache Fineract — modernización inspirada en BIAN 12.0.0 con convivencia controlada",
            [("Documento", "PLAN-TRANSICION-FINERACT"), ("Versión", "1.0"), ("Estado", "PROPOSED — pendiente de aprobación del comité de transición"),
             ("Fecha", M.GEN_DATE), ("Commit AS-IS analizado", M.COMMIT), ("Base AS-IS", "findings as-is_fineract/ (27 aplicaciones, 12.718 requisitos)"),
             ("Base TO-BE", "dominios to-be_fineract/ (17 dominios, 16.295 filas de mapping)"), ("Autor", "Devin (análisis estático automatizado)")])

    # 1 ----------------------------------------------------------------
    d.h1("Control del documento")
    d.p("Este plan es una propuesta (PROPOSED). Ninguna oleada, decisión, umbral o fecha está aprobada ni implementada. "
        "Todo lo que no se observa en el código o en los artefactos AS-IS/TO-BE se marca como UNKNOWN o como 'a medir en W0'. "
        "No se inventan duraciones, volúmenes, SLA, RPO/RTO ni costes: las ventanas mínimas de paralelo se expresan en ciclos de negocio (cierres, abonos de intereses, COB), no en días.")
    d.kv([("Alcance", "Transición del sistema de registro (system of record, SoR) de las 27 aplicaciones lógicas AS-IS a los 17 dominios TO-BE, manteniendo ambos sistemas conectados hasta decomisionar la última aplicación AS-IS."),
          ("Fuera de alcance", "Implementación del TO-BE; cambios en Apache Fineract; ejecución de migraciones, COB o despliegues; desarrollo de funcionalidad bancaria nueva."),
          ("Artefactos asociados", "transition-plan.json, wave-requirements.csv, application-decommission.csv, data-migration-plan.csv, routing-plan.csv, integration-coexistence.csv, batch-transition.csv, cross-system-sagas.csv, risk-register.csv, test-strategy.csv, external-systems-transition.csv, roadmap.html"),
          ("Reproducibilidad", "python3 _generator/publish_plan.py (determinista; lee sólo artefactos del repositorio)")])

    # 2 ----------------------------------------------------------------
    d.h1("Resumen ejecutivo")
    d.p("Fineract AS-IS es un único despliegue con 27 aplicaciones lógicas fuertemente acopladas (ciclo de dependencias de código entre 22 aplicaciones y 78 pares de aplicaciones unidas por claves foráneas). "
        "Una migración en bloque (big bang) o una extracción inmediata a microservicios no está justificada por la evidencia. "
        "El plan propone una transición estranguladora (strangler) en {len(M.WAVES)} oleadas (W0–{M.LAST}), en la que el sistema de registro de cada dominio TO-BE se mueve COMPLETO (requisitos, tablas, rutas, jobs, pasos COB, integraciones y eventos), por anillos de tenants, de AS-IS a TO-BE detrás de un gateway, "
        "con datos replicados en ambos sentidos, eventos puenteados y sagas para las operaciones que cruzan sistemas, hasta que la última aplicación AS-IS deja de tener datos, rutas, jobs y consumidores.")
    d.bullets([
        "W0: gobierno y habilitadores de convivencia (gateway, registro de propiedad, CDC, sincronización inversa, puente de eventos, ACL, comparador). Ningún dominio cambia de sistema de registro.",
        "W1: DOM-T04 Plataforma núcleo + DOM-T03 Orquestación y COB (fecha de negocio y planificador únicos; el orquestador TO-BE dispara los jobs AS-IS por API).",
        "W2: DOM-T01 Identidad y acceso + DOM-T02 Integración y eventos.",
        "W3: DOM-F12 Documentos, DOM-F11 Comunicaciones y DOM-F13 Informes: dominios de negocio sin saldos.",
        "W4: DOM-F10 Organización + DOM-F08 Catálogo de productos y precios (datos de referencia).",
        "W5: DOM-F01 Parte y Cliente (maestro del que cuelgan los contratos).",
        "W6: DOM-F07 Contabilidad + DOM-F05 Capital social (primer dinero, riesgo acotado).",
        "W7: DOM-F04 Depósitos y ahorro + DOM-F06 Pagos (sagas con préstamos AS-IS).",
        "W8: DOM-F02 Originación; W9: DOM-F03 Préstamos (cartera completa por tenant); W10: DOM-F09 Inversores.",
        f"{M.LAST}: decomisión final: archivo de históricos, retirada de sincronizaciones y del despliegue único AS-IS."])
    d.table(["Indicador", "Valor"], [
        ("Requisitos AS-IS asignados a una oleada", f"{cnt['requirements']} (100 %)"), ("Tablas con oleada y estrategia de migración", cnt["tables"]),
        ("Rutas API con plan de enrutamiento", cnt["routes"]), ("Integraciones con plan de convivencia", cnt["integrations"]),
        ("Jobs / pasos COB con oleada de traspaso", f"{cnt['jobs']} / {cnt['cob_steps']}"), ("Flujos transaccionales cruzados (sagas) identificados", len(model["sagas"])),
        ("Riesgos registrados", len(model["risks"])), ("Tipos de prueba", len(model["tests"]))], widths=[10, 7])
    d.image(out / "diagrams" / "roadmap.png", 16.5, "Figura 1. Hoja de ruta por oleadas.")

    # 3 ----------------------------------------------------------------
    d.h1("Hallazgos AS-IS que condicionan la transición")
    blk = [f for f in M.FINDINGS if f["potential_blocker"] == "True"]
    d.p(f"De los {len(M.FINDINGS)} findings AS-IS, {len(blk)} están marcados como bloqueantes potenciales para la modernización. Agrupados por tema:")
    g = C.defaultdict(list)
    for f in blk:
        g[f["title"].split("(")[0].strip()[:90]].append(f["finding_id"])
    d.table(["Tema", "Findings", "Implicación para el plan"], [
        (k, f"{len(v)}: {', '.join(v[:4])}{'…' if len(v) > 4 else ''}",
         "Se mitiga con estrangulamiento por API y sincronización inversa; ver registro de riesgos") for k, v in sorted(g.items(), key=lambda x: -len(x[1]))], widths=[6, 5, 6], font=7.5)
    d.bullets([
        "Sistema de registro único por tenant: todas las aplicaciones comparten la BD del tenant; mover una capacidad implica separar su sistema de registro sin romper las FKs de las demás.",
        "Pipelines de comandos legacy y tipado (FSIP-5) coexisten en el AS-IS: el TO-BE usa sólo el tipado y la ACL traduce entre ambos.",
        "COB y jobs operan sobre la cartera completa del tenant: no pueden ejecutarse en dos sistemas a la vez sobre los mismos contratos.",
        "Eventos de negocio Avro (196) con outbox: base del puente de eventos; no existe especificación AsyncAPI en el AS-IS (se propone en TO-BE).",
        "NFR, volúmenes, SLA y RPO/RTO: UNKNOWN en el descubrimiento estático; se miden en W0 antes de fijar umbrales.",
        "UI (web-app) y self-service: repositorios externos NOT_ACCESSIBLE; se protege su compatibilidad manteniendo el contrato REST en el gateway."])

    # 4 ----------------------------------------------------------------
    d.h1("Principios de transición segura")
    d.bullets([
        "P1 — Un solo sistema de registro por (tenant, entidad) en cada momento; el registro de propiedad es la única fuente de verdad.",
        "P2 — Conectividad permanente: AS-IS y TO-BE se comunican por gateway, ACL, CDC, sincronización inversa y puente de eventos desde W0 hasta W11.",
        "P0 — Migración por dominio completo: un dominio cambia de sistema de registro entero en una sola oleada; el riesgo se acota por anillos de tenants, paralelo en ciclos de negocio y rollback por tenant, no partiendo el dominio.",
        "P3 — Comportamiento preservado: cada requisito AS-IS (ID sin cambios) se verifica en TO-BE en su oleada; los cambios sólo con aprobación (PENDING_APPROVAL).",
        "P4 — Datos primero, tráfico después: no se conmuta una ruta sin datos reconciliados al 100 % y sin réplica inversa activa.",
        "P5 — Reversibilidad: toda conmutación es por configuración, por tenant y con rollback ensayado; se declara explícitamente el punto de no retorno (PONR).",
        "P6 — Nada de doble ejecución: jobs, COB, envíos y efectos externos se ejecutan en un único sistema por tenant.",
        "P7 — Sin nuevas FKs entre dominios; las existentes se mantienen en las tablas legacy hasta decomisionar al último consumidor (ADR-004).",
        "P8 — Progresión de menor a mayor riesgo financiero y de mayor a menor fan-in de dependencias.",
        "P9 — Despliegue por anillos de tenants: tenant de prueba → tenant piloto → resto.",
        "P10 — Evidencia antes de avanzar: cada oleada cierra con criterios de salida medibles y firma de negocio, operaciones, seguridad y riesgos."])

    # 5 ----------------------------------------------------------------
    d.h1("Arquitectura de convivencia")
    d.image(out / "diagrams" / "coexistence.png", 16.5, "Figura 2. Componentes de convivencia.")
    d.table(["Componente", "Función", "Desde", "Hasta"], [
        ("Gateway de convivencia", "Punto de entrada único; enrutamiento por tenant/ruta/entidad; shadow, comparación y agregación", "W0", "W11 (queda como gateway TO-BE)"),
        ("Registro de propiedad", "Tabla (tenant, tipo de entidad, id) → sistema de registro; versionado y auditado", "W0", "W11"),
        ("IdP común OAuth2/OIDC", "Una sesión válida en ambos sistemas; permisos con los mismos códigos", "W2", "permanente"),
        ("ACL", "Traducción JsonCommand/CommandWrapper ↔ DTOs tipados; llamadas cruzadas y sagas", "W0", "W11"),
        ("CDC AS-IS → TO-BE", "Captura basada en log de la BD de cada tenant; modelos de lectura y cargas delta", "W0", "W11"),
        ("Sincronización inversa TO-BE → AS-IS", "Mantiene completas las tablas legacy de dominios ya migrados para el código y las FKs AS-IS", "W1", "W11"),
        ("Puente de eventos", "Republica el outbox AS-IS (m_external_event) en el bus TO-BE con el mismo esquema Avro", "W0", "W11"),
        ("Orquestador de cierre (DOM-T03)", "Fecha de negocio y planificador únicos; dispara jobs/COB AS-IS por la API de jobs y secuencia el COB TO-BE", "W1", "W11"),
        ("Comparador de paralelo", "Compara respuestas, eventos, saldos, calendarios y asientos", "W0", "W10"),
        ("Motor de reconciliación", "Recuentos, checksums, sumas de control monetarias, invariantes", "W0", "W11")], widths=[4, 8, 2, 3])
    d.h2("Modos de enrutamiento")
    d.table(["Modo", "Comportamiento", "Uso"], [
        ("AS-IS", "La petición va al AS-IS", "Antes de la oleada"),
        ("SHADOW", "Lectura al SoR + copia a TO-BE; sólo se compara", "Paralelo de lecturas"),
        ("AS-IS con verificación", "Escritura en AS-IS; TO-BE ejecuta en entorno espejo sin efecto y se compara", "Paralelo de escrituras"),
        ("TO-BE", "La petición va al TO-BE; la sincronización inversa refleja en legacy", "Tras el cutover"),
        ("AGREGADO", "El gateway consulta ambos y compone la respuesta", "makercheckers, auditoría, búsqueda, jobs")], widths=[4, 9, 4])
    d.h2("Reglas de dual-write")
    d.p("No se usa dual-write desde la aplicación (escribir en ambos sistemas en la misma petición) porque no garantiza atomicidad. "
        "La copia en el otro sistema siempre la hace un mecanismo asíncrono con outbox/CDC, idempotente y reconciliado. La única escritura síncrona cruzada es la de las sagas, con compensación.")

    # 6 ----------------------------------------------------------------
    d.h1("Estrategia de secuenciación")
    d.p("El orden se deriva de las dependencias TO-BE (fan-in: cuántos dominios dependen de uno), del riesgo financiero (dominios que mueven saldos) y del tamaño (requisitos, tablas, APIs, eventos, jobs).")
    d.table(["Dominio", "Nombre", "Oleada", "Req.", "Tablas", "APIs", "Eventos", "Jobs/COB", "Fan-in", "Fan-out", "Dinero"],
            [(m["domain_id"], m["name"], m["wave"], m["requirements"], m["tables"], m["apis"], m["events"], m["jobs_and_cob"], m["fan_in"], m["fan_out"], m["money"])
             for m in sorted(model["metrics"], key=lambda x: (M.WI[x["wave"]], x["domain_id"]))], font=7)
    d.p("Unidad de migración: el dominio completo. No hay excepciones por capacidad: todos los requisitos, tablas, rutas, jobs y pasos COB de un dominio cambian de sistema de registro en la misma oleada (comprobado por el quality gate). "
        "Dentro de la oleada el riesgo se reduce desplegando el dominio por anillos de tenants (prueba -> piloto -> resto), cada uno con su paralelo, su PONR y su rollback.")
    d.p("Única salvedad, que no es una migración: los requisitos que se retiran en lugar de migrarse se verifican en la decomisión final.")
    d.table(["Tipo de mapping", "Oleada", "Requisitos"], [(c["mapping_type"], c["wave"], c["requirements"]) for c in model["retirement_exceptions"]], widths=[8, 4, 5])
    d.p("Jobs con lógica de otro dominio: el planificador (DOM-T03) migra completo en W1 y dispara por la API de jobs AS-IS (POST /v1/jobs/{jobId}?command=executeJob) la lógica que todavía pertenece a dominios en AS-IS (p. ej. LOAN_COB hasta W9). "
        "Así el dominio de orquestación no se parte y nunca hay dos planificadores para el mismo job.")
    d.p("Alternativas descartadas: (a) big bang — riesgo inaceptable por el acoplamiento observado; (b) empezar por préstamos — DOM-F03 depende de 13 dominios y tiene 73 tablas; "
        "(c) extraer microservicios por Service Domain BIAN — los Service Domains son referencia de capacidades, no unidades de despliegue (ADR-001).", italic=True)

    # 7 ----------------------------------------------------------------
    d.h1("Detalle por oleada")
    for w in model["waves"]:
        s = wave_slice(w["id"], reqs, tables, routes, ints, jobs, model["apps"])
        d.h2(f"{w['id']} — {w['name']}")
        d.kv([("Objetivo", w["objective"]), ("Justificación", w["rationale"]),
              ("Dominios que pasan a TO-BE", ", ".join(f"{k} {M.DOMS[k]['name']}" for k, v in M.DOMAIN_WAVE.items() if v == w["id"]) or "—"),
              ("Aplicaciones AS-IS afectadas", ", ".join(s["apps_touch"]) or "—"),
              ("Aplicaciones en decomisión funcional al cierre", ", ".join(a["application_id"] for a in s["apps_func"]) or "—"),
              ("Requisitos a verificar", f"{len(s['reqs'])} ({', '.join(f'{k} {v}' for k, v in C.Counter(r['requirement_type'] for r in s['reqs']).most_common())})"),
              ("Requisitos PENDING_APPROVAL", sum(1 for r in s["reqs"] if r["approval_status"] == "PENDING_APPROVAL")),
              ("Tablas que cambian de SoR", len(s["tables"])), ("Rutas que se conmutan", f"{len(s['routes'])}: {', '.join(prefixes(s['routes'])[:14])}"),
              ("Jobs / pasos COB que se traspasan", ", ".join(j["name"] for j in s["jobs"]) or "—"),
              ("Integraciones que pasan a nativas TO-BE", len(s["ints"])), ("Puentes de convivencia activos en la oleada", len(s["bridges"]))])
        if w["subwaves"]:
            d.table(["Anillo", "Contenido"], w["subwaves"], widths=[3, 14])
        for title, key in (("Criterios de entrada", "entry"), ("Actividades", "activities"), ("Convivencia durante la oleada", "coexistence"),
                           ("Pruebas específicas", "tests"), ("Runbook de cutover", "cutover"), ("Criterios de salida", "exit")):
            d.h3(title)
            d.bullets(w[key])
        d.kv([("Paralelo", w["parallel"]), ("Rollback", w["rollback"]), ("Punto de no retorno (PONR)", w["ponr"]),
              ("Riesgos principales", ", ".join(r["risk_id"] for r in model["risks"] if M.in_waves(w["id"], r["waves"])))])

    # 8 ----------------------------------------------------------------
    d.h1("Integraciones durante la convivencia")
    d.h2("Integraciones entre dominios")
    cross = [i for i in ints if i["cross_system_window"]]
    d.p(f"De {len(ints)} integraciones TO-BE, {len([i for i in ints if i['target_kind'] == 'DOMAIN'])} son entre dominios; {len(cross)} cruzan sistemas (AS-IS ↔ TO-BE) durante alguna ventana y necesitan un puente. "
        "El detalle por integración está en integration-coexistence.csv.")
    bc = C.Counter((i["cross_system_window"], i["bridge"][:70]) for i in cross)
    d.table(["Ventana", "Puente", "Integraciones"], [(k[0], k[1] + "…", v) for k, v in sorted(bc.items(), key=lambda x: (x[0][0], -x[1]))], widths=[2.5, 12, 2.5], font=7.5)
    d.h2("Sistemas externos")
    d.table(["Sistema", "Nombre", "Oleada de conmutación", "Enfoque"], [(e["system_id"], e["name"], e["switch_wave"], e["approach"]) for e in model["externals"]], widths=[3, 4, 2.5, 7.5], font=7.5)
    d.h2("APIs y contratos")
    d.bullets(["Los consumidores (web-app, SDK, integraciones) siguen usando /v1 con el mismo contrato: el gateway decide el destino. Contrato OpenAPI TO-BE versionado por dominio; cambios incompatibles prohibidos durante la convivencia.",
               f"{len(routes)} operaciones con plan de enrutamiento (routing-plan.csv); clave de enrutamiento por tenant + método + ruta, conmutada por dominio completo y por anillo de tenants.",
               "Errores: mismo código funcional (userMessageGlobalisationCode) y mismo estado HTTP que AS-IS (verificado por requisitos ERR).",
               "Idempotencia: cabecera de idempotencia en todas las escrituras cruzadas y en las sagas; el AS-IS incluye un módulo de idempotencia para el pipeline tipado (fineract-command-idempotency); su cobertura en los endpoints legacy es UNKNOWN y se valida por endpoint en W0."])
    d.h2("Eventos")
    d.bullets(["Los 196 eventos AS-IS (m_external_event, Avro) se republican en el bus TO-BE con el mismo esquema y nombre de tipo.",
               "Cuando una entidad cambia de SoR, el evento lo emite TO-BE; el puente filtra los eventos AS-IS de entidades ya migradas para evitar duplicados.",
               "Webhooks: un solo emisor por (tenant, entidad, acción); conmutación en W2 con verificación de payload.",
               "Reconciliación diaria de recuentos por tipo de evento AS-IS + TO-BE frente a transacciones de negocio."])

    # 9 ----------------------------------------------------------------
    d.h1("Transición de datos")
    d.h2("Principios")
    d.bullets(["IDs legacy preservados en TO-BE; las altas nuevas en TO-BE usan un rango reservado por tenant para que la sincronización inversa no colisione.",
               "Cada tabla tiene un único dominio propietario (data-ownership-matrix); los demás leen por API, evento o modelo de lectura.",
               "Ciclo por tabla: perfilado → limpieza → carga inicial → CDC de puesta al día → reconciliación → congelación → delta final → reconciliación final → conmutación → sincronización inversa.",
               "Datos monetarios: sumas de control por columna DECIMAL, por tenant, oficina, producto y divisa; tolerancia 0.",
               "Datatables de usuario (x_registered_table) y códigos: se migran con su entidad propietaria; su esquema es dinámico por tenant y se inventaría en W0.",
               "Históricos y auditoría (m_portfolio_command_source, request_audit_table, batch_*): se archivan en sólo lectura en W11, no se migran como operativos.",
               "Tablas transitorias (bloqueos, cachés, tokens): se drenan antes del corte y se regeneran.",
               "Multi-tenant: la migración se repite por tenant; el registro de tenants se lee por CDC desde W0."])
    d.h2("Tablas por oleada y categoría")
    tc = C.Counter((t["migration_wave"], t["category"]) for t in tables)
    cats = ["REFERENCE", "MASTER", "TRANSACTIONAL", "HISTORY", "TRANSIENT", "TENANT_REGISTRY"]
    d.table(["Oleada"] + cats + ["Total"], [[w] + [tc[(w, c)] for c in cats] + [sum(tc[(w, c)] for c in cats)] for w in M.WAVE_IDS], font=7.5)
    d.table(["Categoría", "Estrategia"], [(k, v) for k, v in M.STRATEGY.items()], widths=[4, 13])
    d.h2("Sincronización inversa")
    rs = C.Counter(t["reverse_sync_until"] for t in tables if t["reverse_sync_until"])
    d.p(f"{sum(rs.values())} tablas necesitan réplica en legacy tras su migración porque las leen o referencian aplicaciones AS-IS que migran después. "
        f"Distribución por oleada en que puede desactivarse: {', '.join(f'{k}: {v}' for k, v in sorted(rs.items(), key=lambda x: M.WI[x[0]]))}.")
    d.h2("Calidad y reconciliación")
    d.table(["Control", "Momento", "Criterio"], [
        ("Perfilado (nulos, duplicados, huérfanos, rangos)", "Antes de la carga inicial", "Plan de limpieza aprobado"),
        ("Recuento de filas por tabla y tenant", "Cada carga y diariamente", "Igual"),
        ("Checksum por fila de columnas de negocio", "Carga y delta final", "Igual"),
        ("Sumas de control monetarias", "Carga, delta final y diario", "Diferencia 0"),
        ("Integridad referencial lógica", "Tras la carga", "0 huérfanos"),
        ("Invariantes de negocio (saldo = Σ transacciones; balance de comprobación cuadrado)", "Diario", "Se cumplen"),
        ("Latencia y retraso del CDC", "Continuo", "Umbral fijado con la línea base W0")], widths=[7, 5, 5])

    # 10 ----------------------------------------------------------------
    d.h1("Batch, COB y fecha de negocio")
    d.bullets(["Regla de oro: cada job y cada paso COB se ejecuta en un único sistema por tenant; la desactivación en AS-IS y la activación en TO-BE se hacen en el mismo cambio controlado.",
               "Fecha de negocio y fecha COB únicas: maestro AS-IS hasta W1; desde W1 DOM-T04/DOM-T03 en TO-BE las gobiernan, las replican a legacy antes de cada COB y ordenan el COB de ambos sistemas.",
               "Orden del cierre en convivencia: COB AS-IS (lo que quede) → ingestión CDC → COB TO-BE → contabilidad → informes. Un fallo detiene la cadena (no se avanza la fecha).",
               "Préstamos: DOM-F03 se corta por tenant completo en W9, así un tenant nunca tiene préstamos en dos COB y no hace falta excluir préstamos migrados del COB AS-IS.",
               "Catch-up: si un sistema se retrasa, se recupera antes de avanzar la fecha común.",
               "Paralelo de COB: TO-BE ejecuta en modo cálculo sin efectos y se comparan resultados y eventos paso a paso."])
    d.table(["Tipo", "Nombre", "App AS-IS", "Dominio", "Oleada"], [(j["kind"], j["name"], j["as_is_application"], j["target_domain"], j["transfer_wave"])
                                                              for j in sorted(jobs, key=lambda x: (M.WI[x["transfer_wave"]], x["kind"], x["name"]))], font=7)

    # 11 ----------------------------------------------------------------
    d.h1("Operaciones que cruzan sistemas (sagas)")
    d.p("Operaciones que hoy son atómicas dentro del monolito y que, durante una ventana, tendrán un extremo en AS-IS y otro en TO-BE. Cada una se convierte en saga con idempotencia y compensación.")
    d.table(["ID", "Flujo", "Origen → destino", "Ventana cruzada", "Tratamiento"], [
        (s["saga_id"], s["flow"], f"{s['source_domain']} → {s['target_domain']}", f"{s['cross_system_from']}–{s['cross_system_until']}" if s["cross_system"] else "no cruza", s["handling"])
        for s in model["sagas"]], widths=[1.6, 4, 3, 2, 6.4], font=7.5)

    # 12 ----------------------------------------------------------------
    d.h1("Seguridad y acceso durante la convivencia")
    d.bullets(["Identidad: IdP OAuth2/OIDC común desde W2; usuarios, roles y permisos maestros en TO-BE (DOM-T01) con réplica a AS-IS.",
               "Autorización: mismos códigos de permiso; matriz de autorización probada en ambos sistemas (1.025 requisitos AUTH).",
               "Maker-checker: misma configuración por tarea; bandeja agregada; las aprobaciones pendientes se drenan antes de cada cutover de su entidad.",
               "Tenant: propagación de la cabecera de tenant en gateway, ACL, CDC y eventos; pruebas de aislamiento.",
               "Canales de convivencia (CDC, sincronización inversa, puente, ACL): cuentas técnicas de mínimo privilegio, mTLS y cifrado en tránsito; secretos en gestor de secretos.",
               "Findings SEC a remediar antes de exponer la convivencia: autenticación Basic por defecto, credenciales por defecto, keystore autofirmado, avisos en dependencias (pendientes de aplicabilidad), registro de emails.",
               "Responsabilidades de plataforma (ADR-007): TLS, WAF, limitación de tasa, cifrado en reposo.",
               "Auditoría continua: toda operación conserva su rastro (m_portfolio_command_source en AS-IS, auditoría TO-BE) y el gateway registra el sistema que la atendió."])

    # 13 ----------------------------------------------------------------
    d.h1("Estrategia de pruebas")
    d.table(["ID", "Tipo", "Alcance", "Oleadas", "Responsable", "Criterio de salida"], [(t["test_id"], t["type"], t["scope"], t["waves"], t["owner_role"], t["exit_criterion"]) for t in model["tests"]], font=7)
    d.h2("Verificación de requisitos")
    d.p("Cada requisito AS-IS tiene asignada su técnica de verificación y su criterio de aceptación en wave-requirements.csv, según su tipo:")
    d.table(["Tipo", "Técnica", "Criterio", "Requisitos"], [(k, v[0], v[1], sum(1 for r in reqs if r["requirement_type"] == k)) for k, v in M.REQ_TYPE_TEST.items()], widths=[1.5, 5, 8, 2.5], font=7.5)
    d.h2("Entornos y datos de prueba")
    d.table(["Entorno", "Uso", "Datos"], [
        ("DEV", "Desarrollo y unitarias", "Sintéticos"), ("SIT", "Integración AS-IS + TO-BE con todos los puentes", "Sintéticos + semilla Liquibase"),
        ("PRE", "Ensayos de migración (mock 1–3), rendimiento, UAT", "Copia de producción anonimizada"),
        ("PARALELO", "Shadow y comparación con tráfico real", "Producción (sólo lectura / sin efectos)"), ("DR", "Recuperación ante desastre", "Réplica")], widths=[3, 8, 6])
    d.h2("Oráculo de regresión AS-IS")
    d.p("La suite AS-IS se reutiliza como oráculo contra el gateway (los ficheros de test observados por aplicación están abajo; es inventario estático, no evidencia de ejecución).")
    d.table(["Aplicación", "Ficheros de test"], [(r["application_id"], r["test_files"]) for r in model["regression_baseline"]], widths=[5, 4], font=7.5)

    # 14 ----------------------------------------------------------------
    d.h1("Ejecución en paralelo")
    d.bullets(["Lecturas: espejadas en shadow; se comparan respuestas normalizadas (orden, marcas de tiempo, IDs técnicos excluidos).",
               "Escrituras: el SoR ejecuta; el otro sistema ejecuta en entorno espejo sin efectos; se comparan estado resultante, eventos y asientos.",
               "Batch/COB: el TO-BE calcula sin efectos; se comparan por contrato y por paso.",
               "Clasificación de diferencias: defecto TO-BE, defecto AS-IS conocido, diferencia aceptada (con aprobación), ruido del comparador.",
               "Ventana mínima: definida en ciclos de negocio por oleada (ver detalle); se amplía si aparecen diferencias no explicadas.",
               "Salida del paralelo: 0 diferencias no explicadas durante la ventana completa."])

    # 15 ----------------------------------------------------------------
    d.h1("Cutover, go/no-go y rollback")
    d.h2("Runbook tipo por tenant")
    d.bullets(["T-2 semanas: congelación de cambios en el alcance; mock 3 superado; comunicación a usuarios.",
               "T-1 día: go/no-go preliminar; comprobación de backups AS-IS y TO-BE; on-call reforzado.",
               "T0 (tras COB): drenar maker-checker y sagas; detener jobs del alcance; delta final por CDC; reconciliación final.",
               "Go/no-go final con resultados de reconciliación.",
               "Conmutar el registro de propiedad (rutas y jobs) para el tenant; activar sincronización inversa.",
               "Smoke tests por rol y proceso; verificación de eventos y asientos.",
               "Hypercare: soporte reforzado durante al menos el primer ciclo de negocio relevante de la oleada."])
    d.h2("Checklist go/no-go")
    d.table(["Criterio", "Evidencia"], [
        ("Criterios de entrada y salida de la oleada anterior cumplidos", "Acta del comité"), ("Paralelo sin diferencias no explicadas", "Informe del comparador"),
        ("Reconciliación de datos al 100 %", "Informe de reconciliación"), ("Ensayo de cutover y rollback dentro de la ventana", "Informe de mock 3"),
        ("Pruebas de seguridad sin hallazgos críticos/altos abiertos", "Informe de seguridad"), ("Rendimiento sin regresión frente a la línea base", "Informe de rendimiento"),
        ("UAT y OAT firmadas", "Actas"), ("Runbook, on-call y comunicación listos", "Checklist de operaciones"), ("Requisitos PENDING_APPROVAL de la oleada resueltos", "Registro de decisiones")], widths=[10, 7])
    d.h2("Rollback")
    d.bullets(["Antes del PONR: revertir el registro de propiedad; las tablas legacy están completas por la sincronización inversa; las operaciones hechas en TO-BE ya están en AS-IS.",
               "Tras el PONR: corrección hacia delante (fix-forward); contingencia operativa manual documentada por proceso.",
               "Disparadores de rollback: diferencias de reconciliación, errores funcionales críticos, saturación, incidente de seguridad, fallo de sagas sin compensar."])

    # 16 ----------------------------------------------------------------
    d.h1("Observabilidad y KPIs de convivencia")
    d.table(["KPI", "Descripción", "Umbral"], [
        ("Retraso del CDC", "Tiempo entre commit AS-IS y disponibilidad en TO-BE", "A fijar con la línea base W0"),
        ("Retraso de la sincronización inversa", "Tiempo entre commit TO-BE y reflejo en legacy", "A fijar en W0"),
        ("Diferencias de paralelo", "Diferencias no explicadas por día", "0 para salir del paralelo"),
        ("Diferencias de reconciliación", "Por tabla y suma monetaria", "0"), ("Sagas abiertas", "Sagas en estado intermedio > umbral", "0 al cierre diario"),
        ("Eventos duplicados / perdidos", "Por tipo de evento", "0"), ("Ejecuciones duplicadas de jobs", "Mismo job y tenant en ambos sistemas", "0"),
        ("Errores por ruta y sistema", "Tasa de errores 5xx/4xx frente a la línea base", "Sin regresión"),
        ("Latencia por ruta y sistema", "Percentiles frente a la línea base", "Sin regresión")], widths=[4, 8, 5])
    d.p("Trazas OpenTelemetry con un id de correlación que atraviesa gateway, AS-IS, ACL, TO-BE y eventos. Los SLA/SLO no se fijan aquí porque no hay evidencia observada (UNKNOWN).", italic=True)

    # 17 ----------------------------------------------------------------
    d.h1("Gobierno, organización y gestión del cambio")
    d.table(["Órgano / rol", "Responsabilidad"], [
        ("Comité de transición", "Aprueba ADRs, oleadas, go/no-go y PONR"), ("Autoridad de diseño", "Contratos, registro de propiedad, desviaciones"),
        ("Dueño de negocio por dominio", "Requisitos PENDING_APPROVAL, UAT, aceptación de diferencias"), ("Riesgos y cumplimiento", "Registro de riesgos, retención, regulatorio"),
        ("Seguridad", "Modelo de amenazas de convivencia, pruebas de seguridad"), ("Operaciones", "Runbooks, on-call, hypercare, DR"),
        ("Datos", "Migración, reconciliación y calidad"), ("QA", "Estrategia de pruebas, comparador, regresión")], widths=[5, 12])
    d.bullets(["Congelación de cambios en el alcance de la oleada desde el mock 3 hasta el fin del hypercare; los cambios urgentes se aplican en ambos sistemas con prueba de paridad.",
               "Ventanas de cambio: tras COB y fuera de cierres contables; se fijan con operaciones.",
               "Formación: usuarios (cambios visibles: re-autenticación, bandeja agregada), soporte (cómo saber qué sistema atendió una operación), operaciones (runbooks de ambos sistemas).",
               "Comunicación: plan por oleada a usuarios internos, integradores y consumidores de eventos/webhooks.",
               "Soporte: el registro de propiedad y las trazas permiten dirigir cada incidencia al equipo del sistema correcto.",
               "Continuidad: procedimiento manual de contingencia por proceso crítico (desembolso, cobro, transferencia) mientras dure la convivencia."])

    # 18 ----------------------------------------------------------------
    d.h1("Registro de riesgos")
    d.table(["ID", "Oleadas", "Riesgo", "Findings origen", "P", "I", "Mitigación", "Contingencia"], [
        (r["risk_id"], r["waves"], r["risk"], ", ".join(r["source_findings"][:3]) + ("…" if len(r["source_findings"]) > 3 else ""), r["probability"], r["impact"], r["mitigation"], r["contingency"])
        for r in model["risks"]], font=7)
    d.p("Probabilidad e impacto son valoraciones cualitativas del plan, no mediciones.", italic=True)

    # 19 ----------------------------------------------------------------
    d.h1("Decomisión progresiva")
    d.p("Decomisión funcional: la aplicación ya no tiene rutas, escrituras, jobs ni eventos propios en AS-IS. Retirada de datos legacy: se desactiva la sincronización inversa de sus tablas cuando ningún consumidor AS-IS las necesita. Retirada física: el despliegue único se apaga en W11.")
    d.table(["App", "Nombre", "Req.", "Primera oleada", "Decomisión funcional", "Retirada datos legacy", "Rol residual"], [
        (a["application_id"], a["name"], a["requirements"], a["first_wave"], a["functional_decommission_wave"], a["legacy_data_retirement_wave"], a["hosts"])
        for a in model["apps"]], font=7)
    d.h2("Verificación final antes de apagar el AS-IS")
    d.bullets(["0 rutas con destino AS-IS en el gateway durante un ciclo completo de negocio.", "0 escrituras en la BD AS-IS (salvo sincronización inversa) y 0 jobs AS-IS activos.",
               "0 consumidores del outbox AS-IS y 0 lecturas CDC necesarias.", "12.718 requisitos con verificación registrada en TO-BE o retirada aprobada.",
               "Histórico archivado y consultable; prueba de auditoría superada.", "Aprobación de cumplimiento sobre la retención de datos AS-IS."])

    # 20 ----------------------------------------------------------------
    d.h1("Decisiones pendientes")
    d.table(["Decisión", "Necesaria para"], [
        ("ADR-001..ADR-007 (todos PROPOSED/PENDING_APPROVAL)", "W0"), ("Tecnología de gateway, CDC y bus (no observable en el AS-IS)", "W0"),
        ("Triaje de los 1.138 requisitos PENDING_APPROVAL (DOM-F08 1.082, DOM-T04 56)", "W0/W4"), ("Migración de credenciales (hash compatible o re-enrolamiento)", "W2"),
        ("Estrategia de reescritura de informes SQL", "W3"), ("Rango reservado de IDs por tenant", "W1"), ("Composición de los anillos de tenants por dominio (en especial DOM-F03)", "W0/W9"),
        ("Periodo de retención y formato de archivo del AS-IS", "W11"), ("Umbrales de NFR y RPO/RTO (tras medir la línea base)", "W0")], widths=[12, 5])

    # Anexos -----------------------------------------------------------
    d.h1("Anexo A — Requisitos por oleada y dominio")
    rd = C.Counter((r["wave"], r["target_domain"]) for r in reqs)
    d.table(["Oleada", "Dominio", "Requisitos"], [(w, dm, n) for (w, dm), n in sorted(rd.items(), key=lambda x: (M.WI[x[0][0]], x[0][1]))], widths=[3, 5, 3], font=7.5)
    d.h1("Anexo B — Rutas por oleada (prefijos)")
    for w in M.WAVE_IDS:
        rr = [r for r in routes if r["cutover_wave"] == w]
        if rr:
            d.p(f"{w} ({len(rr)}): " + ", ".join(prefixes(rr)))
    d.h1("Anexo C — Tablas por oleada")
    for w in M.WAVE_IDS:
        tt = [t for t in tables if t["migration_wave"] == w]
        if tt:
            d.p(f"{w} ({len(tt)}): " + ", ".join(t["table"] for t in tt))
    d.h1("Anexo D — Evidencias de las sagas")
    d.table(["ID", "Evidencia"], [(s["saga_id"], s["evidence"]) for s in model["sagas"]], widths=[2, 15], font=7)
    d.save(out / FILE)
    return model


if __name__ == "__main__":
    main()
    print("docx ok")
