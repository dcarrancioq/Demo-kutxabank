"""bian-reference.md and README.md for the TO-BE folder."""
import collections
import json

import tobe_model as T
from tobe_model import DOM, DOMAINS, BIAN, BIAN_VERSION, BIAN_URL, domain_folder
from common import COMMIT, TOBE, TODAY, WORK

SOURCES = ["models_data.js", "all_objects_data_mapping.js", "all_objects_on_views.js", "view_51891_data.js", "views/view_51891.html", "js/object.js", "js/insite.js"]


def bian_reference():
    m = json.load(open(WORK / "bian_matrix.json"))
    c = collections.Counter(x["stereotype"] for x in m)
    used = {s for d in DOMAINS for s, _, _ in d[6]}
    L = ["# Referencia BIAN — propuesta TO-BE Fineract", "", f"- Versión: **{BIAN_VERSION}**", f"- Portal: {BIAN_URL}", f"- Fecha de consulta: {TODAY}",
         "- Ficheros del portal leídos: " + ", ".join(f"`{s}`" for s in SOURCES),
         f"- Vista matriz extraída: {c['BusinessArea']} Business Areas, {c['BusinessDomain']} Business Domains, {c['ServiceDomain']} Service Domains.", "",
         "## Reglas aplicadas", "",
         "- Business Area, Business Domain y Service Domain se tratan como niveles distintos.",
         "- Sólo se usan nombres de Service Domain presentes en la exportación oficial; cada uso se verifica por script (tobe_model.py).",
         "- Los nombres de los dominios TO-BE (DOM-Fxx/DOM-Txx) son **agrupaciones propias**, no nombres BIAN.",
         "- No se crea un dominio por Service Domain ni se crean funciones sin evidencia AS-IS (ADR-010).",
         "- Un dominio no equivale a microservicio, repositorio o despliegue (ADR-001).",
         "- Service Operations: no se asignan operaciones oficiales BIAN; las operaciones se derivan de las APIs heredadas.",
         "- `Party Reference Data Directory` aparece en la exportación de modelos pero sin estereotipo en la vista matriz; se usa con alineamiento PARTIAL y esta salvedad.", "",
         "## Service Domains utilizados", "", "| Service Domain | Business Domain | Business Area | Dominios TO-BE |", "|---|---|---|---|"]
    for s in sorted(used):
        p = BIAN[s]["parents"]
        L.append(f"| {s} | {p[0]} | {p[-1]} | {', '.join(d[0] for d in DOMAINS if any(x[0] == s for x in d[6]))} |")
    L += ["", "## Áreas BIAN sin dominio TO-BE (sin evidencia AS-IS)", "", "- Tarjetas (Cards), Trade Banking/comercio exterior, Wholesale Trading, Market Operations, rails de pago SEPA/SWIFT/RTGS.",
          "- Motivo: la iteración 3 del descubrimiento no encontró evidencia en Fineract (ver ../findings as-is_fineract/banking-capability-coverage.csv).", ""]
    (TOBE / "bian-reference.md").write_text("\n".join(L), encoding="utf-8")


def readme():
    cov = json.load(open(TOBE / "modernization-coverage.json"))
    L = ["# Dominios TO-BE — Apache Fineract (inspirado en BIAN)", "",
         f"Propuesta de dominios TO-BE construida a partir de los {cov['as_is_requirements']} requisitos AS-IS de [../findings as-is_fineract](../findings%20as-is_fineract/README.md) "
         f"(apache/fineract@`{COMMIT}`), con referencia {BIAN_VERSION}. Todo está en estado **PROPOSED**; nada se ha implementado.", "",
         "| Indicador | Valor |", "|---|---|", f"| Dominios | {cov['domains']} |", f"| Requisitos AS-IS mapeados | {cov['mapped_requirements']}/{cov['as_is_requirements']} |",
         f"| Requisitos sin asignar | {cov['unassigned']} |", f"| Filas de mapping (muchos-a-muchos) | {cov['mapping_rows']} |",
         f"| Pendientes de aprobación | {cov['pending_approval']} |", f"| Candidatos a retirada | {cov['retirement_candidates']} |",
         f"| Requisitos TO-BE funcionales / técnicos | {cov['functional_requirements']} / {cov['technical_requirements']} |", "",
         "## Navegación", "", "- [Landscape TO-BE interactivo](to-be-landscape.html) · [Progreso](modernization-progress.html) · [Quality gate](quality-gate.md)",
         "- [Referencia BIAN](bian-reference.md) · [Decisiones](architecture-decisions.md)",
         "- Registros: [dominios](domain-inventory.csv) · [mapping BIAN](domain-mapping.csv) · [trazabilidad AS-IS→TO-BE](as-is-to-to-be-traceability.csv) · "
         "[requisitos](requirements-master.jsonl) · [dependencias](domain-dependencies.json) · [integraciones](integration-master.json) · "
         "[ownership de datos](data-ownership-matrix.csv) · [sin asignar](unassigned-requirements.csv) · [cobertura](modernization-coverage.json)", "",
         "## Dominios", "", "| ID | Dominio | Tipo | Aplicaciones AS-IS | Service Domains BIAN |", "|---|---|---|---|---|"]
    for d in DOMAINS:
        L.append(f"| [{d[0]}]({domain_folder(d[0])}/README.md) | {d[2]} | {d[3]} | {', '.join(d[5])} | {', '.join(f'{s} ({al})' for s, al, _ in d[6])} |")
    L += ["", "## Tipos de mapping", "", "| Tipo | Requisitos (rol propietario) |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in sorted(cov["mapping_types_owner"].items(), key=lambda x: -x[1])]
    L += ["", "Roles: OWNER (propietario), ORCHESTRATOR, PARTICIPANT y CONSUMER. Un requisito tiene exactamente un propietario y cero o más roles de soporte.",
          "PENDING_MAPPING: 0 requisitos. Las retiradas, divisiones y sustituciones técnicas tienen `approval_status = PENDING_APPROVAL`.", ""]
    (TOBE / "README.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    bian_reference()
    readme()
    print("ok")
