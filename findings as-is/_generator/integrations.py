"""Inventario de integraciones, dependencias, entidades de datos y jobs desde configuración y código propio."""
import re, xml.etree.ElementTree as ET
from common import *
from banking_descriptors import registry, descriptor_files, parse_descriptor, REGISTRY

def main():
    apps = rjson(GEN / "_work/apps.json"); evid = rjson(GEN / "_work/evidence.json")
    fid = {a["folder"]: a["id"] for a in apps}
    def ev_for(path, line):
        for e in evid:
            if e["path"] == path and e["line_start"] == line:
                return e["id"]
        return None
    def line_of(path, needle, start=1):
        for i, l in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
            if i >= start and needle in l:
                return i
        return None
    ints = []
    def add(src, tgt, protocol, mechanism, path, line, detail, status="CONFIRMED", direction="OUTBOUND", sync="UNKNOWN", contract=None, extra=None):
        r = {"id": None, "source": src, "source_id": fid.get(src, "EXTERNAL/NOT_ACCESSIBLE"), "target": tgt,
             "target_id": fid.get(tgt, "EXTERNAL/NOT_ACCESSIBLE"), "protocol": protocol, "mechanism": mechanism, "direction": direction,
             "sync_mode": sync, "detail": detail, "contract": contract, "evidence_path": path, "evidence_line": line,
             "evidence_id": ev_for(path, line), "permalink": permalink(path, line), "status": status}
        if extra: r.update(extra)
        ints.append(r)
    # 1 Kong
    kp = "api-gateway-config/kong-declarative.yaml"; kl = (ROOT / kp).read_text(encoding="utf-8").splitlines()
    svc = None
    for i, l in enumerate(kl, 1):
        m = re.match(r"\s*- name: ([\w-]+)$", l)
        if m and i + 1 <= len(kl) and "url:" in kl[i]:
            svc = (m.group(1), kl[i].split("url:")[1].strip(), i)
        m2 = re.search(r'paths: \[(.*)\]', l)
        if m2 and svc:
            tgt = re.search(r"//([\w-]+)\.internal", svc[1]).group(1)
            add("api-gateway-config", tgt, "HTTP", "API Gateway route (Kong)", kp, i, f"Servicio Kong `{svc[0]}` → {svc[1]} rutas {m2.group(1)}", sync="SYNC",
                extra={"route_paths": m2.group(1)})
    # 2 ESB
    ep = "esb-orquestacion-soa/routes/esb-routing-table.xml"; root = ET.parse(ROOT / ep).getroot()
    for r in root.iter("route"):
        rid = r.get("id"); ln = line_of(ep, f'id="{rid}"'); t = r.find("target")
        enabled = r.get("enabled", "true") != "false"
        st = "CONFIRMED" if enabled else "CONFIRMED_DISABLED"
        attrs = ", ".join(f"{k}={v}" for k, v in t.attrib.items())
        for s in [x.strip() for x in (r.findtext("source") or "").split(",") if x.strip()]:
            add(s, "esb-orquestacion-soa", r.get("protocol"), "ESB inbound (routing table)", ep, ln + 1, f"Ruta {rid}: {s} → ESB", st, sync="UNKNOWN", extra={"route_id": rid})
        add("esb-orquestacion-soa", t.get("repo"), r.get("protocol"), "ESB route", ep, ln + 2, f"Ruta {rid} → {attrs}", st, extra={"route_id": rid})
    # 3 Topics
    tp = "event-streaming-platform/topics/topics-registry.yaml"; tl = (ROOT / tp).read_text(encoding="utf-8").splitlines()
    cur = prod = None; mode = None
    for i, l in enumerate(tl, 1):
        m = re.search(r"- name: (bank\.[\w.-]+)", l)
        if m: cur, mode = (m.group(1), i), None
        m = re.search(r"producer: ([\w-]+)", l)
        if m and cur:
            add(m.group(1), "event-streaming-platform", "Kafka", "Event publish", tp, i, f"Produce en tópico `{cur[0]}`", sync="ASYNC", extra={"topic": cur[0]})
        if "consumers:" in l: mode = "c"
        m = re.match(r"\s+- ([\w-]+)$", l)
        if m and mode == "c" and cur:
            add("event-streaming-platform", m.group(1), "Kafka", "Event subscribe", tp, i, f"{m.group(1)} consume `{cur[0]}`", sync="ASYNC", extra={"topic": cur[0]})
    # 4 MFT
    mp = "transferencia-ficheros-mft/jobs/mft-routes.yaml"; ml = (ROOT / mp).read_text(encoding="utf-8").splitlines()
    for i, l in enumerate(ml, 1):
        m = re.search(r"- id: ([\w-]+)", l)
        if m:
            src = re.search(r"source: ([\w-]+):(\S+)", ml[i]).groups(); tgt = re.search(r"target: ([\w-]+):(\S+)", ml[i + 1]).groups()
            sch = next((re.search(r'schedule: "(.+)"', x).group(1) for x in ml[i:i + 4] if "schedule" in x), None)
            proto = next((x.split(":")[1].strip() for x in ml[i:i + 4] if "protocol:" in x), "MFT")
            add(src[0], tgt[0], proto, "Transferencia de ficheros (MFT)", mp, i, f"{m.group(1)}: {src[0]}:{src[1]} → {tgt[0]}:{tgt[1]} schedule={sch}", sync="BATCH",
                extra={"job_id": m.group(1), "schedule": sch})
    # 5 JCL
    jp = "core-bancario-cobol/jcl/JCLEOD01.jcl"
    for i, l in enumerate((ROOT / jp).read_text(encoding="utf-8").splitlines(), 1):
        m = re.search(r"SEND (\S+) TO ([\w-]+):(\S+)", l)
        if m: add("core-bancario-cobol", m.group(2), "MFT", "JCL MFTXFER", jp, i, f"Dataset {m.group(1)} → {m.group(2)}:{m.group(3)}", sync="BATCH", extra={"job_id": "JCLEOD01"})
    # 6 Debezium
    dp = "event-streaming-platform/connectors/debezium-core-db2.json"
    add("core-bancario-cobol", "event-streaming-platform", "CDC (Debezium DB2)", "Change Data Capture", dp, 8, "Tablas CORE.CUENTAS_SALDOS, CORE.MOVIMIENTOS_DIA, CORE.HIPOTECAS_MAESTRO → prefijo bank.core", sync="ASYNC")
    # 7 code constants (URL / file routes / repo lists)
    seen = {(x["source"], x["target"]) for x in ints}
    descs = set(descriptor_files())
    cfgpaths = {kp, ep, tp, mp, jp, dp} | descs
    for e in evid:
        if e["path"] in cfgpaths or e["app_folder"] in ("docs-arquitectura-funcional",) or e["path"].endswith(("README.md", ".md")):
            continue
        src = e["app_folder"]
        if src == "infra-observabilidad-iac" and "cmdb" in e["path"]:
            continue
        targets = set(e["refs"]) - {src}
        for m in re.finditer(r"//([\w-]+)\.internal", e["snippet"]):
            if m.group(1) in fid: targets.add(m.group(1))
        for t in sorted(targets):
            sn = e["snippet"]
            proto = ("HTTP" if "http://" in sn else "HTTPS" if "https://" in sn else "TCP" if "tcp://" in sn else
                     "MQ" if "MQ." in sn else "MFT/fichero" if re.search(r":/[\w]", sn) and "http" not in sn else
                     "Kafka" if "bank." in sn else "UNKNOWN")
            low = sn.lower()
            direction = "INBOUND" if re.search(r"upstream_sources|sources\s*=|source[s_]|consumers =|mdm_source|feature_source|data_source|datasources|fuente|ingest", low) and not re.search(r"downstream|targets|sink", low) else "OUTBOUND"
            if re.search(r"upstreams = \[|UPSTREAMS = \[", sn): direction = "INBOUND"
            if re.search(r"CONSUMERS", sn): direction = "OUTBOUND"
            s, tg = (t, src) if direction == "INBOUND" else (src, t)
            st = "CONFIRMED" if proto != "UNKNOWN" else "INFERRED"
            add(s, tg, proto, "Constante/configuración en código propio", e["path"], e["line_start"], sn[:160], st,
                direction="OUTBOUND", sync="UNKNOWN", extra={"declared_in": src, "duplicate_of_config": (s, tg) in seen})
    # 8 documented matrix
    dm = "docs-arquitectura-funcional/01-matriz-integraciones-y-desfases.md"
    for i, l in enumerate((ROOT / dm).read_text(encoding="utf-8").splitlines(), 1):
        if l.startswith("| `"):
            cols = [c.strip() for c in l.strip("|").split("|")]
            srcs = re.findall(r"`([\w-]+)`", cols[0]); tg = re.findall(r"`([\w-]+)`", cols[1])
            for s in srcs:
                for t in tg:
                    codeok = any(x["source"] == s and x["target"] == t and x["mechanism"] != "Documentación" for x in ints) or \
                             (t == "esb-orquestacion-soa" or s == "esb-orquestacion-soa")
                    inferred = (not codeok and t == "api-gateway-config" and any(e["app_folder"] == s and "/api/v2/" in e["snippet"] for e in evid))
                    add(s, t, cols[2], "Documentación", dm, i, f"Documentado: {cols[3]}" + (" — el código usa https://api.banco-tradicional.local/api/v2/mobile, que coincide con la ruta Kong `/api/v2/mobile` (inferencia, confianza media)" if inferred else ""),
                        "CONFIRMED" if codeok else "INFERRED" if inferred else "CONFLICTING", sync="UNKNOWN",
                        extra={"doc_vs_code": "COINCIDE" if codeok else "COINCIDE_INFERIDO" if inferred else "SOLO_DOCUMENTADO"})
    # 9 descriptores de integración bancaria en código propio inyectado en los componentes upstream
    def sync_of(proto):
        p = (proto or "").upper()
        return ("ASYNC" if re.search(r"KAFKA|MQ|CDC|SSE|WEBSOCKET|PUSH|EVENT", p) else "BATCH" if re.search(r"SFTP|MFT|BATCH|FICHERO|FILE", p)
                else "SYNC" if re.search(r"REST|HTTP|SOAP|OIDC|SAML|CICS|GRPC|FIX|ISO|PKCS|JDBC|SQL|LDAP|TCP|SCA|JSON", p) else "UNKNOWN")
    code_pairs = set()
    for path in sorted(descs):
        src = path.split("/")[0]
        for direction, peer, proto, endp, purp, ln in parse_descriptor(path, fid):
            s_, t_ = (src, peer) if direction == "OUTBOUND" else (peer, src)
            code_pairs.add((s_, t_, direction, src))
            add(s_, t_, proto or "UNKNOWN", "Descriptor de integración en código (inyectado en componente upstream)", path, ln,
                f"{'Saliente' if direction == 'OUTBOUND' else 'Entrante'} declarado por {src}: {proto} {endp or ''} — {purp or ''}".strip(),
                sync=sync_of(proto), direction=direction,
                extra={"declared_in": src, "endpoint": endp, "purpose": purp, "duplicate_of_config": (s_, t_) in seen})
    # 10 registro CMDB de integraciones bancarias
    _, reg = registry()
    for x in reg:
        s_, t_ = (x["app"], x["peer"]) if x["direction"] == "OUTBOUND" else (x["peer"], x["app"])
        incode = (s_, t_, x["direction"], x["app"]) in code_pairs
        add(s_, t_, x["protocol"] or "UNKNOWN", "Registro CMDB de integraciones", REGISTRY, x["line"],
            f"CMDB: {x['app']} ({x['upstream_repo']}) {'→' if x['direction'] == 'OUTBOUND' else '←'} {x['peer']} [{x['protocol']}] {x.get('endpoint') or ''} — {x['purpose'] or ''}".strip(),
            "CONFIRMED" if incode else "CONFLICTING", sync=sync_of(x["protocol"]), direction=x["direction"],
            extra={"declared_in": x["app"], "endpoint": x.get("endpoint"), "purpose": x["purpose"],
                   "registry_vs_code": "COINCIDE" if incode else "SOLO_REGISTRO", "code_file": x["file"]})
    # simetría: cada extremo debería declarar la relación
    decl = {}
    for r in ints:
        if r["mechanism"].startswith("Descriptor"):
            decl.setdefault((r["source"], r["target"]), set()).add(r["declared_in"])
    for r in ints:
        if r["mechanism"].startswith("Descriptor"):
            other = r["target"] if r["declared_in"] == r["source"] else r["source"]
            r["counterpart_declared"] = other in decl[(r["source"], r["target"])] if other in fid else None
    for n, r in enumerate(ints, 1):
        r["id"] = f"IF-{n:04d}"
    wcsv(ASIS / "dependency-declaration-consistency.csv",
         [{"integration_id": r["id"], "source": r["source"], "target": r["target"], "declared_in": r["declared_in"], "protocol": r["protocol"],
           "counterpart": r["target"] if r["declared_in"] == r["source"] else r["source"], "counterpart_declared": r["counterpart_declared"],
           "evidence_path": r["evidence_path"], "evidence_line": r["evidence_line"], "permalink": r["permalink"]}
          for r in ints if r["mechanism"].startswith("Descriptor")])
    wjson(GEN / "_work/integrations.json", ints)
    deps = {}
    for r in ints:
        if r["status"] == "CONFIRMED_DISABLED": continue
        k = (r["source"], r["target"])
        d = deps.setdefault(k, {"source": r["source"], "source_id": r["source_id"], "target": r["target"], "target_id": r["target_id"], "protocols": set(), "integration_ids": [], "status": set()})
        d["protocols"].add(r["protocol"]); d["integration_ids"].append(r["id"]); d["status"].add(r["status"])
    dl = []
    for d in deps.values():
        d["protocols"] = sorted(d["protocols"]); st = d.pop("status")
        d["status"] = "CONFIRMED" if "CONFIRMED" in st else sorted(st)[0]; dl.append(d)
    wjson(GEN / "_work/dependencies.json", dl)
    print("integrations", len(ints), "deps", len(dl))

if __name__ == "__main__":
    main()
