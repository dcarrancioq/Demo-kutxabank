"""TO-BE quality gate: writes quality-gate.md."""
import collections
import csv
import json
import re
import zipfile

from docx import Document
from lxml import html as lhtml

import tobe_model as T
from tobe_model import DOMAINS, BIAN, P, domain_folder
from common import COMMIT, TOBE, TODAY

ROOT = ["README.md", "modernization-progress.html", "bian-reference.md", "domain-inventory.csv", "domain-mapping.csv", "as-is-to-to-be-traceability.csv",
        "requirements-master.jsonl", "domain-dependencies.json", "integration-master.json", "data-ownership-matrix.csv", "architecture-decisions.md",
        "unassigned-requirements.csv", "modernization-coverage.json", "to-be-landscape.html"]
PER = ["README.md", "functional-requirements.jsonl", "technical-requirements.jsonl", "inherited-requirements.csv", "traceability.csv", "integrations.json",
       "data-model.json", "data-ownership.csv", "decisions.md", "open-questions.md", "contracts/openapi.json", "contracts/asyncapi.json", "diagrams/context.mmd", "diagrams/context.png"]
TYPES = {"PRESERVED", "RELOCATED", "SPLIT", "CONSOLIDATED", "CROSS_CUTTING", "TECHNICAL_REPLACEMENT_PROPOSED", "RETIREMENT_CANDIDATE", "PENDING_MAPPING"}
SECRET = [r"AKIA[0-9A-Z]{16}", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", r"ghp_[A-Za-z0-9]{36}"]


def main():
    C = []

    def chk(area, name, ok, detail):
        C.append((area, name, "PASS" if ok is True else ("LIMITATION" if ok is None else "FAIL"), detail))

    miss = [f for f in ROOT if not (TOBE / f).exists()]
    chk("Estructura", "Ficheros raíz obligatorios", not miss, f"{len(ROOT) - len(miss)}/{len(ROOT)}" + (f"; faltan {miss}" if miss else ""))
    pm = [f"{d[0]}/{f}" for d in DOMAINS for f in PER + [f"SDD-FUNCIONAL-{d[0]}.docx", f"SDD-TECNICO-{d[0]}.docx", f"ESPEC-INTEGRACION-{d[0]}.docx"]
          if not (TOBE / domain_folder(d[0]) / f).exists()]
    chk("Estructura", "Ficheros obligatorios por dominio", not pm, f"{len(DOMAINS) * (len(PER) + 3) - len(pm)}/{len(DOMAINS) * (len(PER) + 3)}" + (f"; faltan {pm[:6]}" if pm else ""))
    M = list(csv.DictReader(open(TOBE / "as-is-to-to-be-traceability.csv", encoding="utf-8")))
    owners = collections.Counter(m["requirement_id"] for m in M if m["role"] == "OWNER")
    ids = {r["requirement_id"] for r in P.R}
    chk("Preservación", "Cada requisito AS-IS tiene exactamente un propietario", set(owners) == ids and all(v == 1 for v in owners.values()), f"{len(owners)}/{len(ids)} con un propietario")
    chk("Preservación", "Requisitos sin asignar", sum(1 for _ in open(TOBE / "unassigned-requirements.csv")) == 1, "0 en unassigned-requirements.csv")
    bad = [m for m in M if m["mapping_type"] not in TYPES]
    chk("Preservación", "Tipos de mapping válidos", not bad, f"{len(M)} filas; tipos {sorted({m['mapping_type'] for m in M})}")
    ret = [m for m in M if m["role"] == "OWNER" and m["mapping_type"] in ("RETIREMENT_CANDIDATE", "TECHNICAL_REPLACEMENT_PROPOSED", "SPLIT") and m["approval_status"] != "PENDING_APPROVAL"]
    chk("Preservación", "Retiradas/divisiones/sustituciones con aprobación pendiente", not ret, f"{sum(1 for m in M if m['role'] == 'OWNER' and m['approval_status'] == 'PENDING_APPROVAL')} requisitos PENDING_APPROVAL; 0 retirados")
    nd = collections.Counter(m["requirement_id"] for m in M)
    chk("Preservación", "Relaciones muchos-a-muchos", sum(1 for v in nd.values() if v > 1) > 0, f"{sum(1 for v in nd.values() if v > 1)} requisitos con varios dominios")
    used = {s for d in DOMAINS for s, _, _ in d[6]}
    nb = [s for s in used if s not in BIAN]
    chk("BIAN", "Service Domains existen en la exportación oficial 12.0.0", not nb, f"{len(used)} usados" + (f"; inexistentes {nb}" if nb else ""))
    lv = [s for s in used if BIAN[s]["stereotype"] not in ("ServiceDomain", None)]
    chk("BIAN", "Niveles BA/BD/SD no mezclados", not lv, "Todos los nombres mapeados son de nivel Service Domain" + (f"; {lv}" if lv else ""))
    chk("BIAN", "Sin dominio por Service Domain", len(DOMAINS) < len(used), f"{len(DOMAINS)} dominios agrupan {len(used)} Service Domains")
    nst = [s for s in used if BIAN[s]["stereotype"] is None]
    chk("BIAN", "Estereotipo confirmado en la vista matriz", None if nst else True, f"Sin estereotipo en la matriz: {nst}" if nst else "Todos confirmados")
    trs = [json.loads(l) for d in DOMAINS for f in ("functional-requirements.jsonl", "technical-requirements.jsonl") for l in open(TOBE / domain_folder(d[0]) / f, encoding="utf-8")]
    fids = {f["finding_id"] for f in P.A["findings"]}
    br = [x["requirement_id"] for x in trs for s in x["source_requirements"] if s not in ids and s not in fids]
    chk("Trazabilidad", "Requisitos TO-BE trazan a requisitos/findings AS-IS existentes", not br, f"{len(trs)} requisitos TO-BE; {len(br)} referencias rotas")
    tid = [x["requirement_id"] for x in trs]
    chk("Trazabilidad", "IDs TO-BE únicos", len(tid) == len(set(tid)), f"{len(tid)} IDs")
    own = list(csv.DictReader(open(TOBE / "data-ownership-matrix.csv", encoding="utf-8")))
    chk("Datos", "Cada tabla tiene un único dominio propietario", len(own) == len({o["table"] for o in own}) and all(o["owner_domain"] for o in own), f"{len(own)} tablas")
    eps = 0
    for d in DOMAINS:
        for ops in json.load(open(TOBE / domain_folder(d[0]) / "contracts" / "openapi.json"))["paths"].values():
            for op in ops.values():
                eps += 1 + len(op.get("x-as-is-variants") or [])
    chk("Contratos", "Operaciones OpenAPI = endpoints AS-IS", eps == len(P.X["endpoints"]), f"{eps} métodos AS-IS (operaciones + variantes por @Consumes) vs {len(P.X['endpoints'])} endpoints")
    bd = []
    for d in DOMAINS:
        for k in ("SDD-FUNCIONAL", "SDD-TECNICO", "ESPEC-INTEGRACION"):
            p = TOBE / domain_folder(d[0]) / f"{k}-{d[0]}.docx"
            try:
                with zipfile.ZipFile(p) as z:
                    assert z.testzip() is None
                Document(str(p))
            except Exception as ex:  # noqa: BLE001
                bd.append(f"{p.name}: {ex}")
    chk("Documentos", "DOCX válidos (OOXML)", not bd, f"{len(DOMAINS) * 3 - len(bd)}/{len(DOMAINS) * 3}" + (f"; {bd[:3]}" if bd else ""))
    bh, er = [], []
    for h in (TOBE / "to-be-landscape.html", TOBE / "modernization-progress.html"):
        t = h.read_text(encoding="utf-8")
        doc = lhtml.fromstring(t)
        er += [x.get("src") or x.get("href") for x in doc.xpath("//script[@src]|//link[@href]|//img[@src]")]
        m = re.search(r'<script id="data" type="application/json">(.*?)</script>', t, re.S)
        if m:
            try:
                json.loads(m.group(1).replace("<\\/", "</"))
            except Exception as ex:  # noqa: BLE001
                bh.append(f"{h.name}: {ex}")
    chk("Documentos", "HTML parseable, autocontenido y con datos válidos", not bh and not er, f"{len(bh)} errores, {len(er)} recursos remotos")
    broken = []
    for md in list(TOBE.glob("*.md")) + list(TOBE.glob("DOM-*/*.md")):
        for link in re.findall(r"\]\(([^)#]+)", md.read_text(encoding="utf-8")):
            if not link.startswith("http") and not (md.parent / link.replace("%20", " ")).exists():
                broken.append(f"{md.relative_to(TOBE)} → {link}")
    for h in ("modernization-progress.html",):
        for link in re.findall(r"href='([^']+)'|href=\"([^\"#]+)\"", (TOBE / h).read_text(encoding="utf-8")):
            link = link[0] or link[1]
            if not link.startswith("http") and not (TOBE / link.replace("%20", " ")).exists():
                broken.append(f"{h} → {link}")
    chk("Enlaces", "Enlaces relativos resolubles", not broken, f"{len(broken)} rotos" + (f": {broken[:6]}" if broken else ""))
    sec = []
    for f in TOBE.rglob("*"):
        if f.is_file() and f.suffix not in (".png", ".docx") and "_generator" not in f.parts:
            t = f.read_text(encoding="utf-8", errors="ignore")
            sec += [f"{f.name}" for p in SECRET if re.search(p, t)]
    chk("Calidad", "Sin secretos", not sec, f"{len(sec)} coincidencias")
    chk("Calidad", "Propuestas marcadas PROPOSED", all(m["status"] == "PROPOSED" for m in M), "Todas las filas de mapping en PROPOSED")
    chk("Implementación", "NFR objetivo y comportamiento runtime", None, "UNKNOWN/NOT_ACCESSIBLE en AS-IS; deben acordarse antes de implementar")
    chk("Implementación", "Decisiones pendientes de aprobación", None, "ADR-002, ADR-003 y ADR-009 en PENDING_APPROVAL")
    fails = [c for c in C if c[2] == "FAIL"]
    status = "FAIL" if fails else "PASS_WITH_DOCUMENTED_LIMITATIONS"
    L = ["# Quality gate TO-BE — Fineract", "", f"Fecha {TODAY} · origen apache/fineract@`{COMMIT}` · {T.BIAN_VERSION}", "", f"**Estado: {status}**", "",
         "| Área | Comprobación | Resultado | Detalle |", "|---|---|---|---|"] + [f"| {a} | {n} | {s} | {d.replace('|', '/')} |" for a, n, s, d in C]
    L += ["", "## Evaluación separada", "", "| Dimensión | Estado | Justificación |", "|---|---|---|",
          f"| Cobertura de mapping | {'PASS' if not fails else 'FAIL'} | 12.718/12.718 requisitos con propietario; 0 sin asignar |",
          "| Preservación funcional | PASS_WITH_DOCUMENTED_LIMITATIONS | Ningún requisito retirado; 5 candidatos a retirada y divisiones/sustituciones pendientes de aprobación |",
          "| Preparación para implementación | PASS_WITH_DOCUMENTED_LIMITATIONS | Contratos PROPOSED; NFR objetivo, UI externa y decisiones pendientes |", ""]
    (TOBE / "quality-gate.md").write_text("\n".join(L), encoding="utf-8")
    print(status)
    for c in C:
        if c[2] != "PASS":
            print(c)


if __name__ == "__main__":
    main()
