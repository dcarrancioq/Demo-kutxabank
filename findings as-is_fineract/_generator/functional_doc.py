"""Renderizado DOCX de especificaciones funcionales (patrón SPEC-001) compartido por SDD AS-IS y TO-BE."""
import collections

import functional_model as F

W2 = [4.2, 12.8]


def ac_id(fid, n):
    return f"{fid}-AC{n:02d}"


def user_action(f):
    if f["kind"] in ("query", "report"):
        crit = [x for x, _ in f["inputs"]]
        return f"Solicita {f['operation']}" + (f", pudiendo indicar: {', '.join(crit)}" if crit else "") + "."
    n = len(f["inputs"])
    return f"Solicita {f['operation']}" + (f" informando {n} dato(s) de entrada" if n else "") + " desde la aplicación back-office u otro sistema autorizado (API REST)."


def system_steps(f):
    perm = ", ".join(x for x in F.perms_of(F.RBI[f["requirement_id"]])) or "de lectura correspondiente (no resuelto estáticamente)"
    st = [f"Comprueba que el usuario está autenticado en la institución (tenant) y tiene el permiso {perm}."]
    if f["kind"] in ("query", "report"):
        st += ["Recupera la información aplicando los criterios indicados.", "Devuelve el resultado sin modificar ningún dato."]
    else:
        mc = any("maker-checker" in t for _, t in f["access"])
        st.append("Registra la petición en el registro de comandos (auditoría)" + ("; si maker-checker está activo para el permiso, la deja pendiente de aprobación." if mc else "."))
        if f["inputs"]:
            st.append(f"Valida los {len(f['inputs'])} datos de entrada según sus reglas (ver «Datos de entrada»).")
        if f["rules"]:
            st.append(f"Aplica {len(f['rules'])} regla(s) de negocio; si alguna no se cumple, rechaza la operación (ver «Reglas de negocio»).")
        st.append("Guarda los cambios" + (" de forma atómica (todo o nada)." if f["atomicity"] else "."))
        st += [x for x in f["result"][1:]]
        st.append(f["result"][0])
    return "\n".join(f"{i}. {x}" for i, x in enumerate(st, 1))


def detail_rows(f):
    rows = [("Requisito", f["statement"]), ("Actor", f["actor"]), ("Capacidad", f["capability"]), ("Qué hace el usuario", user_action(f)),
            ("Qué hace el sistema", system_steps(f))]
    if f["inputs"]:
        rows.append(("Datos de entrada", "\n".join(f"• {F.ident_es(n)}: {r}" for n, r in f["inputs"])))
    if f["rules"]:
        rows.append(("Reglas de negocio", "\n".join(f"• {t} [{i}]" for i, t in f["rules"])))
    rows.append(("Resultado", "\n".join(f["result"])))
    rows.append(("Control de acceso y auditoría", "\n".join(f"• {t}" + (f" [{i}]" if i else "") for i, t in f["access"])))
    if f["atomicity"]:
        rows.append(("Integridad", "\n".join(f"{t} [{i}]" for i, t in f["atomicity"])))
    rows.append(("Excepciones", "\n".join(f"• {x}" for x in f["exceptions"])))
    rows.append(("Criterios de aceptación", ", ".join(ac_id(f["requirement_id"], n) for n in range(1, len(f["acceptance"]) + 1)) + " (sección «Criterios de aceptación»)."))
    src = []
    if f["endpoints"]:
        src.append("Operación API: " + "; ".join(f["endpoints"]))
    src.append(f"Componente: {f['component']}" + (f" → {f['service']}" if f["service"] else ""))
    if f["contract_ids"]:
        src.append("Contrato: " + ", ".join(f["contract_ids"]))
    src.append("Evidencias: " + ", ".join(f["evidence_ids"]))
    rows.append(("Origen AS-IS y evidencias", "\n".join(src)))
    return rows


def fr_section(doc, frs, group_key="capability", extra=None, intro=None):
    """SPEC-001 §6: tabla ID|Requisito por capacidad + ficha detallada por requisito."""
    if intro:
        doc.p(intro)
    groups = collections.OrderedDict()
    for f in sorted(frs, key=lambda x: (x[group_key] or "", x["requirement_id"])):
        groups.setdefault(f[group_key] or "Sin capacidad", []).append(f)
    for g, lst in groups.items():
        doc.h2(f"{g} ({len(lst)} requisitos)")
        doc.table(["ID", "Requisito"], [[f["requirement_id"], f["statement"]] for f in lst], widths=[3.4, 13.6], font=8.5)
        for f in lst:
            rows = detail_rows(f) + (extra(f) if extra else [])
            if hasattr(doc, "card"):
                doc.h3(F.ucfirst(f["operation"]), rid=f["requirement_id"])
                doc.card(rows, tags=[("TIPO", "Consulta" if f["kind"] in ("query", "report") else "Operación"), ("ACTOR", f["actor"]), ("CAPACIDAD", f["capability"])])
                continue
            doc.h3(f"{f['requirement_id']} — {F.ucfirst(f['operation'])}")
            doc.table(["Aspecto", "Especificación"], rows, widths=W2, font=8)


def ac_section(doc, frs, group_key="capability"):
    groups = collections.OrderedDict()
    for f in sorted(frs, key=lambda x: (x[group_key] or "", x["requirement_id"])):
        groups.setdefault(f[group_key] or "Sin capacidad", []).append(f)
    for g, lst in groups.items():
        doc.h2(g)
        rows = []
        for f in lst:
            for n, (name, gv, wh, th, rid) in enumerate(f["acceptance"], 1):
                rows.append([ac_id(f["requirement_id"], n), f"{F.ucfirst(f['operation'])} — {name}", f"Dado {gv}", f"Cuando {wh}", f"Entonces {th}", rid])
        doc.table(["ID", "Criterio", "Given (dado)", "When (cuando)", "Then (entonces)", "Requisito"], rows, widths=[2.9, 3.2, 3.4, 2.8, 3.4, 2.4], font=7)


def scenario_rows(frs):
    rows = []
    for f in frs:
        r = F.RBI[f["requirement_id"]]
        ex = r.get("existing_test_evidence")
        ex = ex if ex and not str(ex).startswith("NOT_") else "Sin prueba existente identificada"
        names = "; ".join(f"{ac_id(f['requirement_id'], n)} {a[0]}" for n, a in enumerate(f["acceptance"], 1))
        rows.append([f["requirement_id"], F.ucfirst(f["operation"]), names, ex])
    return rows


def rule_index(frs):
    idx = collections.defaultdict(list)
    for f in frs:
        for k, v in f["linked"].items():
            idx[k].append(f["requirement_id"])
    return idx


def rules_section(doc, reqs, idx, group_key="capability"):
    groups = collections.OrderedDict()
    for r in sorted(reqs, key=lambda x: (x.get(group_key) or "", x["requirement_id"])):
        groups.setdefault(r.get(group_key) or "Sin capacidad", []).append(r)
    for g, lst in groups.items():
        rows = []
        for r in lst:
            t = F.rule_text(r)
            if not t:
                continue
            rows.append([r["requirement_id"], t, ", ".join(sorted(set(idx.get(r["requirement_id"], [])))[:8]) or "Lógica común (sin operación directa)", ", ".join(r["evidence_ids"][:2])])
        if rows:
            doc.h2(f"{g} ({len(rows)} reglas)")
            doc.table(["ID", "Regla de negocio", "Se aplica en", "Evidencia"], rows, widths=[3, 9.4, 3, 1.6], font=7.5)


def field_section(doc, frs, val_reqs, idx):
    for f in frs:
        if not f["inputs"] or f["kind"] in ("query", "report"):
            continue
        doc.p(f"{f['requirement_id']} — {F.ucfirst(f['operation'])}", bold=True)
        doc.table(["Dato", "Descripción", "Regla de validación"], [[n, F.ident_es(n), r] for n, r in f["inputs"]], widths=[4, 5.5, 7.5], font=7.5)
    rest = [r for r in val_reqs if r["requirement_id"] not in idx]
    if rest:
        doc.p(f"Otras validaciones de datos ({len(rest)}) en lógica compartida o de soporte:", bold=True)
        rows = []
        for r in rest:
            n, t = F.val_text(r)
            rows.append([r["requirement_id"], F.ident_es(n) if n else "", t, F.ctx_of(r.get("component")) or (r.get("component") or "")])
        doc.table(["ID", "Dato", "Regla de validación", "Contexto"], rows, widths=[3, 4, 6.5, 3.5], font=7)


RESPONSE_STATES = [
    ("RS-01", "Correcto", "La operación se aplica y se devuelve el identificador y los cambios (o los datos consultados).", "200 OK", "—"),
    ("RS-02", "Pendiente de aprobación", "Maker-checker activo: la operación queda registrada y no se aplica hasta su aprobación por otro usuario.", "200 OK (comando pendiente)", "—"),
    ("RS-03", "Rechazo por datos de entrada", "Datos obligatorios ausentes o con formato/valor no permitido; se devuelve la lista de errores por campo.", "400 Bad Request",
     "PlatformApiDataValidationExceptionMapper, InvalidJsonExceptionMapper, UnsupportedParameterExceptionMapper"),
    ("RS-04", "Rechazo por regla de negocio", "La operación incumple una regla de dominio o de integridad; se devuelve el código y mensaje de la regla.", "403 Forbidden",
     "PlatformDomainRuleExceptionMapper, PlatformDataIntegrityExceptionMapper"),
    ("RS-05", "No encontrado", "El elemento indicado no existe.", "404 Not Found", "PlatformResourceNotFoundExceptionMapper"),
    ("RS-06", "Acceso denegado", "Usuario no autenticado, tenant no válido o sin el permiso requerido.", "401 Unauthorized / 403 Forbidden",
     "UnAuthenticatedUserExceptionMapper, InvalidTenantIdentifierExceptionMapper, NoAuthorizationExceptionMapper, AccessDeniedExceptionMapper"),
    ("RS-07", "Conflicto de concurrencia", "El elemento fue modificado o está bloqueado por otro proceso (p. ej. COB).", "409 Conflict",
     "OptimisticLockExceptionMapper, ConcurrencyFailureExceptionMapper, LoanIdsHardLockedExceptionMapper"),
    ("RS-08", "Error técnico", "Error no controlado o servicio no disponible; no se guardan cambios.", "500 / 503", "DefaultExceptionMapper, PlatformServiceUnavailableExceptionMapper"),
]
