"""SDD funcional TO-BE con formato profesional: portada, partes, índice paginado, gráficos, procesos BPMN, secuencias, datos y eventos.

Plantilla aprobada sobre DOM-F04 y generalizada a los 17 dominios: todos los diagramas se derivan de los datos de cada dominio (premium_sdd).
Uso: python3 tobe_docx_premium.py [DOM-F04 ...] [--out carpeta]
"""
import collections
import sys
from pathlib import Path

import tobe_docx as X
import tobe_publish as TP
from tobe_model import DOM, DOMAINS, BIAN, BIAN_VERSION, domain_folder
from common import COMMIT, TOBE, TODAY
import docx_premium as PR
import premium_sdd as PS
from docx_premium import NAVY, TEAL, BLUE, VIOLET, AMBER, CORAL, GREEN, GREY, LIGHT, LINE, INK, GV_HEAD, esc, dot, tint, trunc

TYPE_ES = PS.TYPE_ES
STYLE_ES = {"SYNC_API": "API", "ASYNC_EVENT": "evento", "ID_REFERENCE + QUERY_API": "ref. ID", "POLICY/EVENT_HOOK": "política",
            "ORCHESTRATION (COB step)": "orquestación COB"}
SEQ_NAME = {"DOM-F01": "Clientes", "DOM-F02": "Originación", "DOM-F03": "Préstamos", "DOM-F04": "Depósitos", "DOM-F05": "Capital social", "DOM-F06": "Pagos",
            "DOM-F07": "Contabilidad", "DOM-F08": "Catálogo", "DOM-F09": "Inversores", "DOM-F10": "Organización", "DOM-F11": "Comunicaciones",
            "DOM-F12": "Documentos", "DOM-F13": "Informes", "DOM-T01": "Identidad", "DOM-T02": "Eventos", "DOM-T03": "COB", "DOM-T04": "Plataforma"}
_own = collections.defaultdict(collections.Counter)
for _m in TP.MAP:
    if _m["role"] == "OWNER":
        _own[_m["as_is_application"]][_m["target_domain"]] += 1
APP2DOM = {a: c.most_common(1)[0][0] for a, c in _own.items()}


def short(dom):
    return f"{dom}\\n{DOM[dom][2]}" if dom in DOM else dom


def node_color(dom):
    return (tint(VIOLET, 0.85), VIOLET) if dom.startswith("DOM-T") else (tint(BLUE, 0.88), BLUE)


def dom_label(dom):
    return f"{dom} {SEQ_NAME.get(dom, dom)}"


def subject(d, c, work):
    def party(app=None, dom=None):
        dom = dom or APP2DOM.get(app)
        return None if not dom or dom == d else (dom, dom_label(dom))
    return PS.Subject(code=d, name=DOM[d][2], mode="tobe", work=Path(work), frs=c["frs"], apps=list(c["apps"]),
                      owned={t for t, o in TP.TAB_OWNER.items() if o == d}, events=[e["class"] for e in TP.EVT[d]], accent=TEAL,
                      party=party, owner_of=lambda t: TP.TAB_OWNER.get(t, "otro dominio"), identity="DOM-T01 Identidad", bus="DOM-T02 Eventos")


class Visuals:
    def __init__(self, d, work):
        self.d, self.w = d, Path(work)
        self.out_deps = [x for x in TP.DEPS if x["source_domain"] == d]
        self.in_deps = [x for x in TP.DEPS if x["target"] == d]
        self.S = None

    # ---------------- front matter
    def front(self, doc, c):
        self.S = subject(self.d, c, self.w)
        doc.toc()
        doc.part(1, "Contexto y alcance del dominio", "Qué es el dominio, de dónde procede en el AS-IS, qué responsabilidades asume y cómo se alinea con BIAN.",
                 ["Resumen ejecutivo", "Control documental", "Identificación y contexto", "Propósito, alcance y responsabilidades", "Alineación BIAN y justificación de límites", "Aplicaciones y capacidades heredadas"])
        self.summary(doc, c)

    def summary(self, doc, c):
        d, rs, frs = self.d, c["rs"], c["frs"]
        n = PS.n
        doc.h1("Resumen ejecutivo")
        apps = c["apps"]
        src = ", ".join(f"{a} ({PS.short_name(PS.APP_BY_ID[a][2], 40)})" for a, _ in apps.most_common())
        sds = len(DOM[d][6])
        doc.lead(f"{DOM[d][2]}: {DOM[d][4].rstrip('.')}. Hereda {n(len(rs))} requisitos de {'la aplicación AS-IS' if len(apps) == 1 else 'las aplicaciones AS-IS'} {src} "
                 f"y los reorganiza bajo {sds} Service Domain{'s' if sds != 1 else ''} BIAN.")
        tabs = [t for t, o in TP.TAB_OWNER.items() if o == d]
        doc.kpis([(n(len(rs)), "requisitos AS-IS de los que es propietario", TEAL), (n(len(TP.DOM_REQS[d]) - len(rs)), "requisitos de soporte de otros dominios", BLUE),
                  (len(frs), "funcionalidades especificadas en fichas", VIOLET), (len(TP.EP[d]), "operaciones API heredadas", CORAL),
                  (len(TP.EVT[d]), "eventos de negocio", AMBER), (len(tabs), "tablas con propiedad exclusiva", GREEN),
                  (sds, "Service Domains BIAN", TEAL), (f"{len(self.in_deps)} / {len(self.out_deps)}", "integraciones de entrada / salida", BLUE)])
        PS.summary_charts(doc, self.S, c["tc"], len(rs))
        doc.callout("Todo el contenido está en estado PROPOSED. Describe el comportamiento observado en el AS-IS, que el dominio TO-BE debe preservar; "
                    "nada se ha retirado ni cambiado sin aprobación.", "warn", "Estado del documento.")
        doc.callout("Parte I da el contexto, el alcance y el encaje BIAN; Parte II especifica el comportamiento (procesos, fichas de requisito, reglas, validaciones y excepciones); "
                    "Parte III recoge los datos; Parte IV, las integraciones con otros dominios, los eventos y los requisitos no funcionales; Parte V, la verificación, la trazabilidad "
                    "y las decisiones. El anexo lista todos los requisitos heredados.", "info", "Cómo leer este documento.")

    def identity_after(self, doc, c):
        L = [f"digraph G {{ rankdir=LR; {GV_HEAD} splines=true;"]
        L.append(f'center [label="{self.d}\\n{DOM[self.d][2]}" fillcolor="#{TEAL}" color="#{TEAL}" fontcolor="white" fontsize=16 penwidth=2 margin="0.3,0.2"];')
        L.append('subgraph cluster_in { label="Dominios que lo consumen" fontname="Carlito" fontcolor="#5E6B7F" color="#D9DEE7" style="rounded,dashed";')
        for x in sorted(self.in_deps, key=lambda x: -x["weight"]):
            f, col = node_color(x["source_domain"])
            L.append(f'"in_{x["source_domain"]}" [label="{short(x["source_domain"])}" fillcolor="#{f}" color="#{col}"];')
        L.append("}")
        L.append('subgraph cluster_out { label="Dominios de los que depende" fontname="Carlito" fontcolor="#5E6B7F" color="#D9DEE7" style="rounded,dashed";')
        for x in sorted(self.out_deps, key=lambda x: -x["weight"]):
            f, col = node_color(x["target"])
            L.append(f'"out_{x["target"]}" [label="{short(x["target"])}" fillcolor="#{f}" color="#{col}"];')
        L.append("}")
        for x in self.in_deps:
            st = ", ".join(sorted({STYLE_ES.get(s, s) for s in x["proposed_styles"]}))
            L.append(f'"in_{x["source_domain"]}" -> center [label="{st} · {x["weight"]}" penwidth={1 + min(x["weight"], 170) / 50:.1f}];')
        for x in self.out_deps:
            st = ", ".join(sorted({STYLE_ES.get(s, s) for s in x["proposed_styles"]}))
            L.append(f'center -> "out_{x["target"]}" [label="{st} · {x["weight"]}" penwidth={1 + min(x["weight"], 170) / 50:.1f}];')
        L.append("}")
        doc.figure(dot(self.w / "context.png", "\n".join(L)), "Contexto del dominio: consumidores a la izquierda y proveedores a la derecha. Cada flecha indica el estilo de integración propuesto "
                   "y el número de relaciones AS-IS en que se basa; el grosor es proporcional a ese número. Azul: dominios de negocio; violeta: transversales.", 17)

    def bian_after(self, doc, c):
        L = [f"digraph G {{ rankdir=LR; {GV_HEAD}"]
        L.append(f'dom [label="{self.d}\\n{DOM[self.d][2]}" fillcolor="#{TEAL}" color="#{TEAL}" fontcolor="white" fontsize=14 margin="0.25,0.15"];')
        groups = collections.defaultdict(list)
        for s, al, why in DOM[self.d][6]:
            p = BIAN[s]["parents"]
            groups[(p[-1], p[0])].append((s, al, why))
        for i, ((area, bd), sds) in enumerate(groups.items()):
            L.append(f'subgraph cluster_{i} {{ label="{esc(area)}  ›  {esc(bd)}" fontname="Carlito" fontsize=11 fontcolor="#{NAVY}" color="#{LINE}" style="rounded,filled" fillcolor="#{LIGHT}";')
            for s, al, why in sds:
                full = al == "FULL"
                L.append(f'"{s}" [label=<<b>{esc(s)}</b><br/><font point-size="9" color="#{GREY}">{esc(why)} · {al}</font>> fillcolor="#{"FFFFFF"}" color="#{TEAL if full else AMBER}" '
                         f'style="rounded,filled{"" if full else ",dashed"}" penwidth=2];')
            L.append("}")
        for s, al, _ in DOM[self.d][6]:
            L.append(f'dom -> "{s}" [color="#{TEAL if al == "FULL" else AMBER}" style="{"solid" if al == "FULL" else "dashed"}" penwidth=1.6];')
        L.append("}")
        doc.figure(dot(self.w / "bian.png", "\n".join(L)), f"Alineación con {BIAN_VERSION}: Service Domains agrupados por Business Area y Business Domain. "
                   "Línea continua: alineamiento completo (FULL); discontinua: parcial (PARTIAL).", 16)

    def part2(self, doc, c):
        doc.part(2, "Comportamiento funcional", "Qué hace el dominio, quién lo usa y con qué reglas: el comportamiento AS-IS especificado en lenguaje de negocio.",
                 ["Catálogo de funcionalidades, actores y roles", "Procesos y casos de uso", "Requerimientos funcionales (fichas detalladas)", "Reglas de negocio, validaciones y cálculos",
                  "Estados y transiciones", "Datos, eventos, operaciones e integraciones", "Excepciones"])

    def catalog_after(self, doc, c):
        pass

    def integrations_after(self, doc, c):
        cnt = collections.Counter()
        for x in self.in_deps + self.out_deps:
            for s in x["proposed_styles"]:
                cnt[STYLE_ES.get(s, s)] += 1
        doc.figure(PR.donut(self.w / "styles.png", cnt.most_common(), title="Estilos de integración propuestos", center=(str(len(self.in_deps) + len(self.out_deps)), "integraciones")),
                   "Estilos de integración propuestos para las relaciones del dominio. En el AS-IS todas eran llamadas Java en el mismo proceso o tablas compartidas.", 12)

    def part3(self, doc, c):
        doc.part(3, "Calidad, trazabilidad y decisiones", "Cómo se verifica el dominio y cómo cada requisito enlaza con su origen AS-IS y con las decisiones de arquitectura.",
                 ["Criterios de aceptación Given/When/Then", "Escenarios de prueba", "Requisitos no funcionales heredados", "Matriz de trazabilidad", "Decisiones, gaps y cobertura", "Requisitos de soporte"])

    def annex(self, doc, c):
        doc.part("A", "Anexos", "Listado completo de los requisitos AS-IS de los que el dominio es propietario.", ["Anexo — Requisitos heredados como propietario"])

    # ---------------- comportamiento
    def processes(self, doc, c):
        PS.processes_callout(doc, self.S)

    def process(self, doc, c, name, st):
        PS.process(doc, self.S, name, st)

    def usecases_after(self, doc, c):
        PS.usecases(doc, self.S)
        PS.sequences(doc, self.S)

    def events_after(self, doc, c):
        PS.events(doc, self.S, ("DOM-T02 Integración y eventos", "outbox m_external_event · Avro"))

    def states_after(self, doc, c):
        PS.states(doc, self.S)

    def data_after(self, doc, c):
        PS.data(doc, self.S)
        doc.h2("Tablas e información gestionada")

    def trace_after(self, doc, c):
        PS.trace_chart(doc, self.S, c["reqs"], c["covered"], c["tc"])
        doc.figure(PR.donut(self.w / "mapping.png", c["mt"].most_common(), title="Tipo de mapping AS-IS → TO-BE", center=(PS.n(len(c["rs"])), "requisitos"),
                            colors=[TEAL, VIOLET, AMBER, CORAL, BLUE, GREEN]), "PRESERVED: se conserva sin cambios; RELOCATED: cambia sólo el propietario; CONSOLIDATED: se une con equivalentes; "
                   "CROSS_CUTTING: el dominio lo provee y otros lo consumen.", 11)

    def end(self, doc, c):
        n = PS.n
        doc.back_cover([f"{n(len(c['rs']))} requisitos AS-IS trazados a su evidencia en el código",
                        f"{len(c['frs'])} funcionalidades especificadas con datos, reglas, resultado y criterios de aceptación",
                        f"{len(TP.EP[self.d])} operaciones API, {len(TP.EVT[self.d])} eventos y {len([t for t, o in TP.TAB_OWNER.items() if o == self.d])} tablas con propiedad exclusiva",
                        f"Origen: apache/fineract@{COMMIT[:8]} · referencia {BIAN_VERSION} · {TODAY}"])


PLAN = {
    "pre": ["Control documental y versiones", "Resumen ejecutivo"],
    "parts": [
        ("Contexto y alcance del dominio", "Qué es el dominio, qué responsabilidades asume, cómo se alinea con BIAN y de qué aplicaciones AS-IS procede.", [
            ("Identificación y propósito", ["Identificación del dominio", "Descripción funcional", "Propósito"]),
            ("Alcance y responsabilidades", ["Alcance", "Responsabilidades", "Responsabilidades excluidas", "Justificación de límites"]),
            ("Encaje BIAN y origen AS-IS", ["Alineación BIAN", "Aplicaciones AS-IS de origen", "Capacidades heredadas", "Catálogo de funcionalidades"]),
            ("Actores y roles", ["Actores", "Roles"])]),
        ("Comportamiento funcional", "Qué hace el dominio y con qué reglas: el comportamiento AS-IS que el dominio TO-BE debe preservar.", [
            ("Procesos y casos de uso", ["Procesos", "Casos de uso", "Operaciones"]),
            ("Requerimientos funcionales", ["Requerimientos funcionales"]),
            ("Reglas y lógica de negocio", ["Reglas de negocio", "Cálculos", "Estados y transiciones"]),
            ("Validaciones y excepciones", ["Validaciones", "Excepciones"])]),
        ("Datos", "Qué datos gestiona el dominio, cómo se relacionan y qué operaciones los modifican.", [
            ("Datos gestionados", ["Datos gestionados"])]),
        ("Integración, operación y arquitectura", "Cómo colabora el dominio con los demás, qué eventos publica y qué requisitos no funcionales hereda.", [
            ("Integración con otros dominios", ["Integraciones funcionales", "Eventos de negocio", "Requisitos de soporte (otros propietarios)"]),
            ("Requerimientos no funcionales heredados", ["Requerimientos no funcionales heredados"])]),
        ("Verificación y trazabilidad", "Cómo se verifica el dominio, cómo enlaza cada requisito con su origen AS-IS y qué decisiones quedan abiertas.", [
            ("Verificación", ["Criterios de aceptación", "Escenarios de prueba"]),
            ("Trazabilidad y cobertura", ["Matriz de trazabilidad", "Evaluación de cobertura"]),
            ("Decisiones y conocimiento pendiente", ["Decisiones y propuestas", "Knowledge gaps"])])],
    "annex": ("Requisitos heredados", "Listado completo de los requisitos AS-IS de los que el dominio es propietario.", [
        ("Requisitos heredados como propietario", ["Anexo — Requisitos heredados como propietario"])]),
}


HOOKS = ("front", "identity_after", "bian_after", "part2", "catalog_after", "processes", "process", "usecases_after", "events_after", "states_after", "data_after",
         "integrations_after", "part3", "trace_after", "annex", "end")


def build(d, outdir=None, pdfdir=None):
    """Genera el DOCX (en el repositorio por defecto) repitiendo la paginación hasta que el índice es estable; el PDF queda en pdfdir."""
    out = Path(outdir) / f"SDD-FUNCIONAL-{d}.docx" if outdir else TOBE / domain_folder(d) / f"SDD-FUNCIONAL-{d}.docx"
    pdfdir = Path(pdfdir or Path.home() / "work" / "sdd-premium" / "pdf")
    pdfdir.mkdir(parents=True, exist_ok=True)
    work = Path.home() / "work" / "sdd-premium" / "_assets" / d
    V = Visuals(d, work)
    hooks = {k: getattr(V, k) for k in HOOKS}
    toc = {}
    for _ in range(3):
        fac = lambda t, s, m: PR.PremiumDoc(t, s, m, code=d, name=DOM[d][2], kind="SDD funcional TO-BE", accent=TEAL, workdir=work, toc_pages=toc,
                                            tagline="Especificación funcional inspirada en BIAN, derivada del análisis del código de Apache Fineract", plan=PLAN)
        doc = X.functional(d, factory=fac, hooks=hooks, out_path=out)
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
    for d in args or [x[0] for x in DOMAINS]:
        print(build(d, outdir), flush=True)
