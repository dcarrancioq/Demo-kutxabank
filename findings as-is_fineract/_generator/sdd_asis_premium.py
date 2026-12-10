"""SDD AS-IS por aplicación con el formato profesional aprobado (plantilla del piloto DOM-F04).

Reutiliza el contenido íntegro de sdd_asis.build y añade portada, partes, índice paginado, gráficos y diagramas derivados de los datos de cada aplicación.
Uso: python3 sdd_asis_premium.py [APP-001 ...] [--out carpeta]
"""
import collections
import sys
from pathlib import Path

import publish_asis as P
import functional_model as FM
import docx_premium as PR
import premium_sdd as PS
import sdd_asis as SA
from common import APP_BY_ID, ASIS, COMMIT, TODAY, app_folder
from docx_premium import NAVY, TEAL, BLUE, VIOLET, AMBER, CORAL, GREEN, GREY, LIGHT, LINE, GV_HEAD, esc, dot, tint, trunc

ACCENT = BLUE
DEP_ES = {"JAVA_IMPORT": "import Java", "BUILD_MODULE": "módulo Gradle", "SHARED_TABLE": "tabla compartida", "FOREIGN_KEY": "clave foránea",
          "EVENT": "evento", "SPRING_BEAN": "bean Spring", "REST_CALL": "llamada REST", "JOB": "job"}


def subject(a, c, work):
    return PS.Subject(code=a, name=APP_BY_ID[a][2], mode="asis", work=Path(work), frs=c["frs"], apps=[a],
                      owned={t["name"] for t in P.TABLES[a]}, events=[e["class"] for e in P.EVENTS[a]], accent=ACCENT,
                      party=lambda app=None, dom=None: (app, PS.app_label(app)) if app and app != a and app in APP_BY_ID else None,
                      owner_of=lambda t: PS.app_label((PS.TDEF.get(t) or {}).get("app_id") or P.TABLE_APP.get(t) or "") if ((PS.TDEF.get(t) or {}).get("app_id") or P.TABLE_APP.get(t)) else "otra aplicación",
                      identity="APP-002 Seguridad", bus="APP-015 Eventos")


def node(a):
    if a in APP_BY_ID:
        return f"{a}\\n{trunc(APP_BY_ID[a][2], 34)}"
    return f"{a}\\n{trunc(P.EXTS.get(a, {}).get('name', a), 34)}"


class Visuals:
    def __init__(self, a, work):
        self.a, self.w = a, Path(work)
        self.out_deps = [x for x in P.DEPS if x["source"] == a and x["target"] != a]
        self.in_deps = [x for x in P.DEPS if x["target"] == a and x["source"] != a]
        self.S = None

    def front(self, doc, c):
        self.S = subject(self.a, c, self.w)
        doc.toc()
        doc.part(1, "Contexto y alcance de la aplicación", "Qué hace la aplicación en el AS-IS, quién la usa, con qué se relaciona y qué información gestiona.",
                 ["Control documental e identificación", "Resumen ejecutivo", "Descripción funcional y contexto de negocio", "Actores, roles y alcance",
                  "Glosario", "Modelo conceptual y modelo de datos", "Mapa de capacidades"])

    def summary_after(self, doc, c):
        a, rs, tc = self.a, c["rs"], c["tc"]
        n = PS.n
        doc.kpis([(n(len(rs)), "requisitos AS-IS con evidencia de código", ACCENT), (len(c["frs"]), "funcionalidades especificadas en fichas", VIOLET),
                  (len(c["brs"]), "reglas de negocio en lenguaje funcional", TEAL), (n(tc["VAL"] + tc["FLD"]), "validaciones de datos", CORAL),
                  (len(P.ENDP[a]), "endpoints API", BLUE), (len(P.TABLES[a]), "tablas", GREEN),
                  (len(P.EVENTS[a]), "eventos de negocio", AMBER), (f"{len({x['source'] for x in self.in_deps})} / {len({x['target'] for x in self.out_deps})}", "aplicaciones que la usan / de las que depende", NAVY)])
        PS.summary_charts(doc, self.S, tc, len(rs))
        doc.callout("Este documento describe el comportamiento observado en el código del commit analizado (AS-IS). No es una propuesta: "
                    "lo que no se puede determinar con análisis estático se marca como UNKNOWN o NOT_ACCESSIBLE.", "warn", "Estado del documento.")
        doc.callout("Parte I da el contexto y el alcance; Parte II especifica el comportamiento (procesos, casos de uso, fichas de requisito, reglas, campos, errores y transacciones); "
                    "Parte III recoge el modelo y el gobierno del dato; Parte IV, integraciones, seguridad, operación y arquitectura; Parte V, verificación, trazabilidad, fuentes y limitaciones. "
                    "Los anexos recogen el glosario, los findings, la checklist, el modelo físico y el catálogo completo.",
                    "info", "Cómo leer este documento.")

    def context_after(self, doc, c):
        a = self.a
        agg = lambda deps, key: sorted(((k, sum(x["count"] for x in g), sorted({x["type"] for x in g})) for k, g in
                                        ((k, [x for x in deps if x[key] == k]) for k in {x[key] for x in deps})), key=lambda t: -t[1])[:14]
        ins, outs = agg(self.in_deps, "source"), agg(self.out_deps, "target")
        exts = [x for x in P.CTX[a]["externals"] if x in P.EXTS and x not in {k for k, _, _ in outs}]
        L = [f"digraph G {{ rankdir=LR; {GV_HEAD} splines=true;"]
        L.append(f'center [label="{a}\\n{esc(trunc(APP_BY_ID[a][2], 40))}" fillcolor="#{ACCENT}" color="#{ACCENT}" fontcolor="white" fontsize=16 penwidth=2 margin="0.3,0.2"];')
        for side, items, lab in (("in", ins, "Aplicaciones que la usan"), ("out", outs, "Aplicaciones de las que depende")):
            if not items:
                continue
            L.append(f'subgraph cluster_{side} {{ label="{lab}" fontname="Carlito" fontcolor="#{GREY}" color="#{LINE}" style="rounded,dashed";')
            for k, w, _ in items:
                L.append(f'"{side}_{k}" [label="{esc(node(k))}" fillcolor="#{tint(BLUE, 0.88)}" color="#{BLUE}"];')
            L.append("}")
        if exts:
            L.append(f'subgraph cluster_ext {{ label="Sistemas externos y de plataforma" fontname="Carlito" fontcolor="#{GREY}" color="#{LINE}" style="rounded,dashed";')
            for x in exts[:10]:
                L.append(f'"ext_{x}" [label="{esc(node(x))}" fillcolor="#{tint(AMBER, 0.86)}" color="#{AMBER}"];')
            L.append("}")
        for k, w, ty in ins:
            L.append(f'"in_{k}" -> center [label="{esc(", ".join(DEP_ES.get(t, t.lower()) for t in ty))} · {w}" penwidth={1 + min(w, 400) / 120:.1f}];')
        for k, w, ty in outs:
            L.append(f'center -> "out_{k}" [label="{esc(", ".join(DEP_ES.get(t, t.lower()) for t in ty))} · {w}" penwidth={1 + min(w, 400) / 120:.1f}];')
        for x in exts[:10]:
            L.append(f'center -> "ext_{x}" [style=dashed color="#{AMBER}"];')
        L.append("}")
        more = " Se muestran las 14 relaciones de mayor peso por lado." if len(ins) == 14 or len(outs) == 14 else ""
        doc.figure(dot(self.w / "context.png", "\n".join(L)), f"Contexto de {a}: aplicaciones que la usan (izquierda), aplicaciones de las que depende (derecha) y sistemas externos (ámbar). "
                   f"Cada flecha indica el tipo de dependencia observada y su número de evidencias; el grosor es proporcional a ese número.{more}", 17)

    def data_after(self, doc, c):
        rel = PS.relations(self.S)
        doc.h2("Modelo conceptual")
        PS.conceptual(doc, self.S, rel)
        doc.h2("Modelo lógico de datos")
        PS.logical(doc, self.S, rel)

    def caps_after(self, doc, c, capt):
        items = sorted(((k, sum(v.values())) for k, v in capt.items()), key=lambda x: -x[1])[:14]
        doc.figure(PR.bar_h(self.w / "caps.png", [(trunc(k, 40), v) for k, v in items], color=ACCENT, title="Requisitos por capacidad", width=7.4),
                   "Requisitos AS-IS por capacidad funcional (todas las categorías: funcionales, reglas, validaciones, permisos, errores y otros).", 15)

    def part2(self, doc, c):
        doc.part(2, "Comportamiento funcional", "Qué hace la aplicación, quién la usa y con qué reglas: el comportamiento AS-IS especificado en lenguaje de negocio.",
                 ["Catálogo de funcionalidades", "Procesos de negocio y casos de uso", "Flujos funcionales", "Requerimientos funcionales (fichas detalladas)",
                  "Reglas de negocio, tablas de decisión y campos", "Algoritmos, estados y criterios de aceptación", "Escenarios de prueba y estados de respuesta"])

    def processes(self, doc, c):
        PS.processes_callout(doc, self.S)

    def process(self, doc, c, name, st):
        PS.process(doc, self.S, name, st)

    def usecases_after(self, doc, c):
        PS.usecases(doc, self.S)
        PS.sequences(doc, self.S)

    def states_after(self, doc, c):
        PS.states(doc, self.S)

    def part3(self, doc, c):
        doc.part(3, "Seguridad, integración, datos y arquitectura", "Cómo se protege la aplicación, con qué se integra, qué datos gestiona y cómo está construida.",
                 ["Autenticación, autorización y seguridad", "Errores y transacciones", "Procesos batch", "Integraciones y eventos", "Configuración y datos de referencia",
                  "Diccionario de datos, CRUD y linaje", "Arquitectura lógica, componentes y fuentes"])

    def events_after(self, doc, c):
        PS.events(doc, self.S, ("APP-015 Eventos de negocio", "outbox m_external_event · Avro"))

    def crud_after(self, doc, c):
        PS.crud(doc, self.S)

    def arch(self, doc, c):
        ty = sorted({x["type"] for x in self.in_deps + self.out_deps})
        if not ty:
            return False
        cnt = lambda deps, t: sum(x["count"] for x in deps if x["type"] == t)
        doc.figure(PR.stacked_h(self.w / "deps.png", [DEP_ES.get(t, t.lower()) for t in ty], [("Salientes (de las que depende)", [cnt(self.out_deps, t) for t in ty]),
                                                                                        ("Entrantes (que la usan)", [cnt(self.in_deps, t) for t in ty])],
                                title="Dependencias por tipo"), "Evidencias de dependencia con otras aplicaciones por tipo y sentido. El diagrama de contexto está en «Contexto de negocio».", 15)
        return True

    def part4(self, doc, c):
        doc.part(4, "Calidad, trazabilidad y cobertura", "Límites del análisis, cómo enlaza cada requisito con su evidencia y qué queda por conocer.",
                 ["Limitaciones", "Matriz de trazabilidad", "Knowledge gaps", "Evaluación de cobertura"])

    def trace_after(self, doc, c):
        PS.trace_chart(doc, self.S, c["rs"], c["covered"], c["tc"])
        conf = collections.Counter(r["confidence"] for r in c["rs"])
        doc.figure(PR.donut(self.w / "confidence.png", conf.most_common(), title="Confianza de los requisitos", center=(PS.n(len(c["rs"])), "requisitos"),
                            colors=[GREEN, AMBER, CORAL, GREY]), "Nivel de confianza asignado a cada requisito según la evidencia estática que lo respalda.", 11)

    def annex(self, doc, c):
        doc.part("A", "Anexos técnicos", "Findings, checklist tecnológica, modelo de datos físico y catálogo completo de requisitos.",
                 ["Findings", "Checklist tecnológica de 341 puntos", "Modelo de datos físico", "Catálogo completo de requisitos"])

    def end(self, doc, c):
        n, a = PS.n, self.a
        doc.back_cover([f"{n(len(c['rs']))} requisitos AS-IS trazados a su evidencia en el código",
                        f"{len(c['frs'])} funcionalidades especificadas con datos, reglas, resultado y criterios de aceptación",
                        f"{len(P.ENDP[a])} endpoints, {len(P.EVENTS[a])} eventos y {len(P.TABLES[a])} tablas analizados",
                        f"Origen: apache/fineract@{COMMIT[:8]} · {TODAY}"])


PLAN = {
    "pre": ["Control documental y versiones", "Resumen ejecutivo"],
    "parts": [
        ("Contexto y alcance de la aplicación", "Qué es la aplicación, para qué sirve, qué capacidades cubre y quién la usa.", [
            ("Identificación y propósito", ["Identificación de la aplicación", "Descripción funcional — propósito y narrativa de negocio", "Contexto de negocio"]),
            ("Alcance y capacidades", ["Alcance", "Mapa de capacidades", "Catálogo de funcionalidades"]),
            ("Actores y roles", ["Actores y roles"])]),
        ("Comportamiento funcional", "Qué hace la aplicación y con qué reglas: el comportamiento AS-IS especificado en lenguaje de negocio.", [
            ("Procesos y casos de uso", ["Procesos de negocio", "Flujos funcionales", "Casos de uso", "Catálogo de pantallas y estados de respuesta"]),
            ("Requerimientos funcionales", ["Requerimientos funcionales"]),
            ("Reglas y lógica de negocio", ["Reglas de negocio", "Tablas de decisión", "Algoritmos y cálculos", "Máquinas de estado"]),
            ("Campos, errores y transacciones", ["Especificaciones de campos", "Gestión de errores", "Gestión transaccional"])]),
        ("Datos", "Qué datos gestiona la aplicación, cómo se crean, leen, modifican y eliminan, y de dónde proceden.", [
            ("Modelo y gobierno del dato", ["Modelo conceptual y modelo de datos", "Diccionario de datos", "Matrices CRUD", "Linaje de datos", "Datos de referencia iniciales"])]),
        ("Integración, operación y arquitectura", "Con qué se integra la aplicación, cómo se protege, cómo se opera y cómo está construida.", [
            ("Integraciones", ["Especificaciones de integración"]),
            ("Seguridad", ["Autenticación y autorización", "Especificaciones de seguridad"]),
            ("Operación", ["Procesos batch", "Configuraciones con impacto funcional", "Requerimientos no funcionales conocidos"]),
            ("Arquitectura", ["Arquitectura lógica", "Catálogo de componentes"])]),
        ("Verificación y trazabilidad", "Cómo se verifica el comportamiento, cómo enlaza cada requisito con su evidencia y qué límites tiene el análisis.", [
            ("Verificación", ["Criterios de aceptación", "Escenarios de prueba"]),
            ("Trazabilidad y cobertura", ["Matriz de trazabilidad", "Evaluación de cobertura"]),
            ("Fuentes y limitaciones", ["Fuentes analizadas", "Limitaciones", "Knowledge gaps"])])],
    "annex": ("Glosario, findings y catálogos", "Glosario, findings, checklist tecnológica, modelo de datos físico y catálogo completo de requisitos.", [
        ("Glosario", ["Glosario"]),
        ("Findings", [("Anexos técnicos", "Findings")]),
        ("Checklist tecnológica de 341 puntos", [("Anexos técnicos", "Checklist tecnológica de 341 puntos")]),
        ("Modelo de datos físico", [("Anexos técnicos", "Modelo de datos físico")]),
        ("Catálogo completo de requisitos", [("Anexos técnicos", "Catálogo completo de requisitos")])]),
}


HOOKS = ("front", "summary_after", "context_after", "data_after", "caps_after", "part2", "processes", "process", "usecases_after", "states_after", "part3",
         "events_after", "crud_after", "arch", "part4", "trace_after", "annex", "end")


def build(a, outdir=None, pdfdir=None):
    out = Path(outdir) / f"SDD-AS-IS-{a}.docx" if outdir else ASIS / app_folder(a) / f"SDD-AS-IS-{a}.docx"
    pdfdir = Path(pdfdir or Path.home() / "work" / "sdd-premium" / "pdf")
    pdfdir.mkdir(parents=True, exist_ok=True)
    work = Path.home() / "work" / "sdd-premium" / "_assets" / a
    V = Visuals(a, work)
    hooks = {k: getattr(V, k) for k in HOOKS}
    toc = {}
    for _ in range(3):
        fac = lambda t, s, m: PR.PremiumDoc(t, s, m, code=a, name=APP_BY_ID[a][2], kind="SDD AS-IS", accent=ACCENT, workdir=work, toc_pages=toc, status="AS-IS OBSERVADO",
                                            tagline="Especificación funcional y técnica reconstruida a partir del código de Apache Fineract",
                                            footer="Apache Fineract AS-IS · documentación reconstruida por Devin a partir de evidencias del código", plan=PLAN)
        doc = SA.build(a, factory=fac, hooks=hooks, out_path=out)
        pdf = PR.render_pdf(out, pdfdir)
        new = {"__entries__": PR.toc_pages(pdf, doc.headings)}
        if new == toc:
            break
        toc = new
    return out, pdf


if __name__ == "__main__":
    args = sys.argv[1:]
    outdir = None
    if "--out" in args:
        i = args.index("--out")
        outdir = args[i + 1]
        args = args[:i] + args[i + 2:]
    for a in args or list(APP_BY_ID):
        print(build(a, outdir), flush=True)
