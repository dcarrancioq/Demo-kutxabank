"""Fase 4-5: requisitos atómicos (código + documentación), findings, entidades, jobs, pantallas y checklist Anexo A."""
import re, html as H, collections
from common import *

CAP = {"banca-online-web": "Canal digital web", "banca-movil-app": "Canal móvil", "oficinas-terminal-financiero": "Red de oficinas",
 "contact-center-ivr-bots": "Contact center / IVR / bots", "red-cajeros-atm-tpv": "Cajeros y TPV", "portal-open-banking-psd2": "Open Banking PSD2",
 "crm-comercial-360": "CRM / visión 360", "onboarding-digital-kyc": "Onboarding y KYC", "originacion-hipotecas-bpm": "Originación de préstamos hipotecarios",
 "orquestacion-bpm-reglas": "Motor de reglas y BPM", "gestion-documental-ecm": "Gestión documental", "api-gateway-config": "API Management",
 "bff-canales-digitales": "Orquestación de canales (BFF)", "esb-orquestacion-soa": "Integración SOA / ESB", "event-streaming-platform": "Event streaming / CDC",
 "transferencia-ficheros-mft": "Transferencia de ficheros", "core-bancario-cobol": "Cuentas, depósitos y saldos (core)", "gestion-hipotecaria-core": "Servicing hipotecario",
 "financiacion-consumo-pos": "Financiación al consumo", "banca-empresas-instituciones": "Financiación empresas / confirming / factoring",
 "banca-privada-patrimonios": "Banca privada y asesoramiento", "bancaseguros-vida-novida": "Bancaseguros", "gestion-activos-pensiones-seguros": "Gestión de activos y valoración",
 "planes-pensiones-prevision": "Planes de pensiones", "tarjetas-medios-pago": "Tarjetas y medios de pago", "hub-pagos-iso20022": "Pagos ISO 20022 / SEPA",
 "tesoreria-mercados-adapter": "Tesorería y mercados", "custodia-valores-broker": "Custodia y liquidación de valores", "comercio-exterior-avales": "Comercio exterior y avales",
 "antifraude-aml-engine": "Antifraude y PBC-FT", "motor-riesgos-scoring": "Riesgo de crédito / scoring", "recobros-morosidad-adjudicados": "Recobro y morosidad",
 "contabilidad-erp-connector": "Contabilidad general", "reporting-regulatorio-batch": "Reporting regulatorio", "corporativo-rrhh-compras-legal": "Sistemas corporativos (RRHH/compras/legal)",
 "plataforma-datos-lakehouse": "Plataforma de datos", "data-warehouse-corporativo": "Data warehouse", "mdm-dato-maestro-cliente": "Dato maestro de cliente",
 "bi-cuadros-mando-analitica": "BI y cuadros de mando", "plataforma-ml-genai-gobierno": "ML / GenAI", "iam-autenticacion-sca": "Identidad y SCA",
 "criptografia-hsm-claves": "Criptografía y HSM", "ciberseguridad-siem-soc": "SIEM / SOC", "gobierno-seguridad-resiliencia": "Gobierno de seguridad y resiliencia",
 "infra-observabilidad-iac": "Infraestructura y observabilidad", "devsecops-entrega-continua": "CI/CD y DevSecOps"}

# Hallazgos curados: (regex sobre línea, categoría, severidad, título, impacto, recomendación)
FIND = [
 (r"origins: \[\"\*\"\]", "SEC", "HIGH", "CORS comodín con credenciales", "Cualquier origen puede invocar APIs con credenciales del usuario (CSRF/robo de datos).", "Restringir orígenes a dominios del banco y revisar credentials:true."),
 (r"ssl_verify: false", "SEC", "HIGH", "Introspección OIDC sin verificación TLS", "Permite MITM en la validación de tokens entre gateway e IAM.", "Habilitar ssl_verify y TLS en el endpoint de introspección."),
 (r"exposed-debug-endpoint|/debug/bff-status", "SEC", "HIGH", "Endpoint de diagnóstico expuesto en el gateway", "Exposición de URLs internas y superficie de ataque sin autenticación.", "Eliminar la ruta pública o protegerla con autenticación y red interna."),
 (r"internal/debug\"\)", "SEC", "HIGH", "Endpoint debug sin autorización en BFF", "Expone URLs de upstreams internos.", "Eliminar el endpoint o protegerlo; no exponer configuración."),
 (r"public_access\s*=\s*true", "SEC", "CRITICAL", "Bucket de landing del lakehouse con acceso público", "Posible exposición de datos bancarios en bruto.", "Bloquear acceso público y aplicar políticas de mínimo privilegio."),
 (r"encryption_at_rest\s*=\s*false", "SEC", "HIGH", "Bucket sin cifrado en reposo", "Datos sensibles sin cifrado (RGPD/DORA).", "Habilitar cifrado en reposo con claves gestionadas."),
 (r"TLS_PINNING_ENABLED = false", "SEC", "HIGH", "Certificate pinning deshabilitado en app móvil", "Facilita MITM sobre tráfico bancario móvil.", "Habilitar pinning en builds de producción."),
 (r"localStorage", "SEC", "HIGH", "Token de sesión en localStorage", "Robo de token mediante XSS.", "Usar cookies HttpOnly/SameSite o almacenamiento en memoria."),
 (r"dangerouslySetInnerHTML|XSS", "SEC", "HIGH", "Inyección de HTML sin sanitizar (XSS)", "Ejecución de script en el navegador del cliente.", "Sanitizar o evitar inyección de HTML."),
 (r"commons-collections</artifactId><version>3\.2\.1", "DEP", "HIGH", "commons-collections 3.2.1 empaquetada", "Versión afectada por deserialización insegura conocida (CVE-2015-7501, corregida en 3.2.2); requiere confirmar con escáner SCA.", "Actualizar o eliminar la dependencia; ejecutar SCA."),
 (r"createHash\(\"md5\"\)", "SEC", "HIGH", "Hash MD5 sin salt para contraseñas migradas", "Contraseñas recuperables por fuerza bruta/rainbow tables.", "Migrar a algoritmo adaptativo (bcrypt/argon2/PBKDF2) con salt."),
 (r"DEMO_SIGNING_SECRET =", "SEC", "CRITICAL", "Secreto de firma JWT estático en código", "Falsificación de tokens si se usa en ejecución.", "Mover a gestor de secretos/HSM y rotar."),
 (r"Math\.random\(\)", "SEC", "HIGH", "OTP generado con PRNG no criptográfico", "OTP predecible.", "Usar generador criptográfico (crypto.randomInt)."),
 (r"otpPreview", "SEC", "HIGH", "OTP devuelto en la respuesta del reto SCA", "El factor de posesión se expone al llamador.", "No devolver el OTP; enviarlo por canal fuera de banda."),
 (r"eval\(", "SEC", "CRITICAL", "Uso de eval() sobre reglas externas", "Ejecución de código arbitrario en el motor antifraude.", "Sustituir por motor de reglas/DSL seguro."),
 (r"executeQuery\(\"SELECT .*\+", "SEC", "CRITICAL", "SQL Injection por concatenación", "Lectura/alteración de la caché local de clientes.", "Usar PreparedStatement con parámetros."),
 (r"Paths\.get\(BASE_VAULT", "SEC", "HIGH", "Path traversal en resolución de documentos ECM", "Acceso a ficheros fuera de la bóveda documental.", "Normalizar y validar la ruta resultante contra la base."),
 (r"strcpy\(", "SEC", "CRITICAL", "strcpy sin control de longitud en switch ISO 8583", "Desbordamiento de buffer en componente Tier 0.", "Usar copia acotada y validar longitud del PAN."),
 (r"PAN=%s", "SEC", "CRITICAL", "PAN impreso sin enmascarar", "Incumplimiento PCI-DSS (exposición de datos de tarjeta en logs).", "Enmascarar PAN (primeros 6/últimos 4) o no registrarlo."),
 (r"console\.log\(\"Onboarding iniciado para DNI", "SEC", "HIGH", "PII (DNI y nombre) en logs", "Exposición de datos personales (RGPD).", "Eliminar o seudonimizar la PII en logs."),
 (r"print\(f\"IVR_CALL", "SEC", "MEDIUM", "Registro de llamadas IVR con identificador de cliente", "Posible PII/OTP en trazas (según comentario del código).", "Revisar política de logging y enmascarar."),
 (r"SKIP_EIDAS_VALIDATION = true", "SEC", "CRITICAL", "Validación de certificado eIDAS deshabilitada por defecto", "TPP no verificados pueden acceder a APIs PSD2.", "Activar validación eIDAS/QWAC en todos los entornos productivos."),
 (r"sast_fail_on_critical: false", "SEC", "HIGH", "Quality gate SAST no bloqueante", "Vulnerabilidades críticas pueden llegar a producción.", "Hacer bloqueante el gate para severidad crítica."),
 (r"strict_host_key_checking: false", "SEC", "HIGH", "SFTP externo sin verificación de host key", "MITM en el envío de estados regulatorios al supervisor.", "Habilitar verificación de host key."),
 (r"WS-LEGACY-DES-KEY", "SEC", "HIGH", "Clave DES embebida en programa COBOL", "Criptografía obsoleta y clave en código.", "Eliminar la clave del código; usar HSM y algoritmos vigentes."),
 (r"legacy-web-v1-deprecated", "INT", "MEDIUM", "Ruta v1 heredada aún publicada en el gateway", "Superficie de ataque y deuda de versionado.", "Planificar retirada tras verificar consumidores."),
 (r"bank\.channels\.push-alerts\.v1", "INT", "LOW", "Tópico desplegado no documentado", "Desfase documentación/código.", "Actualizar la documentación de arquitectura."),
 (r"RT-LEGACY-PASSBOOK-RETIRED", "INT", "LOW", "Ruta ESB de libretas deshabilitada pero documentada como activa", "Desfase documentación/configuración.", "Retirar la ruta y actualizar la documentación."),
]

def clean(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

def doc_requirements(app):
    out = []
    sdd = ROOT / "docs-arquitectura-funcional/sdd"
    cands = [p for p in sdd.glob("*") if p.suffix == ".html" and (p.name == f"{app}-sdd.html" or p.name.startswith(f"SDD-{app}"))]
    for p in sorted(cands):
        rel = str(p.relative_to(ROOT)); t = p.read_text(encoding="utf-8")
        lines = t.splitlines()
        def lineno(needle):
            for i, l in enumerate(lines, 1):
                if needle in l: return i
            return None
        for tb in re.findall(r"<table.*?</table>", t, re.S):
            rows = re.findall(r"<tr.*?</tr>", tb, re.S)
            if not rows: continue
            hdr = [clean(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", rows[0], re.S)]
            for r in rows[1:]:
                cells = [clean(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
                if not cells: continue
                m = re.match(r"(RF|RN|RNF)-\d+", cells[0])
                if not m: continue
                kind = {"RF": "FR", "RN": "BR", "RNF": "NFR"}[m.group(1)]
                out.append({"doc_id": cells[0], "type": kind, "fields": dict(zip(hdr, cells)), "path": rel, "line": lineno(m.group(0))})
        for sc in re.findall(r"(?:Scenario|Escenario)\s*:?\s*(.*?)(?=(?:Scenario|Escenario)\s*:|</section>|$)", clean(t)):
            if len(sc) > 20:
                out.append({"doc_id": "GHERKIN", "type": "ACC", "fields": {"Escenario": sc[:600]}, "path": rel, "line": lineno("Scenario") or lineno("Escenario")})
    return out

def block(lines, i):
    """Cuerpo literal de la construcción que empieza en la línea i (1-based)."""
    body, ind = [lines[i - 1]], len(lines[i - 1]) - len(lines[i - 1].lstrip())
    for l in lines[i:i + 14]:
        if l.strip() == "" and body and body[-1].strip() == "": break
        if l.strip() and (len(l) - len(l.lstrip())) <= ind and not l.strip().startswith(("}", ")", "end", "return")) and len(body) > 1: break
        body.append(l)
        if l.strip() in ("}", "end") and (len(l) - len(l.lstrip())) <= ind: break
    return "\n".join(x.rstrip() for x in body).strip()

def main():
    apps = rjson(GEN / "_work/apps.json"); evid = rjson(GEN / "_work/evidence.json"); ints = rjson(GEN / "_work/integrations.json")
    files = [f for f in rjson(GEN / "_work/files.json") if f["kind"] == "custom"]
    upstream = rjson(GEN / "_work/upstream.json")
    ev_by = collections.defaultdict(list)
    for e in evid: ev_by[(e["path"], e["line_start"])].append(e["id"])
    allreq, allfnd, entities, jobs, screens = [], [], [], [], []
    for a in apps:
        aid, fo = a["id"], a["folder"]; seq = collections.Counter(); fseq = collections.Counter()
        def R(rtype, title, desc, path, line, end=None, **kw):
            seq[rtype] += 1
            rid = f"{aid}-{rtype}-{seq[rtype]:06d}"
            evids = [x for l in range(line or 0, (end or line or 0) + 1) for x in ev_by.get((path, l), [])] if line else []
            if not evids:
                nid = f"EVD-{len(evid) + 1:06d}"
                snippet = (kw.get("snip") or desc)[:220]
                evid.append({"id": nid, "app_folder": fo, "app_id": aid, "path": path, "line_start": line, "line_end": end or line,
                             "type": "DOCUMENTATION_SDD" if kw.get("esrc") == "DOCUMENTATION_SDD" else "CODE_BLOCK", "snippet": snippet,
                             "permalink": permalink(path, line, end), "status": "CONFIRMED", "refs": []})
                ev_by[(path, line)].append(nid); evids = [nid]
            r = {"id": rid, "app_id": aid, "application": fo, "type": rtype, "title": title, "description": desc,
                 "module": os.path.dirname(path.split("/", 1)[1]) if "/" in path.split("/", 1)[-1] else path.split("/", 1)[-1],
                 "capability": CAP.get(fo, "UNKNOWN"), "actors": kw.get("actors", "UNKNOWN"), "trigger": kw.get("trigger", "UNKNOWN"),
                 "preconditions": kw.get("pre", "No observadas en la evidencia"), "inputs": kw.get("inputs", "UNKNOWN"),
                 "processing_logic": kw.get("logic", "UNKNOWN"), "business_rules": kw.get("rules", []), "data_operations": kw.get("data", "No observadas"),
                 "integrations": kw.get("integrations", []), "outputs": kw.get("outputs", "UNKNOWN"),
                 "error_handling": kw.get("errors", "No se observa gestión de errores en la evidencia (comportamiento ante fallo UNKNOWN)"),
                 "security": kw.get("security", "No se observan controles específicos en la evidencia"), "transaction_boundary": kw.get("trx", "UNKNOWN"),
                 "dependencies": kw.get("deps", []),
                 "acceptance_criteria": kw.get("acc", []), "test_scenarios": kw.get("tests", []),
                 "evidence_ids": evids, "source_refs": [{"path": path, "line_start": line, "line_end": end or line, "permalink": permalink(path, line, end)}],
                 "evidence_source": kw.get("esrc", "CODE"), "status": kw.get("status", "CONFIRMED"), "confidence": kw.get("conf", "HIGH"),
                 "lifecycle": kw.get("life", "ACTIVE"), "gaps": kw.get("gaps", []), "doc_reference": kw.get("docref")}
            allreq.append(r); return r
        def F(cat, sev, title, desc, impact, rec, path, line, conf="HIGH", status="CONFIRMED", reqs=None, val=None):
            fseq[cat] += 1
            allfnd.append({"id": f"{aid}-FND-{cat}-{fseq[cat]:03d}", "app_id": aid, "application": fo, "category": cat, "title": title,
                           "description": desc, "severity": sev, "confidence": conf, "status": status, "impact": impact, "recommendation": rec,
                           "evidence_ids": ev_by.get((path, line), []), "path": path, "line": line, "permalink": permalink(path, line),
                           "related_requirements": reqs or [], "pending_validation": val or "Confirmar en entorno real (el repositorio es sintético)."})
        cfiles = sorted([f for f in files if f["top"] == fo and not f["binary"]], key=lambda f: f["path"])
        for f in cfiles:
            p = f["path"]; lines = (ROOT / p).read_text(encoding="utf-8", errors="replace").splitlines(); ext = f["ext"]
            doc = next((l.strip().strip('"#/* ') for l in lines[:6] if l.strip().startswith(('"""', "#", "//", "/*", "--", "      *")) and len(l.strip()) > 12), None)
            if p.endswith("README.md"):
                R("FR", f"Propósito declarado de {fo}", " ".join(l for l in lines[1:] if l.strip())[:900], p, 2, len(lines), esrc="DOCUMENTATION_README", conf="MEDIUM",
                  status="CONFIRMED", gaps=["Descripción declarativa del README; su implementación se verifica en requisitos de código."])
                continue
            for i, l in enumerate(lines, 1):
                s = l.strip(); low = s.lower()
                dead = bool(re.search(r"C[OÓ]DIGO MUERTO|@Deprecated|enabled false|NUNCA INVOCADO", s, re.I)) or (i > 1 and re.search(r"C[OÓ]DIGO MUERTO|@Deprecated|enabled false", lines[i - 2], re.I))
                # funciones / métodos / reglas
                m = re.match(r"(?:export\s+)?(?:async\s+)?(?:def|function)\s+(\w+)\s*\(([^)]*)\)|(?:public|private|protected)\s+[\w<>\[\], ]+?\s+(\w+)\s*\(([^)]*)\)\s*(?:throws [\w, ]+)?\s*\{|^(?:void|int|char|double)\s+(\w+)\s*\(([^)]*)\)|^rule \"([^\"]+)\"", s)
                if m and not s.startswith("public class"):
                    name = next(g for g in (m.group(1), m.group(3), m.group(5), m.group(7)) if g)
                    params = next((g for g in (m.group(2), m.group(4), m.group(6)) if g is not None), "")
                    body = block(lines, i)
                    endl = i + body.count("\n")
                    is_ui = ext == ".tsx" and name[0].isupper()
                    rtype = "BR" if ext == ".drl" else "UI" if is_ui else "FR"
                    life = "OBSOLETE_CANDIDATE" if dead or "enabled false" in body else "ACTIVE"
                    comment = next((x.strip().lstrip("/#* ").strip() for x in lines[i:i + 3] if x.strip().startswith(("//", "#", "/*", "*"))), None)
                    desc = (f"`{name}` ({p.split('/')[-1]}): " + (comment or doc or "Comportamiento descrito por el código literal") +
                            (". Marcado como código muerto/obsoleto en el propio código." if life != "ACTIVE" else ""))
                    rules = [x.strip() for x in body.splitlines() if not re.match(r"\s*(def |function |export |public |private |void |int |rule )", x) and re.search(r"if |>=|<=|Math\.pow|\?|when|ltv|score|STAGE|sum\(|round\(|\*|/ ", x) and not x.strip().startswith(("//", "#", "*", "/*"))][:6]
                    r = R(rtype, f"{'Pantalla' if is_ui else 'Regla' if rtype=='BR' else 'Función'} {name}", desc, p, i, endl,
                          inputs=params.strip() or "Sin parámetros", logic=body, rules=rules, life=life,
                          outputs=next((x.strip() for x in body.splitlines() if "return" in x), "UNKNOWN"),
                          acc=[f"Dado {params.strip() or 'el contexto'} válido, cuando se invoca `{name}`, entonces el resultado coincide con la lógica literal referenciada."],
                          tests=[f"Prueba de caracterización de `{name}` con valores límite derivados del código."])
                    if rules and rtype == "FR":
                        R("BR", f"Regla de negocio en {name}", f"Reglas/cálculos observados en `{name}`: " + " | ".join(rules), p, i, endl, logic=body, rules=rules, life=life,
                          acc=[f"Dado el cálculo de `{name}`, cuando se evalúan los límites de cada condición, entonces el resultado respeta exactamente las expresiones citadas."])
                    if life != "ACTIVE":
                        F("COD", "LOW", f"Código muerto/obsoleto: {name}", desc, "Mantenimiento innecesario y confusión funcional.", "Confirmar ausencia de llamadas y retirar.", p, i, reqs=[r["id"]])
                # pantallas declaradas / rutas UI
                if re.search(r"<Route path=\"([^\"]+)\" element=\{<(\w+)", s):
                    rp, comp = re.search(r"<Route path=\"([^\"]+)\" element=\{<(\w+)", s).groups()
                    R("UI", f"Ruta de navegación {rp}", f"La ruta `{rp}` muestra el componente `{comp}`.", p, i, actors="Cliente banca online", trigger=f"Navegación a {rp}")
                    screens.append({"app_id": aid, "route": rp, "component": comp, "path": p, "line": i})
                if fo == "banca-privada-patrimonios" and "SCREENS =" in s:
                    for sc in re.findall(r"\"(\w+)\"", s):
                        R("UI", f"Pantalla {sc}", f"Pantalla declarada `{sc}` en la constante SCREENS (sin implementación de UI observable).", p, i, conf="MEDIUM", gaps=["Solo se declara el nombre; no hay componentes."])
                        screens.append({"app_id": aid, "route": None, "component": sc, "path": p, "line": i})
                if ext == ".java" and re.search(r"class \w+Panel", s):
                    screens.append({"app_id": aid, "route": None, "component": re.search(r"class (\w+)", s).group(1), "path": p, "line": i})
                if ext == ".tsx" and re.search(r"export function \w+(Page|Screen)\(", s):
                    screens.append({"app_id": aid, "route": None, "component": re.search(r"function (\w+)", s).group(1), "path": p, "line": i})
                # campos UI
                if ext == ".tsx" and "<input" in s:
                    ph = re.search(r"placeholder=\"([^\"]+)\"", s); ty = re.search(r"type=\"(\w+)\"", s); val = re.search(r"value=\{(\w+)\}", s)
                    R("FLD", f"Campo {ph.group(1) if ph else (val.group(1) if val else 'sin etiqueta')}", f"Campo de entrada en {p.split('/')[-1]}: tipo={ty.group(1) if ty else 'text'}, enlazado a `{val.group(1) if val else '?'}`" + (f", placeholder '{ph.group(1)}'" if ph else ""), p, i,
                      inputs=s[:160], gaps=["No se observan validaciones de formato ni obligatoriedad en el componente."])
                if ext == ".tsx" and re.search(r"<button", s):
                    act = re.search(r"onClick=\{\(\) => (\w+)\(", s) or (re.search(r"onClick=\{\(\) => (\w+)\(", lines[i]) if i < len(lines) else None)
                    lbl = next((x.strip() for x in lines[i - 1:i + 2] if x.strip() and not x.strip().startswith("<")), "")
                    R("UI", f"Acción {lbl or 'botón'}", f"Botón '{lbl}' que invoca `{act.group(1) if act else 'UNKNOWN'}`.", p, i, trigger="Click del usuario", deps=[act.group(1)] if act else [])
                if ext == ".tsx" and re.search(r"<h1>(.+)</h1>", s):
                    R("UI", f"Título de pantalla: {re.search(r'<h1>(.+)</h1>', s).group(1)}", f"Pantalla con título '{re.search(r'<h1>(.+)</h1>', s).group(1)}'.", p, i)
                # llamadas API cliente
                if re.search(r"fetch\(|axios\.|api\.(get|post)|apiClient\.|\.(get|post)\(`", s) and ext in (".ts", ".tsx", ".js"):
                    R("INT", f"Llamada HTTP desde {p.split('/')[-1]}", f"Invocación HTTP observada: `{s[:180]}`", p, i, logic=block(lines, i))
                # endpoints servidor
                me = re.search(r"@(Get|Post|Put|Delete)Mapping\(\"([^\"]+)\"\)|app\.(get|post|put|delete)\(\"([^\"]+)\"", s)
                if me:
                    verb = (me.group(1) or me.group(3)).upper(); path_ = me.group(2) or me.group(4)
                    R("INT", f"Endpoint {verb} {path_}", f"Expone {verb} `{path_}`.", p, i, i + 6, logic=block(lines, i), trigger=f"Petición {verb} {path_}",
                      security="Sin anotaciones/middleware de autorización observadas en el fichero" , status="CONFIRMED")
                # copybook / estructuras de datos
                mf = re.match(r"\s*05\s+(WS-[\w-]+)\s+PIC\s+([^.]+?)(?:\s+VALUE\s+'?([^'.]+)'?)?\.", l)
                if mf:
                    R("FLD", f"Campo {mf.group(1)}", f"Campo del registro maestro de cuentas `{mf.group(1)}` PIC {mf.group(2)}" + (f" valor por defecto {mf.group(3)}" if mf.group(3) else ""), p, i, esrc="CODE")
                    entities.append({"app_id": aid, "entity": "WS-CUENTA-REG (CPYCUENT)", "attribute": mf.group(1), "type": mf.group(2), "path": p, "line": i})
                ms = re.search(r"(CREATE TABLE IF NOT EXISTS|CREATE VIEW|INSERT INTO|FROM)\s+([A-Z_]+\.[A-Z_]+|[A-Z_]{6,})", s)
                if ms and ext in (".sql", ".cbl", ".java", ".json") and not s.startswith("--") :
                    R("DATA", f"Operación de datos sobre {ms.group(2)}", f"{ms.group(1)} sobre `{ms.group(2)}`: `{s[:200]}`", p, i, data=s[:200], life="OBSOLETE_CANDIDATE" if s.startswith("*") else "ACTIVE")
                    entities.append({"app_id": aid, "entity": ms.group(2), "attribute": None, "type": ms.group(1), "path": p, "line": i})
                for tb in re.findall(r"CORE\.[A-Z_]+", s) if "table.include.list" in s else []:
                    entities.append({"app_id": aid, "entity": tb, "attribute": None, "type": "CDC capture", "path": p, "line": i})
                    R("DATA", f"Captura CDC de {tb}", f"El conector Debezium captura cambios de `{tb}` (DB2 COREBANK).", p, i)
                # COBOL párrafos / programas
                mp = re.match(r"\s{7}([0-9A-Z][0-9A-Z-]+)\.\s*$", l)
                if mp and ext == ".cbl" and mp.group(1) not in ("IDENTIFICATION", "ENVIRONMENT", "DATA", "PROCEDURE", "WORKING-STORAGE"):
                    body = block(lines, i)
                    life = "OBSOLETE_CANDIDATE" if "DEAD" in mp.group(1) or any("MUERTO" in x for x in lines[max(0, i - 3):i]) else "ACTIVE"
                    r = R("BAT" if "EOD" in p else "FR", f"Párrafo COBOL {mp.group(1)}", f"Párrafo `{mp.group(1)}` de {p.split('/')[-1]}.", p, i, i + body.count("\n"), logic=body, life=life,
                          rules=[x.strip() for x in body.splitlines() if re.search(r"ADD|COMPUTE|PERFORM", x)])
                    if life != "ACTIVE":
                        F("COD", "LOW", f"Párrafo COBOL muerto {mp.group(1)}", "Párrafo no invocado desde 0000-INICIO según comentario del código.", "Mantenimiento de lógica obsoleta (conversión pesetas).", "Retirar tras verificación de referencias.", p, i, reqs=[r["id"]])
                if re.search(r"^//\w+\s+JOB |EXEC PGM=", s):
                    jm = re.search(r"//(\w+)\s+JOB|EXEC PGM=(\w+)", s)
                    R("BAT", f"Job/paso batch {jm.group(1) or jm.group(2)}", f"Definición JCL: `{s[:160]}`", p, i, trigger="Planificador mainframe (UNKNOWN)")
                    jobs.append({"app_id": aid, "job": jm.group(1) or jm.group(2), "kind": "JCL", "path": p, "line": i, "schedule": "UNKNOWN"})
                if re.search(r"- id: (MFT-[\w-]+)", s):
                    jid = re.search(r"- id: (MFT-[\w-]+)", s).group(1); sch = next((re.search(r'"(.+)"', x).group(1) for x in lines[i:i + 4] if "schedule" in x), "UNKNOWN")
                    R("BAT", f"Transferencia programada {jid}", f"Transferencia `{jid}` con planificación `{sch}`: " + " ".join(x.strip() for x in lines[i:i + 3]), p, i, i + 5, trigger=f"cron {sch}")
                    jobs.append({"app_id": aid, "job": jid, "kind": "MFT", "path": p, "line": i, "schedule": sch})
                # configuración / integraciones declaradas
                if re.search(r"(https?|tcp)://|MQ\.[A-Z]|bank\.[a-z]+\.[\w.-]+\.v\d|[a-z-]+:/[\w/-]+", s) and not s.startswith(("//", "#", "*", "--")) or re.search(r"\"[a-z]+-[a-z-]+\"", s) and re.search(r"UPSTREAMS|DOWNSTREAMS|SOURCES|CONSUMERS|repos:", s):
                    if ext not in (".md",) and not p.endswith("kong-declarative.yaml"):
                        R("INT" if ext not in (".yml", ".yaml", ".tf", ".json") else "CFG", f"Dependencia declarada en {p.split('/')[-1]}:{i}", f"Configuración/constante de integración: `{s[:200]}`", p, i,
                          integrations=[x["id"] for x in ints if x["evidence_path"] == p and x["evidence_line"] == i],
                          gaps=["Endpoint/destino codificado en el fuente; protocolo de seguridad y contrato no observados."] if "http://" in s else [])
                # seguridad curada
                for rx, cat, sev, title, impact, rec in FIND:
                    if re.search(rx, s):
                        r = R("SEC", f"Comportamiento de seguridad AS-IS: {title}", f"Comportamiento actual observado: {title}. Línea: `{s[:160] if 'SECRET' not in s else 'constante de secreto (valor redactado)'}`", p, i, security=title,
                              acc=[f"El comportamiento AS-IS queda documentado; el TO-BE debe corregirlo ({rec})"])
                        F(cat, sev, title, f"{title} en {p}:{i}.", impact, rec, p, i, reqs=[r["id"]])
                        break
            # parámetros de app (spring yml)
        covered = {r["source_refs"][0]["path"] for r in allreq if r["app_id"] == aid}
        for f in [f for f in cfiles if f["path"] not in covered]:
            p = f["path"]; lines = (ROOT / p).read_text(encoding="utf-8", errors="replace").splitlines(); name = p.split("/")[-1]
            if name == "package.json":
                for i, l in enumerate(lines, 1):
                    m = re.match(r'\s*"([@\w./-]+)":\s*"([\^~]?[\d][\w.-]*)"', l)
                    if m and m.group(1) != "version":
                        R("CFG", f"Dependencia {m.group(1)} {m.group(2)}", f"Dependencia npm declarada `{m.group(1)}` versión `{m.group(2)}` en {p}.", p, i)
            elif p.endswith((".yaml", ".yml")):
                rtype = "SEC" if "siem" in p else "NFR" if "dora" in p else "CFG" if "cmdb" in p else "FR"
                for i, l in enumerate(lines, 1):
                    st = l.strip()
                    if st.startswith("- ") and not st.startswith("- -"):
                        ctxl = " ".join(x.strip() for x in lines[i:i + 3] if x.strip() and not x.strip().startswith("- ")) if rtype == "SEC" else ""
                        R(rtype, f"{name}: {st[2:80]}", f"Elemento declarado en {name}: `{st[2:200]}` {ctxl}".strip(), p, i,
                          gaps=["Declaración de configuración; la ejecución en runtime no es observable en el repositorio."])
            else:
                body = "\n".join(lines).strip()
                R("DATA", f"Artefacto de datos {name}", f"Estructura/plantilla de datos `{name}` (contenido literal en processing_logic).", p, 1, len(lines), logic=body[:1500])
        # Requisitos documentales
        dreq = doc_requirements(fo)
        gher = {}
        for d in dreq:
            if d["type"] == "ACC":
                gher.setdefault(d["path"], []).append("Escenario documental: " + d["fields"]["Escenario"])
        for d in [x for x in dreq if x["type"] != "ACC"]:
            fl = d["fields"]
            desc = fl.get("Descripción") or fl.get("Regla") or fl.get("Requisito funcional (inferido del código fuente)") or fl.get("Regla de negocio") or fl.get("Escenario") or fl.get("Especificación objetivo") or " | ".join(fl.values())
            rule = fl.get("Regla / Validación") or fl.get("Definición operativa")
            implemented = "UNKNOWN"
            R(d["type"] if d["type"] != "ACC" else "FR", f"[Doc {d['doc_id']}] {(fl.get('Módulo') or fl.get('Atributo de calidad') or desc)[:90]}", desc + (f" Regla/validación documentada: {rule}" if rule else ""),
              d["path"], d["line"], esrc="DOCUMENTATION_SDD", status="CONFIRMED", conf="MEDIUM", rules=[rule] if rule else [],
              acc=gher.get(d["path"], [])[:3], docref=d["doc_id"], data=fl.get("Entidades", "No observadas"),
              gaps=["Requisito documentado; no se ha localizado implementación equivalente en el código propio (evidencia de código: NOT_FOUND). Puede residir en el componente upstream embebido (pendiente lote U)."] if d["type"] != "ACC" else ["Criterio de aceptación documental."])
        # gaps por upstream
        for u in [u for u in upstream if u["app_folder"] == fo]:
            F("COD", "INFO", f"Componente upstream embebido {u['component']} pendiente de análisis funcional", f"{u['files']} ficheros / {u['lines']} líneas; lenguajes {', '.join(u['top_languages'])}; versión declarada {u['declared_version'] or 'UNKNOWN'}.",
              "Cobertura funcional parcial del assessment.", "Analizar en lote U: endpoints, entidades, configuración y uso real desde el código bancario.", u["manifest"] or u["path"] + "/LICENSE", None, conf="HIGH", status="NOT_ASSESSED",
              val="Determinar si el componente forma parte del runtime o es material de referencia.")
        # hallazgos arquitectónicos genéricos
        hard = [e for e in evid if e["app_folder"] == fo and "http://" in e["snippet"] and not e["path"].endswith(".md") and "kong" not in e["path"]]
        if hard:
            F("ARQ", "MEDIUM", "Endpoints internos codificados y sin TLS (http://)", f"{len(hard)} líneas con URLs http:// internas codificadas en el fuente/configuración.", "Acoplamiento a topología y tráfico interno sin cifrado.", "Externalizar configuración y exigir TLS/mTLS interno.", hard[0]["path"], hard[0]["line_start"])
        if not any(re.search(r"test", f["path"], re.I) for f in cfiles):
            F("COD", "MEDIUM", "No se han localizado tests en el código propio", "No existen ficheros de test en el código bancario propio de la carpeta (la ausencia de evidencia no prueba ausencia en otros repositorios).", "Riesgo de regresión en modernización.", "Crear tests de caracterización antes de migrar.", cfiles[0]["path"] if cfiles else fo, None, conf="MEDIUM", status="INFERRED")
    wjson(GEN / "_work/evidence.json", evid)
    wjsonl(GEN / "_work/requirements.jsonl", allreq); wjson(GEN / "_work/findings.json", allfnd)
    wjson(GEN / "_work/entities.json", entities); wjson(GEN / "_work/jobs.json", jobs); wjson(GEN / "_work/screens.json", screens)
    print("reqs", len(allreq), collections.Counter(r["type"] for r in allreq), "findings", len(allfnd), collections.Counter(f["severity"] for f in allfnd))
    print("by app", collections.Counter(r["app_id"] for r in allreq).most_common(5), min(collections.Counter(r["app_id"] for r in allreq).values()))

if __name__ == "__main__":
    main()
