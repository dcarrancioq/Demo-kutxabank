"""SDD funcional/técnico/integración (.docx) por dominio, contratos PROPOSED, ADRs, README, cobertura y quality gate TO-BE."""
import collections, zipfile
from docx import Document
from docx.shared import Pt
from common import *
from tobe_model import DOMAINS, APP_DOMAIN

from docstyle import new_doc, grid, kv, box, label, bullets
from render_asis import _user_how, _sys_how, _screen_user, _screen_system, _code_how

def tbl(d, h, rows):
    grid(d, h, rows)

def newdoc(title, dom):
    return new_doc(title, f"Estado: PROPOSED. Dominio {dom[0]} — {dom[2]} ({dom[3]}). Inspiración BIAN: {', '.join(dom[4])}. Derivado de {REPO_URL} commit {COMMIT}. Fecha {TODAY}. Stack y plataforma destino no especificados: no se asume tecnología.")

def behaviour(asis_ids, FS, app_of):
    us, ss, sc, cd = [], [], [], []
    for rid in asis_ids:
        fs = FS.get(app_of.get(rid, ""))
        if not fs: continue
        L = fs["links"].get(rid, {}); st = {x["id"]: x for x in fs["bpmn"]["steps"]}; scr = {x["req"]: x for x in fs["screens"]}
        code = {x["req"]: x for x in fs["code"]}; scs = {x["id"]: x for x in fs["sdd"]["scenarios"]}
        us += [_user_how(st[x]) for x in L.get("user_steps", [])] + [_screen_user(scr[x]) for x in L.get("screens", [])]
        ss += [_sys_how(st[x]) for x in L.get("system_steps", [])]
        for x in L.get("screens", []): ss += _screen_system(scr[x])
        if rid in scr: us.append(_screen_user(scr[rid])); ss += _screen_system(scr[rid])
        cd += [code[x] for x in L.get("code", [])] + ([code[rid]] if rid in code else [])
        sc += [scs[x] for x in L.get("scenarios", [])]
    return list(dict.fromkeys(us)), list(dict.fromkeys(ss)), sc, cd

CONTRACTS = {
 "DOM-003": ("openapi", "cuentas-saldos.yaml", "GET /accounts/{iban}/balance", "esb-orquestacion-soa/wsdl/CoreAccountService.wsdl (operación GetBalance: iban → availableBalance)",
  "openapi: 3.0.3\ninfo: {title: Cuentas y saldos (PROPOSED), version: 0.1.0, description: 'Derivado de CoreAccountService.GetBalance (WSDL). PROPOSED.'}\npaths:\n  /accounts/{iban}/balance:\n    get:\n      operationId: getBalance\n      parameters: [{name: iban, in: path, required: true, schema: {type: string, maxLength: 24}}]\n      responses:\n        '200': {description: Saldo disponible, content: {application/json: {schema: {type: object, required: [iban, availableBalance], properties: {iban: {type: string}, availableBalance: {type: number}, currency: {type: string, default: EUR}}}}}}\n"),
 "DOM-001": ("openapi", "posicion-global.yaml", "GET /posicion-global", "bff-canales-digitales PosicionGlobalController.getPosicionGlobal (X-Customer-Id → cuentas, hipotecas, tarjetas, inversionYPrevision)",
  "openapi: 3.0.3\ninfo: {title: Posición global (PROPOSED), version: 0.1.0}\npaths:\n  /posicion-global:\n    get:\n      operationId: getPosicionGlobal\n      parameters: [{name: X-Customer-Id, in: header, required: true, schema: {type: string}}]\n      responses:\n        '200': {description: Posición consolidada, content: {application/json: {schema: {type: object, properties: {customerId: {type: string}, cuentas: {}, hipotecas: {}, tarjetas: {}, inversionYPrevision: {}}}}}}\n"),
 "DOM-005": ("openapi", "pagos.yaml", "POST /p2p-instant, POST /pisp/payments", "PosicionGlobalController.sendP2P, mobileApi.sendP2P {phone, amount, concept}, portal-open-banking-psd2 PISP (202 RCVD)",
  "openapi: 3.0.3\ninfo: {title: Pagos (PROPOSED), version: 0.1.0}\npaths:\n  /p2p-instant:\n    post:\n      operationId: sendP2P\n      requestBody: {required: true, content: {application/json: {schema: {type: object, required: [phone, amount], properties: {phone: {type: string}, amount: {type: number}, concept: {type: string}}}}}}\n      responses: {'200': {description: Resultado del pago}}\n  /pisp/payments:\n    post:\n      operationId: initiatePayment\n      responses: {'202': {description: 'Aceptado (status RCVD)'}}\n"),
 "DOM-002": ("openapi", "onboarding.yaml", "POST /onboarding/start", "api-gateway-config/openapi/gateway-catalog.yaml + onboarding-digital-kyc runOnboarding(dni, fullName)",
  "openapi: 3.0.3\ninfo: {title: Onboarding (PROPOSED), version: 0.1.0}\npaths:\n  /onboarding/start:\n    post:\n      operationId: startOnboarding\n      requestBody: {required: true, content: {application/json: {schema: {type: object, required: [dni, fullName], properties: {dni: {type: string}, fullName: {type: string}}}}}}\n      responses: {'200': {description: 'status CREATED'}}\n"),
 "DOM-004": ("openapi", "financiacion-pos.yaml", "POST /pos-financing/simulate", "ConsumoPosController.simulatePosLoan(merchantId, amount, months)",
  "openapi: 3.0.3\ninfo: {title: Financiación al consumo (PROPOSED), version: 0.1.0}\npaths:\n  /pos-financing/simulate:\n    post:\n      operationId: simulatePosLoan\n      requestBody: {required: true, content: {application/json: {schema: {type: object, required: [merchantId, amount, months], properties: {merchantId: {type: string}, amount: {type: number}, months: {type: integer}}}}}}\n      responses: {'200': {description: Simulación}}\n"),
 "DOM-009": ("asyncapi", "alertas-riesgo.yaml", "evento alertas AML", "event-streaming-platform/topics/topics-registry.yaml bank.risk.alerts.aml.v1 (productor antifraude-aml-engine)",
  "asyncapi: 2.6.0\ninfo: {title: Alertas de riesgo AML (PROPOSED), version: 0.1.0}\nchannels:\n  risk.alerts.aml:\n    description: 'Equivalente funcional de bank.risk.alerts.aml.v1. Esquema de payload UNKNOWN en el AS-IS (solo screen_sanctions devuelve match).'\n    publish: {message: {payload: {type: object, properties: {match: {type: boolean}}}}}\n"),
}

def main():
    T = rjsonl(TOBE / "requirements-master.jsonl"); M = list(__import__("csv").DictReader(open(TOBE / "as-is-to-to-be-traceability.csv", encoding="utf-8")))
    tifs = rjson(TOBE / "integration-master.json"); own = list(__import__("csv").DictReader(open(TOBE / "data-ownership-matrix.csv", encoding="utf-8")))
    FS = rjson(GEN / "_work/functional_spec.json"); app_of = {r["id"]: r["app_id"] for r in rjsonl(ASIS / "requirements-master.jsonl")}
    for dom in DOMAINS:
        did = dom[0]; fo = TOBE / f"{did}-{dom[1]}"; R = [t for t in T if t["domain"] == did]; I = [x for x in tifs if did in (x["source_domain"], x["target_domain"])]
        apps = sorted(a for a, x in APP_DOMAIN.items() if x == did); disp = collections.Counter(t["disposition"] for t in R)
        d = newdoc(f"SDD funcional — {did} {dom[2]}", dom)
        FR = [t for t in R if t["kind"] == "FR"]
        d.add_heading("1. Propósito y narrativa de negocio", 1); d.add_paragraph(dom[5]); d.add_paragraph(f"Aplicaciones AS-IS absorbidas: {', '.join(apps)}. Requisitos: {len(R)} ({dict(disp)}).")
        d.add_paragraph("Cada requisito hereda el comportamiento AS-IS documentado (qué hace el usuario y qué hace el sistema) de los requisitos de origen; el comportamiento heredado es la referencia de equivalencia funcional, no un diseño TO-BE cerrado.")
        d.add_heading("2. Actores", 1)
        acts = collections.OrderedDict()
        for aid in apps:
            for x in FS.get(aid, {}).get("actors", []):
                if x["kind"] != "Sistema consumidor": acts.setdefault(x["actor"], [x["kind"], set(), x["need"]])[1].add(aid)
        grid(d, ["Actor", "Tipo", "Aplicaciones AS-IS", "Necesidad / participación heredada"], [[k, v[0], ", ".join(sorted(v[1])), v[2] or "UNKNOWN"] for k, v in acts.items()], [2200, 1200, 2000, 4680]) if acts else d.add_paragraph("Sin actores documentados en el AS-IS (UNKNOWN).")
        d.add_heading("3. Alcance", 1)
        d.add_heading("Dentro de alcance", 2); bullets(d, sorted({t["statement"].split(":", 1)[-1].split(". ")[0].strip()[:160] for t in FR if t["disposition"] != "RETIRE_CANDIDATE"})[:60])
        d.add_heading("Fuera de alcance", 2); bullets(d, [f"{t['id']}: {t['statement'][:200]} (RETIRE_CANDIDATE)" for t in R if t["disposition"] == "RETIRE_CANDIDATE"] + ["Stack, plataforma y despliegue: no especificados."])
        d.add_heading("4. Modelo conceptual", 1)
        ents = [o for o in own if o["owner_domain"] == did]
        grid(d, ["Entidad", "Aplicación AS-IS", "Regla de ownership"], [[o["entity"], o["asis_application"], o["rule"]] for o in ents]) if ents else d.add_paragraph("Sin entidades con ownership asignado (UNKNOWN).")
        for aid in apps:
            for e in FS.get(aid, {}).get("sdd", {}).get("entities", []): label(d, f"{e['entity']} ({aid}, documental):", ", ".join(e["attributes"]))
        d.add_heading("5. Requisitos funcionales", 1)
        d.add_heading("5.1 Catálogo", 2)
        grid(d, ["ID", "Disposición", "Rol", "Enunciado", "Hereda de", "Readiness"], [[t["id"], t["disposition"], t["role"], t["statement"], ", ".join(t["inherited_from"]), t["readiness"]] for t in FR], [1500, 1500, 800, 4200, 1300, 780])
        d.add_heading("5.2 Especificación detallada", 2)
        allsc = []
        for t in FR:
            us, ss, sc, cd = behaviour(t["inherited_from"], FS, app_of); allsc += [(t["id"], x) for x in sc]
            d.add_heading(f"{t['id']} [{t['disposition']}] ({t['role']})", 3)
            kv(d, [["Enunciado", t["statement"]], ["Qué puede hacer el usuario y cómo (AS-IS)", "\n".join(f"• {x}" for x in us) or "Sin interacción de usuario documentada: comportamiento de sistema."],
                   ["Qué hace el sistema y cómo (AS-IS)", "\n".join(f"{i}. {x}" for i, x in enumerate(ss, 1)) or "No detallado en el AS-IS (UNKNOWN)."],
                   ["Implementación AS-IS relacionada", "\n".join("• " + _code_how(c) for c in cd) or "No localizada en código propio."],
                   ["Reglas", " | ".join(x for x in t["business_rules"] if x)], ["Criterios de aceptación", "\n".join([f"{x['id']} — {x['title']}" for x in sc] + t["acceptance_criteria"])],
                   ["Hereda de", ", ".join(t["inherited_from"])], ["Evidencias", ", ".join(t["evidence_ids"][:6])], ["Readiness", t["readiness"]]])
        d.add_heading("6. Reglas de negocio", 1)
        rr = [[t["id"], x] for t in R for x in t["business_rules"] if x]
        grid(d, ["Requisito", "Regla"], rr, [1800, 8280]) if rr else d.add_paragraph("Sin reglas heredadas.")
        d.add_heading("7. Criterios de aceptación heredados", 1)
        seen = set()
        for tid, x in allsc:
            if x["id"] in seen: continue
            seen.add(x["id"]); d.add_heading(f"{x['id']} — {x['title']}", 3); box(d, [f"{k} {v}" for k, v in x["steps"]]); d.add_paragraph(f"Verifica: {tid}")
        if not seen: d.add_paragraph("Sin escenarios documentales heredados.")
        d.add_heading("8. Requisitos retirables", 1); [d.add_paragraph(f"{t['id']}: {t['statement'][:300]}", style="List Bullet") for t in R if t["disposition"] == "RETIRE_CANDIDATE"]
        d.save(fo / f"SDD-Funcional-{did}.docx")
        d = newdoc(f"SDD técnico — {did} {dom[2]}", dom)
        d.add_heading("1. Requisitos técnicos y de remediación", 1)
        tbl(d, ["ID", "Disposición", "Enunciado", "Criterios", "Origen"], [[t["id"], t["disposition"], t["statement"], "\n".join(t["acceptance_criteria"]), ", ".join(t["inherited_from"]) or t.get("origin_finding", "")] for t in R if t["kind"] == "TR"])
        d.add_heading("2. Datos y ownership", 1); tbl(d, ["Entidad", "Aplicación AS-IS", "Regla"], [[o["entity"], o["asis_application"], o["rule"]] for o in own if o["owner_domain"] == did])
        d.add_heading("3. Restricciones de diseño", 1)
        for x in ["Tecnología, plataforma y estilo de despliegue: no especificados (ver open-questions.md).", "Autoridad única de escritura por entidad propietaria.", "Equivalencia funcional verificable con pruebas de caracterización derivadas del AS-IS.", "Corrección obligatoria de todos los findings CRITICAL/HIGH heredados."]:
            d.add_paragraph(x, style="List Bullet")
        d.save(fo / f"SDD-Tecnico-{did}.docx")
        d = newdoc(f"Especificación de integración — {did} {dom[2]}", dom)
        tbl(d, ["TIF", "Origen", "Destino", "Estilo", "Protocolos AS-IS", "Integraciones AS-IS"], [[x["id"], x["source_domain"], x["target_domain"], x["interaction_style"], ", ".join(x["asis_protocols"]), ", ".join(x["asis_integrations"][:10])] for x in I])
        if did in CONTRACTS:
            k, fn, op, ev, body = CONTRACTS[did]; (fo / "contracts").mkdir(exist_ok=True); (fo / "contracts" / fn).write_text("# PROPOSED — derivado de evidencia: " + ev + "\n" + body, encoding="utf-8")
            d.add_paragraph(f"Contrato PROPOSED ({k}): contracts/{fn} — {op}. Evidencia: {ev}.")
        else:
            d.add_paragraph("Sin contrato machine-readable: la evidencia AS-IS no define payloads suficientes (UNKNOWN).")
        d.save(fo / f"Especificacion-Integracion-{did}.docx")
        (fo / "decisions.md").write_text(f"# Decisiones — {did} {dom[2]}\n\n- **{did}-ADR-01 (PROPOSED)**: el dominio agrupa {', '.join(apps)} por cohesión de capacidad ({', '.join(dom[4])}).\n- **{did}-ADR-02 (PROPOSED)**: los requisitos `PRESERVE_PENDING_VALIDATION` (documentales) no se implementan sin validación de negocio.\n- **{did}-ADR-03 (PROPOSED)**: los findings CRITICAL/HIGH heredados se convierten en requisitos técnicos bloqueantes.\n", encoding="utf-8")
        (fo / "open-questions.md").write_text(f"# Preguntas abiertas — {did}\n\n- Stack y plataforma destino (no especificados).\n- Validación de {disp.get('PRESERVE_PENDING_VALIDATION',0)} requisitos documentales sin implementación en código propio.\n- Papel real de los componentes upstream de: {', '.join(apps)}.\n- Volumetría, SLA y ventanas operativas: UNKNOWN en el AS-IS.\n", encoding="utf-8")
        (fo / "README.md").write_text(f"# {did} — {dom[2]} (PROPOSED)\n\n{dom[5]}\n\n- Tipo: {dom[3]} · BIAN: {', '.join(dom[4])}\n- Aplicaciones AS-IS: {', '.join(apps)}\n- Requisitos: {len(R)} · disposiciones: {dict(disp)}\n- Integraciones TO-BE: {len(I)}\n\nDocumentos: `SDD-Funcional-{did}.docx`, `SDD-Tecnico-{did}.docx`, `Especificacion-Integracion-{did}.docx`, `requirements.jsonl`, `technical-requirements.jsonl`, `inherited-requirements.csv`, `traceability.csv`, `integrations.json`, `data-model.csv`, `ownership.csv`, `decisions.md`, `open-questions.md`" + (", `contracts/`" if did in CONTRACTS else "") + "\n", encoding="utf-8")
    # globales
    (TOBE / "bian-reference.md").write_text("# Referencia BIAN utilizada\n\nNo se ha tenido acceso a la documentación oficial de BIAN en esta ejecución. Los nombres de Service Domain citados proceden del conocimiento público del BIAN Service Landscape y deben validarse contra la versión oficial antes de su uso normativo. Los dominios propuestos **no** replican 1:1 los Service Domains: agrupan capacidades por cohesión funcional observada en el AS-IS.\n\n| Dominio | Tipo | Service Domains de inspiración |\n|---|---|---|\n" + "\n".join(f"| {d[0]} {d[2]} | {d[3]} | {', '.join(d[4])} |" for d in DOMAINS) + "\n", encoding="utf-8")
    (TOBE / "architecture-decisions.md").write_text("# Decisiones de arquitectura (PROPOSED)\n\n- **ADR-001**: arquitectura orientada a dominios con 10 dominios de negocio, 3 habilitadores y 1 de soporte (ver domain-inventory.csv).\n- **ADR-002**: mapping a nivel de requisito individual, many-to-many (as-is-to-to-be-traceability.csv); una aplicación puede repartirse entre varios dominios.\n- **ADR-003**: el BFF y los canales no contienen lógica de producto; la posición global se compone desde DOM-003/004/006/007.\n- **ADR-004**: el gateway, ESB, eventos y MFT se tratan como capacidades de plataforma (DOM-013) sin fijar tecnología.\n- **ADR-005**: autoridad única de escritura por entidad (data-ownership-matrix.csv); el core (DOM-003) mantiene la autoridad de saldo durante la transición.\n- **ADR-006**: el código muerto y las rutas deshabilitadas se clasifican RETIRE_CANDIDATE y no se migran sin confirmación.\n- **ADR-007**: los findings CRITICAL/HIGH se convierten en requisitos técnicos obligatorios del dominio receptor.\n- **ADR-008**: no se asume stack, plataforma ni proveedor cloud (parámetros del usuario no especificados).\n", encoding="utf-8")
    disp = collections.Counter(m["disposition"] for m in M); total = len(M); acc = sum(1 for m in M if m["tobe_requirements"] or m["disposition"] == "CONTEXT")
    pres = sum(1 for m in M if m["disposition"] in ("PRESERVE", "TRANSFORM", "PLATFORM_CAPABILITY")); ready = sum(t["readiness"] == "READY" for t in T)
    zipok = all("word/document.xml" in zipfile.ZipFile(p).namelist() for p in TOBE.rglob("*.docx"))
    cov = {"generated": TODAY, "asis_requirements": total, "coverage_accounted_for": f"{acc}/{total}", "dispositions": dict(disp),
           "functional_preservation_coverage": f"{pres}/{total - disp.get('CONTEXT',0) - disp.get('RETIRE_CANDIDATE',0)} requisitos confirmados en código con destino (el resto son documentales pendientes de validación)",
           "implementation_readiness": f"{ready}/{len(T)} requisitos TO-BE READY", "tobe_requirements": len(T), "integrations": len(tifs), "domains": len(DOMAINS), "docx_valid": zipok,
           "unique_ids": len({t['id'] for t in T}) == len(T)}
    wjson(TOBE / "modernization-coverage.json", cov)
    status = "PASS_WITH_DOCUMENTED_LIMITATIONS" if acc == total and zipok and cov["unique_ids"] else "FAIL"
    (TOBE / "to-be-quality-gate.md").write_text(f"# Quality gate TO-BE — {status}\n\n| Métrica | Valor |\n|---|---|\n| Coverage accounted for | {cov['coverage_accounted_for']} |\n| Functional preservation coverage | {cov['functional_preservation_coverage']} |\n| Implementation readiness | {cov['implementation_readiness']} |\n| DOCX válidos | {zipok} |\n| IDs únicos | {cov['unique_ids']} |\n\nLimitaciones: {disp.get('PRESERVE_PENDING_VALIDATION',0)} requisitos documentales requieren validación; mapping BIAN provisional (sin documentación oficial); componentes upstream no analizados.\n", encoding="utf-8")
    (TOBE / "README.md").write_text(f"# Dominios TO-BE (PROPOSED) — Demo-kutxabank\n\nPropuesta de arquitectura orientada a dominios inspirada en BIAN, derivada requisito a requisito del AS-IS (`../findings as-is`). Quality gate: **{status}**.\n\n- Dominios: {len(DOMAINS)} · requisitos TO-BE: {len(T)} · integraciones TO-BE: {len(tifs)}\n- Disposiciones de los {total} requisitos AS-IS: {', '.join(f'{k} {v}' for k,v in disp.items())}\n- `to-be-landscape.html` (interactivo con Sankey), `modernization-progress.html`, `domain-inventory.csv`, `domain-mapping.csv`, `as-is-to-to-be-traceability.csv`, `requirements-master.jsonl`, `domain-dependencies.json`, `integration-master.json`, `data-ownership-matrix.csv`, `architecture-decisions.md`, `bian-reference.md`, `unassigned-requirements.csv`, `modernization-coverage.json`, `to-be-quality-gate.md`\n\n| Dominio | Tipo | Aplicaciones AS-IS |\n|---|---|---|\n" + "\n".join(f"| [{d[0]} {d[2]}]({d[0]}-{d[1]}/README.md) | {d[3]} | {', '.join(sorted(a for a, x in APP_DOMAIN.items() if x == d[0]))} |" for d in DOMAINS) + "\n", encoding="utf-8")
    print(status, cov)

if __name__ == "__main__":
    main()
