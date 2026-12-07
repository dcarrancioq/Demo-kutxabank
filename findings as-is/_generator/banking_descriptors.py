"""Extracción de dependencias declaradas en los descriptores sintéticos de integración bancaria
y en el registro CMDB `infra-observabilidad-iac/cmdb/banking-integrations-registry.json`."""
import json, re
from common import ROOT

REGISTRY = "infra-observabilidad-iac/cmdb/banking-integrations-registry.json"
Q = re.compile(r"[\"']([^\"']*)[\"']")

def registry():
    p = ROOT / REGISTRY
    if not p.exists():
        return None, []
    txt = p.read_text(encoding="utf-8"); lines = txt.splitlines(); d = json.loads(txt)
    rows, pos = [], 0
    def find(needle):
        nonlocal pos
        for i in range(pos, len(lines)):
            if needle in lines[i]:
                pos = i + 1; return i + 1
        return None
    for a in d.get("applications", []):
        find(f'"integrationFile": "{a["integrationFile"]}"')
        for key, other, kind in (("outbound", "target", "OUTBOUND"), ("inbound", "source", "INBOUND")):
            for x in a.get(key, []):
                ln = find(f'"{other}": "{x[other]}"')
                rows.append({"app": a["app"], "upstream_repo": a.get("upstreamRepo"), "file": a["integrationFile"], "direction": kind,
                             "peer": x[other], "protocol": x.get("protocol"), "endpoint": x.get("endpoint"),
                             "purpose": x.get("purpose") or x.get("contract"), "line": ln})
    return d, rows

def descriptor_files():
    d, _ = registry()
    return sorted({a["integrationFile"] for a in (d or {}).get("applications", [])})

def parse_descriptor(path, apps):
    """Devuelve [(direction, peer, protocol, endpoint, purpose, line)] declarados en el fichero."""
    p = ROOT / path; lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    src = path.split("/")[0]; out, seen = [], set()
    def emit(direction, peer, proto, endp, purp, ln):
        if peer == src or peer not in apps or (direction, peer) in seen: return
        seen.add((direction, peer)); out.append((direction, peer, proto, endp, purp, ln))
    if path.endswith(".json"):
        d = json.loads("\n".join(lines))
        for key, f, kind in (("outboundDependencies", "targetApp", "OUTBOUND"), ("inboundConsumers", "sourceApp", "INBOUND")):
            start = next((i for i, l in enumerate(lines) if f'"{key}"' in l), 0)
            for x in d.get(key, []):
                ln = next((i + 1 for i in range(start, len(lines)) if f'"{f}": "{x[f]}"' in lines[i]), None)
                emit(kind, x[f], x.get("protocol"), x.get("endpoint"), x.get("purpose") or x.get("contract"), ln)
        return out
    mode = None
    for i, l in enumerate(lines, 1):
        u = l.upper()
        m = re.search(r"\*\s+(OUTBOUND|INBOUND)\s+(?:->|<-)\s+([\w-]+)\s+\[([^\]]+)\]\s*(\S+://\S+)?\s*::\s*(.*)$", l)
        if m:
            emit(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5).strip(), i); continue
        if re.search(r"OUTBOUND[_ ]?(DEPENDENC|CALL|CLIENT)|OUTBOUNDDEPENDENC", u.replace(" ", "")) and ("=" in l or ":" in l or "[" in l or "(" in l):
            mode = "OUTBOUND"
        elif re.search(r"INBOUND[_ ]?(CONSUMER|CLIENT|CALLER)|INBOUNDCONSUMER", u.replace(" ", "")) and ("=" in l or ":" in l or "[" in l or "(" in l):
            mode = "INBOUND"
        if not mode:
            continue
        qs = Q.findall(l)
        idx = next((k for k, s in enumerate(qs) if s in apps and s != src), None)
        if idx is None: continue
        rest = [s for s in qs[idx + 1:] if s not in ("protocol", "endpoint", "purpose", "contract", "targetApp", "sourceApp", "target_app", "source_app")]
        endp = next((s for s in rest if "://" in s), None)
        proto = rest[0] if rest else None
        purp = rest[-1] if len(rest) > 1 else None
        emit(mode, qs[idx], proto, endp, purp, i)
    return out
