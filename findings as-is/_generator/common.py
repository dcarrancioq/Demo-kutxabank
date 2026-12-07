"""Utilidades comunes del generador del assessment (no modifica código fuente)."""
import json, csv, os, re, subprocess, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASIS = ROOT / "findings as-is"
TOBE = ROOT / "dominios to-be"
GEN = ASIS / "_generator"
REPO_URL = "https://github.com/dcarrancioq/Demo-kutxabank"
COMMIT = "043a6487905c39eeaedd5131999a723f409b34e1"
BRANCH = "main"
TODAY = datetime.date.today().isoformat()
SEEDS = ["api-gateway-config", "esb-orquestacion-soa", "infra-observabilidad-iac"]
DOCS = ["docs-arquitectura-funcional"]
UPSTREAM_DIRS = {"Bank-of-Z", "mifos-mobile", "web-app", "ghostfolio", "bank-of-anthos", "bigcapital", "espocrm",
                 "camel-examples", "debezium-examples", "paperless-ngx", "fineract", "hyperswitch", "prowide-iso20022",
                 "keycloak", "OpenMetadata", "Strata", "ballerine", "flowable-engine", "xs2a", "jPOS",
                 "aws-mainframe-modernization-carddemo", "quickfixj", "watchman"}
EXCLUDE_TOP = {".git", "findings as-is", "dominios to-be"}

def permalink(path, start=None, end=None):
    u = f"{REPO_URL}/blob/{COMMIT}/{path}"
    if start:
        u += f"#L{start}" + (f"-L{end}" if end and end != start else "")
    return u

def wjson(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

def rjson(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))

def wjsonl(p, rows):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

def rjsonl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]

def wcsv(p, rows, fields=None):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    rows = list(rows)
    if fields is None:
        fields = []
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})

def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")

def app_folder(app):
    return ASIS / f"{app['id']}-{slug(app['name'])}"

def esc(s):
    import html
    return html.escape(str(s if s is not None else ""))
