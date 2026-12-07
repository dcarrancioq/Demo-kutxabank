"""Root README, discovery plan and discovery progress page (AS-IS)."""
import collections

from common import APPS, ASIS, BRANCH, COMMIT, COMMIT_DATE, MAIN_REPO_URL, RESULTS_REPO_URL, TODAY, app_folder, esc
import publish_asis as P

PHASES = [("Fase 0 — Plan de ejecución", "COMPLETED"), ("Descubrimiento iterativo (≥3 iteraciones, convergencia)", "COMPLETED"),
          ("Requisitos AS-IS atómicos y evidencias", "COMPLETED"), ("Checklist de 341 puntos y findings", "COMPLETED"),
          ("SDD AS-IS DOCX e informes HTML", "COMPLETED"), ("Quality gate AS-IS", "COMPLETED"),
          ("Referencia BIAN y dominios TO-BE", "COMPLETED"), ("Quality gate TO-BE y PR", "COMPLETED")]


def readme():
    sev = collections.Counter(f["severity"] for f in P.A["findings"])
    L = ["# Findings AS-IS — Apache Fineract", "",
         f"Descubrimiento de aplicaciones lógicas, requisitos, evidencias y assessment tecnológico de [{MAIN_REPO_URL}]({MAIN_REPO_URL}) "
         f"en el commit `{COMMIT}` (rama `{BRANCH}`, {COMMIT_DATE}). Generado el {TODAY} mediante análisis estático determinista, sin compilar, ejecutar ni desplegar Fineract.", "",
         "## Resultado", "", "| Indicador | Valor |", "|---|---|",
         f"| Aplicaciones lógicas | {len(APPS)} |", f"| Ficheros analizados | {len(P.X['inventory'])} |",
         f"| Dependencias (materiales / total) | {sum(1 for d in P.DEPS if d['material'])} / {len(P.DEPS)} |",
         f"| Sistemas externos y de plataforma | {len(P.EXTS)} |", f"| Requisitos AS-IS | {len(P.R)} |", f"| Evidencias | {len(P.EV)} |",
         f"| Findings | {len(P.A['findings'])} ({', '.join(f'{k} {sev[k]}' for k in P.SEV_ORDER if sev[k])}) |",
         f"| Checklist (27 × 341) | {len(P.A['checklist'])} |", f"| Iteraciones / convergencia | {len(P.D['iterations'])} / {'sí' if P.D['converged'] else 'no'} |", "",
         "## Navegación", "", "- [Landscape AS-IS interactivo](as-is-landscape.html)", "- [Progreso del descubrimiento](discovery-progress.html)",
         "- [Plan](discovery-plan.md) · [Registro de iteraciones](discovery-log.md) · [Estado](discovery-state.json)",
         "- [Quality gate AS-IS](assessment-completeness.md)",
         "- Registros: [aplicaciones](application-inventory.csv) · [dependencias](dependency-inventory.csv) · [fuentes](source-inventory.json) · "
         "[evidencias](evidence-registry.json) · [requisitos](requirements-master.jsonl) · [findings](findings-master.csv) · "
         "[checklist](technology-checklist-master.csv) · [cobertura](discovery-coverage.json) · [capacidades bancarias](banking-capability-coverage.csv) · "
         "[referencias no resueltas](unresolved-references.csv)",
         "- Generadores reproducibles: [_generator/](_generator/)", "- Propuesta TO-BE: [../dominios to-be_fineract/](../dominios%20to-be_fineract/README.md)", "",
         "## Aplicaciones", "", "| ID | Aplicación | Capa | Tipo | Requisitos | Findings | Carpeta |", "|---|---|---|---|---|---|---|"]
    for a in APPS:
        L.append(f"| {a[0]} | {a[2]} | {a[3]} | {a[4]} | {len(P.REQ[a[0]])} | {len(P.FND[a[0]])} | [{app_folder(a[0])}]({app_folder(a[0])}/README.md) |")
    L += ["", "## Convenciones", "",
          "- Requisitos `{APP}-{TIPO}-{NNNN}` (FR, FLD, VAL, BR, DATA, INT, BAT, ERR, AUTH, SEC, TRX, NFR, CFG, OPS, UI); evidencias `EVD-NNNNNN`; findings `{APP}-FND-{CAT}-NNN`.",
          "- Estados: CONFIRMED, HYPOTHESIS, UNKNOWN, NOT_ACCESSIBLE, NOT_APPLICABLE. Los desconocidos no se convierten en cero.",
          "- Los criterios de aceptación y escenarios se derivan del código; no son pruebas ejecutadas.",
          "- Seguridad evaluada según el modelo de amenazas de `SECURITY.md` (disposiciones BY-DESIGN, KNOWN-NON-FINDING, OUT-OF-MODEL).",
          "- Avisos de vulnerabilidad: OSV.dev consultado en la fecha indicada en cada finding; no se inventan CVE/CVSS/EOL.", "",
          "## Reproducir", "", "```bash", "cd '_generator'", "python3 extract.py && python3 requirements.py && python3 discover.py && python3 scan.py",
          "python3 assess.py && python3 publish_asis.py && python3 html_app.py && python3 html_landscape.py && python3 root_docs.py && python3 validate_asis.py", "```",
          "", "Requiere Python 3, `python-docx`, `lxml` y `Pillow`, y un checkout de Fineract en `~/repos/fineract` en el commit indicado. "
          "`osv.json` y `bian_matrix.json` (consultas a OSV.dev y al portal BIAN) se guardan en el directorio de trabajo.", ""]
    (ASIS / "README.md").write_text("\n".join(L), encoding="utf-8")


def plan():
    L = ["# Plan de descubrimiento (Fase 0)", "", f"Fecha: {TODAY}. Repositorio: {MAIN_REPO_URL} @ `{COMMIT}`. Repositorio de resultados: {RESULTS_REPO_URL}.", "",
         "## Fuentes", "", "- Accesibles: monorepositorio apache/fineract completo (código, Gradle, Liquibase, Avro, configuración, Docker/Kubernetes, CI, pruebas, AsciiDoc).",
         "- Documentación clave: README.md, SECURITY.md (modelo de amenazas), AGENTS.md (pipelines de comandos), fineract-doc.",
         "- No accesibles: openMF/web-app y openMF/selfservice-plugin (UI externa), entornos productivos, monitorización, volumetría, SLA, contratos.",
         "- Externas consultadas: portal BIAN Service Landscape 12.0.0, OSV.dev.", "",
         "## Estrategia", "",
         "1. Inventario completo (`git ls-files`) y clasificación por lenguaje y categoría.",
         "2. Límites de aplicación por módulo Gradle, paquete Java, starter Spring, changelog Liquibase de módulo y SECURITY.md; IDs persistentes APP-001…APP-027.",
         "3. Extracción determinista: endpoints JAX-RS, permisos, comandos legacy y tipados, validadores, excepciones, entidades JPA, tablas Liquibase, jobs, pasos COB, eventos, propiedades, integraciones.",
         "4. Iteraciones: (1) descubrimiento inicial, (2) expansión de dependencias, (3) brechas de capacidades bancarias, (4) verificación inversa, (5+) barridos hasta dos iteraciones estables.",
         "5. Requisitos atómicos con evidencia (ruta, líneas, permalink al commit).",
         "6. Checklist de 341 puntos por aplicación con búsquedas positivas y negativas registradas como evidencia.",
         "7. Generación de SDD DOCX, HTML interactivos y quality gate; después, fase TO-BE BIAN.", "",
         "## Restricciones", "", "- Sin modificaciones al código de Fineract; sin build, migraciones, COB, despliegues ni pruebas intrusivas.",
         "- Sin secretos ni datos personales en los entregables; valores por defecto de credenciales redactados.",
         "- Fineract no tiene UI: pantallas NOT_APPLICABLE; UI externa NOT_ACCESSIBLE.", ""]
    (ASIS / "discovery-plan.md").write_text("\n".join(L), encoding="utf-8")


def progress():
    its = P.D["iterations"]
    mx = max(it["totals"]["dependencies"] for it in its) or 1
    bars = "".join(f'<div style="display:flex;align-items:center;gap:8px;margin:3px 0"><span style="width:90px">Iteración {it["iteration"]}</span>'
                   f'<div style="background:#1f5fa8;height:14px;width:{int(380 * it["totals"]["dependencies"] / mx)}px"></div><span>{it["totals"]["dependencies"]} dep. · '
                   f'{it["totals"]["external_systems"]} ext. · {"estable" if it["stable"] else "cambios"}</span></div>' for it in its)
    rows = "".join(f"<tr><td>{it['iteration']}</td><td>{esc(it['name'])}</td><td>{esc(it['objective'])}</td><td>{len(it['new_applications'])}</td>"
                   f"<td>{it['new_dependencies']}</td><td>{esc(', '.join(it['new_external_systems']))}</td><td>{esc(', '.join(it['new_or_changed_capabilities']))}</td>"
                   f"<td>{'sí' if it['stable'] else 'no'}</td></tr>" for it in its)
    ph = "".join(f"<tr><td>{esc(n)}</td><td><span class='st'>{s}</span></td></tr>" for n, s in PHASES)
    caps = collections.Counter(v["status"] for v in P.CAPS.values())
    from html_common import CSS
    html = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Progreso del descubrimiento — Fineract</title><style>{CSS}</style></head><body>
<header><h1>Progreso del descubrimiento — Apache Fineract</h1><p>Commit {COMMIT[:12]} · actualizado {TODAY} · convergencia {'alcanzada' if P.D['converged'] else 'pendiente'}</p></header><main>
<div class="stats"><div class="stat"><b>{len(APPS)}</b><span>Aplicaciones</span></div><div class="stat"><b>{len(P.X['inventory'])}</b><span>Fuentes analizadas</span></div>
<div class="stat"><b>{len(its)}</b><span>Iteraciones</span></div><div class="stat"><b>{P.D['stable_consecutive']}</b><span>Barridos estables</span></div>
<div class="stat"><b>{len(P.R)}</b><span>Requisitos</span></div><div class="stat"><b>{len(P.A['findings'])}</b><span>Findings</span></div>
<div class="stat"><b>{caps['COVERED']}/{caps['PARTIAL']}/{caps.get('NOT_FOUND', 0)}</b><span>Capacidades cubiertas/parciales/sin evidencia</span></div></div>
<h3>Fases</h3><table>{ph}</table><h3>Convergencia de dependencias</h3>{bars}
<h3>Iteraciones</h3><div class="wrap"><table><thead><tr><th>#</th><th>Iteración</th><th>Objetivo</th><th>Apps nuevas</th><th>Dep. nuevas</th><th>Externos nuevos</th><th>Capacidades</th><th>Estable</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><a href="discovery-log.md">Registro detallado</a> · <a href="as-is-landscape.html">Landscape AS-IS</a> · <a href="assessment-completeness.md">Quality gate</a></p></main>
<footer>Fuente: discovery-state.json. Sin acceso a entornos productivos.</footer></body></html>"""
    (ASIS / "discovery-progress.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    readme()
    plan()
    progress()
    print("ok")
