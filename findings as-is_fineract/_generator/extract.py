"""Deterministic static extraction over the Apache Fineract checkout (read-only).

Produces WORK/extract.json consumed by the discovery, requirements and document generators.
No build, no execution, no network.
"""
import json
import os
import re
import subprocess
from collections import defaultdict, Counter
from pathlib import Path

from lxml import etree

from common import SRC, WORK, app_for_path, app_for_table, redact, wjson

LANG = {".java": "Java", ".groovy": "Groovy", ".gradle": "Gradle (Groovy DSL)", ".kts": "Kotlin script", ".xml": "XML",
        ".properties": "Properties", ".yml": "YAML", ".yaml": "YAML", ".json": "JSON", ".avsc": "Avro schema", ".sql": "SQL",
        ".sh": "Shell", ".py": "Python", ".adoc": "AsciiDoc", ".md": "Markdown", ".feature": "Gherkin", ".ftl": "FreeMarker",
        ".html": "HTML", ".js": "JavaScript", ".css": "CSS", ".txt": "Text", ".mustache": "Mustache", ".jrxml": "JasperReports XML",
        ".prpt": "Pentaho report (binary)", ".xlsx": "Excel (binary)", ".xls": "Excel (binary)", ".png": "Image", ".jpg": "Image",
        ".svg": "SVG", ".jar": "Java archive (binary)", ".bat": "Batch", ".toml": "TOML", ".conf": "Config", ".cfg": "Config",
        ".j2": "Jinja2", ".tf": "Terraform", ".puml": "PlantUML", ".csv": "CSV", ".ts": "TypeScript", ".kt": "Kotlin"}
BINARY = {".jar", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".xlsx", ".xls", ".prpt", ".pdf", ".zip", ".ttf", ".woff", ".woff2", ".p12",
          ".jks", ".keystore", ".der", ".pem", ".crt"}


def sh(cmd):
    return subprocess.run(cmd, shell=True, cwd=SRC, capture_output=True, text=True).stdout


def read(p):
    try:
        return (SRC / p).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def category(path):
    ext = os.path.splitext(path)[1].lower()
    top = path.split("/")[0]
    if ext in BINARY:
        return "binary_artifact"
    if path.startswith(".github/"):
        return "ci_cd_pipeline"
    if "/db/changelog/" in path:
        return "db_migration"
    if top in ("integration-tests", "fineract-e2e-tests-core", "fineract-e2e-tests-runner", "twofactor-tests", "oauth2-tests",
               "oauth2-twofactor-tests", "fineract-command-test", "fineract-testcontainers-support") or "/src/test/" in path \
            or "/src/integrationTest/" in path or "/src/testFixtures/" in path:
        return "test"
    if top == "fineract-doc" or ext in (".md", ".adoc") or path.startswith(("LICENSE", "NOTICE")):
        return "documentation"
    if top == "kubernetes" or "Dockerfile" in path or path.startswith("docker-compose") or "/docker/" in path:
        return "deployment"
    if top in ("buildSrc", "gradle", "config", "fineract-querydsl-gradle-plugin") or ext in (".gradle", ".kts") or path in ("gradlew", "gradlew.bat"):
        return "build"
    if ext == ".avsc":
        return "interface_contract"
    if top in ("fineract-client", "fineract-client-feign") and "/generated/" in path:
        return "generated_code"
    if ext == ".java":
        return "production_code"
    if ext in (".properties", ".yml", ".yaml", ".xml", ".json", ".toml", ".conf"):
        return "configuration"
    if ext in (".sh", ".py", ".bat"):
        return "script"
    return "resource"


# --------------------------------------------------------------------------- inventory
def inventory():
    files = sh("git ls-files").split("\n")
    inv = []
    for p in files:
        if not p:
            continue
        ext = os.path.splitext(p)[1].lower()
        fp = SRC / p
        try:
            size = fp.stat().st_size
        except FileNotFoundError:
            continue
        lines = 0
        if ext not in BINARY and size < 5_000_000:
            try:
                with open(fp, "rb") as f:
                    lines = f.read().count(b"\n")
            except Exception:
                pass
        app, rule = app_for_path(p)
        inv.append({"path": p, "ext": ext or os.path.basename(p), "language": LANG.get(ext, "Other"), "size_bytes": size,
                    "lines": lines, "module": p.split("/")[0] if "/" in p else "(root)", "category": category(p),
                    "app_id": app, "mapping_rule": rule})
    return inv


# --------------------------------------------------------------------------- java helpers
CLASS_RE = re.compile(r"^\s*(?:(?:public|protected|private|abstract|final|static|sealed|non-sealed|strictfp)\s+)*(class|interface|enum|record|@interface)\s+(\w+)")
METHOD_RE = re.compile(r"^\s*(?:(?:public|protected|private|static|final|synchronized|abstract|default|native)\s+)+(?:<[^>]+>\s+)?([\w<>\[\],.? ]+?)\s+(\w+)\s*\(")
STR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')


def strip_line(l):
    """Remove string literals and // comments for brace counting."""
    l = re.sub(r'"(?:[^"\\]|\\.)*"', '""', l)
    l = re.sub(r"'(?:[^'\\]|\\.)'", "''", l)
    i = l.find("//")
    return l[:i] if i >= 0 else l


def block_end(lines, start):
    """Given index of a line that opens (or precedes) a block, return index of its closing line."""
    depth = 0
    opened = False
    in_comment = False
    for i in range(start, min(len(lines), start + 4000)):
        l = lines[i]
        if in_comment:
            if "*/" in l:
                l = l[l.index("*/") + 2:]
                in_comment = False
            else:
                continue
        if "/*" in l and "*/" not in l[l.index("/*"):]:
            l = l[:l.index("/*")]
            in_comment = True
        s = strip_line(l)
        for ch in s:
            if ch == "{":
                depth += 1
                opened = True
            elif ch == "}":
                depth -= 1
                if opened and depth == 0:
                    return i
        if not opened and s.rstrip().endswith(";") and i > start:
            return i
    return start


def balanced_annotation(lines, i):
    """Return (text, last_index) of an annotation starting at line i, joining lines until parens balance."""
    txt = lines[i].strip()
    j = i
    while txt.count("(") > txt.count(")") and j + 1 < len(lines) and j - i < 80:
        j += 1
        txt += " " + lines[j].strip()
    return txt, j


def ann_attr(txt, name):
    m = re.search(name + r'\s*=\s*"((?:[^"\\]|\\.)*)"', txt)
    return m.group(1) if m else None


def first_str(txt):
    m = STR_RE.search(txt)
    return m.group(1) if m else None


class JavaFile:
    __slots__ = ("path", "lines", "text", "package", "classes", "methods", "imports", "app")

    def __init__(self, path):
        self.path = path
        self.text = read(path)
        self.lines = self.text.split("\n")
        m = re.search(r"^package\s+([\w.]+);", self.text, re.M)
        self.package = m.group(1) if m else ""
        self.imports = [(i + 1, mm.group(1)) for i, l in enumerate(self.lines) for mm in [re.match(r"import\s+(?:static\s+)?([\w.]+)", l)] if mm]
        self.classes = []
        self.methods = []
        for i, l in enumerate(self.lines):
            cm = CLASS_RE.match(l)
            if cm and not l.strip().startswith(("*", "//")):
                ext = re.search(r"\bextends\s+([\w.]+)", l + " " + (self.lines[i + 1] if i + 1 < len(self.lines) else ""))
                imp = re.search(r"\bimplements\s+([^{]+)", l + " " + (self.lines[i + 1] if i + 1 < len(self.lines) else ""))
                anns = []
                k = i - 1
                while k >= 0 and (self.lines[k].strip().startswith("@") or self.lines[k].strip().startswith(")") or
                                  (self.lines[k].strip() and not self.lines[k].strip().endswith(("}", ";", "*/")) and k > i - 15 and not self.lines[k].strip().startswith(("import", "package", "*", "/*")))):
                    anns.append(self.lines[k].strip())
                    k -= 1
                self.classes.append({"kind": cm.group(1), "name": cm.group(2), "line": i + 1,
                                     "extends": ext.group(1).split(".")[-1] if ext else None,
                                     "implements": imp.group(1).strip() if imp else "", "annotations": " ".join(reversed(anns))})
            mm = METHOD_RE.match(l)
            if mm and not l.strip().startswith(("*", "//", "return", "new ")) and mm.group(2) not in ("if", "for", "while", "switch", "catch"):
                self.methods.append((i + 1, mm.group(2)))
        self.app = app_for_path(path)[0]

    def enclosing_method(self, line):
        best = None
        for ln, name in self.methods:
            if ln <= line:
                best = (ln, name)
            else:
                break
        return best

    def method_body(self, name_or_line):
        if isinstance(name_or_line, int):
            s = name_or_line - 1
        else:
            cand = [ln for ln, n in self.methods if n == name_or_line]
            if not cand:
                return None
            s = cand[0] - 1
        e = block_end(self.lines, s)
        return s + 1, e + 1, "\n".join(self.lines[s:e + 1])


# --------------------------------------------------------------------------- extraction
def main():
    out = {}
    inv = inventory()
    out["inventory"] = inv
    java_main = [f["path"] for f in inv if f["ext"] == ".java" and f["category"] in ("production_code", "generated_code")]
    java_test = [f["path"] for f in inv if f["ext"] == ".java" and f["category"] == "test"]
    print("java main", len(java_main), "test", len(java_test))
    jfs = {p: JavaFile(p) for p in java_main}

    # ---- constants
    consts = defaultdict(set)
    const_loc = {}
    file_consts = defaultdict(dict)   # path -> {NAME: value}
    class_consts = defaultdict(dict)  # simple class name -> {NAME: value}
    file_aliases = defaultdict(dict)  # path -> {NAME: other constant expression}
    for p, jf in jfs.items():
        cname = jf.classes[0]["name"] if jf.classes else None
        for i, l in enumerate(jf.lines):
            for m in re.finditer(r'\b(?:static\s+final|final\s+static)\s+String\s+(\w+)\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', l):
                consts[m.group(1)].add(m.group(2))
                const_loc.setdefault(m.group(1), (p, i + 1))
                file_consts[p].setdefault(m.group(1), m.group(2))
                if cname:
                    class_consts[cname].setdefault(m.group(1), m.group(2))
            for m in re.finditer(r'\b(?:static\s+final|final\s+static)\s+String\s+(\w+)\s*=\s*([A-Za-z_][\w.]*)\s*;', l):
                file_aliases[p].setdefault(m.group(1), m.group(2))
            # interface constants: String X = "..."
            if jf.classes and jf.classes[0]["kind"] == "interface":
                for m in re.finditer(r'^\s*String\s+(\w+)\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', l):
                    consts[m.group(1)].add(m.group(2))
                    file_consts[p].setdefault(m.group(1), m.group(2))
                    if cname:
                        class_consts[cname].setdefault(m.group(1), m.group(2))
            for m in re.finditer(r'^\s*(\w+)\("((?:[^"\\]|\\.)*)"', l):  # enum constants with string value
                pass

    def resolve(expr, p=None):
        """Resolve a String constant: qualified Class.NAME, then same file, then imported class, then unique global."""
        expr = (expr or "").strip()
        if expr.startswith('"'):
            m = STR_RE.match(expr)
            return m.group(1) if m else expr
        parts = expr.replace("()", "").split(".")
        name = parts[-1]
        if len(parts) >= 2 and parts[-2] in class_consts and name in class_consts[parts[-2]]:
            return class_consts[parts[-2]][name]
        if p and len(parts) == 1 and name in file_consts.get(p, {}):
            return file_consts[p][name]
        if p and len(parts) == 1 and name in file_aliases.get(p, {}) and file_aliases[p][name] != expr:
            return resolve(file_aliases[p][name], p)
        if p and len(parts) == 1 and p in jfs:
            for _ln, imp in jfs[p].imports:
                cls = imp.split(".")[-1]
                if name in class_consts.get(cls, {}):
                    return class_consts[cls][name]
        if p and len(parts) == 1:
            pkg_dir = p.rsplit("/", 1)[0]
            same_pkg = {fc[name] for q, fc in file_consts.items() if name in fc and q.rsplit("/", 1)[0] == pkg_dir}
            if len(same_pkg) == 1:
                return next(iter(same_pkg))
        vals = consts.get(name)
        if vals and len(vals) == 1:
            return next(iter(vals))
        if vals:
            return "UNRESOLVED_AMBIGUOUS:" + expr
        return expr

    # ---- class index
    classes = []
    class_idx = {}
    for p, jf in jfs.items():
        for c in jf.classes:
            c2 = dict(c, path=p, package=jf.package, app_id=jf.app, loc=len(jf.lines))
            classes.append(c2)
            class_idx.setdefault(c["name"], c2)
    out["classes"] = classes

    def kind_of(c):
        a = c["annotations"]
        n = c["name"]
        if "@Path(" in a:
            return "rest_resource"
        if "@CommandType" in a or re.search(r"CommandHandler<", c["implements"] or ""):
            return "command_handler"
        if "@Entity" in a:
            return "jpa_entity"
        if "@Embeddable" in a or "@MappedSuperclass" in a:
            return "jpa_embeddable"
        if c["extends"] and ("Repository" in (c["extends"] or "")) or re.search(r"JpaRepository|JpaSpecificationExecutor", c["implements"] or ""):
            return "repository"
        if n.endswith("Repository") or n.endswith("RepositoryWrapper"):
            return "repository"
        if n.endswith("Exception"):
            return "exception"
        if n.endswith("ExceptionMapper"):
            return "exception_mapper"
        if "@Configuration" in a or n.endswith("Config") or n.endswith("Configuration") or n.endswith("AutoConfiguration"):
            return "configuration"
        if n.endswith(("Validator", "Deserializer", "DataValidator")):
            return "validator"
        if n.endswith(("Tasklet", "Step", "BusinessStep", "Writer", "Reader", "Processor", "Partitioner")) or "JobConfig" in n:
            return "batch_component"
        if n.endswith("BusinessEvent") or n.endswith("Event"):
            return "event"
        if n.endswith("Listener") or n.endswith("Handler"):
            return "listener_handler"
        if "@Service" in a or "@Component" in a or n.endswith(("Service", "ServiceImpl", "Helper", "Calculator", "Generator", "Processor")):
            return "service"
        if c["kind"] == "enum":
            return "enum"
        if n.endswith(("Data", "Request", "Response", "DTO", "Dto")) or c["kind"] == "record":
            return "dto"
        if n.endswith(("ApiResourceSwagger", "Swagger")):
            return "api_documentation"
        if n.endswith("Constants") or n.endswith("Constant"):
            return "constants"
        if c["kind"] == "interface":
            return "interface"
        return "other"

    for c in classes:
        c["component_kind"] = kind_of(c)

    # ---- CommandWrapperBuilder
    cwb = {}
    p = "fineract-core/src/main/java/org/apache/fineract/commands/service/CommandWrapperBuilder.java"
    jf = jfs.get(p)
    if jf:
        for ln, name in jf.methods:
            b = jf.method_body(ln)
            body = b[2]
            a = re.search(r"this\.actionName\s*=\s*([^;]+);", body)
            e = re.search(r"this\.entityName\s*=\s*([^;]+);", body)
            h = re.search(r"this\.href\s*=\s*([^;]+);", body)
            if a and e:
                cwb[name] = {"action": resolve(a.group(1), p), "entity": resolve(e.group(1), p), "href": h.group(1).strip() if h else None,
                             "path": p, "line": ln, "end": b[1]}
    out["command_builder"] = cwb

    # ---- command handlers (legacy + typed)
    handlers = []
    for p, jf in jfs.items():
        for c in jf.classes:
            a = c["annotations"]
            if "@CommandType" in a:
                ent = ann_attr(a, "entity")
                act = ann_attr(a, "action")
                # service call in processCommand
                svc = None
                b = jf.method_body("processCommand")
                if b:
                    m = re.search(r"(?:this\.)?(\w+)\.(\w+)\(", b[2].split("{", 1)[1] if "{" in b[2] else b[2])
                    if m:
                        svc = f"{m.group(1)}.{m.group(2)}"
                handlers.append({"style": "legacy", "entity": ent, "action": act, "class": c["name"], "path": p, "line": c["line"],
                                 "app_id": jf.app, "service_call": svc, "body": [b[0], b[1]] if b else None,
                                 "transactional": "@Transactional" in jf.text})
            elif re.search(r"\bCommandHandler<", c["implements"] or ""):
                m = re.search(r"CommandHandler<\s*([\w.]+)\s*,\s*([\w.<>]+)", c["implements"])
                b = jf.method_body("handle")
                svc = None
                if b:
                    mm = re.search(r"(?:this\.)?(\w+)\.(\w+)\(", b[2].split("{", 1)[1] if "{" in b[2] else b[2])
                    svc = f"{mm.group(1)}.{mm.group(2)}" if mm else None
                handlers.append({"style": "typed", "entity": None, "action": None, "class": c["name"], "path": p, "line": c["line"],
                                 "app_id": jf.app, "request": m.group(1) if m else None, "response": m.group(2) if m else None,
                                 "service_call": svc, "body": [b[0], b[1]] if b else None, "transactional": "@Transactional" in jf.text})
    out["command_handlers"] = handlers
    print("handlers", len(handlers))

    def resolve_concat(expr, p):
        """Resolve "a" + CONST + "b" path expressions part by part."""
        parts, cur, q = [], "", False
        for ch in expr:
            if ch == '"' and not cur.endswith("\\"):
                q = not q
            if ch == "+" and not q:
                parts.append(cur)
                cur = ""
            else:
                cur += ch
        parts.append(cur)
        out = []
        for x in parts:
            v = resolve(x.strip(), p)
            out.append(("{" + x.strip() + "}") if isinstance(v, str) and v.startswith("UNRESOLVED") else v)
        return "".join(out)

    # ---- REST endpoints
    endpoints = []
    for p, jf in jfs.items():
        if not jf.classes or "@Path(" not in jf.classes[0]["annotations"]:
            continue
        cls = jf.classes[0]
        cm = re.search(r'@Path\(\s*([^)]*)\)', cls["annotations"])
        base = resolve_concat(cm.group(1), p) if cm else ""
        tag = ann_attr(cls["annotations"], "name")
        pending = []
        i = cls["line"]
        bodies = {}
        for ln, name in jf.methods:
            bodies.setdefault(name, ln)
        while i < len(jf.lines):
            l = jf.lines[i].strip()
            if l.startswith("@"):
                txt, j = balanced_annotation(jf.lines, i)
                pending.append(txt)
                i = j + 1
                continue
            mm = METHOD_RE.match(jf.lines[i])
            if mm and pending:
                verbs = [v for v in ("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD") if any(t.startswith("@" + v) and (len(t) == len(v) + 1 or not t[len(v) + 1].isalnum()) for t in pending)]
                if verbs:
                    sub = ""
                    for t in pending:
                        if t.startswith("@Path("):
                            sub = resolve_concat(re.search(r"@Path\(\s*(.*)\)", t).group(1), p)
                    op = next((t for t in pending if t.startswith("@Operation")), "")
                    b = jf.method_body(i + 1)
                    body = b[2]
                    # follow same-class helper calls (2 levels)
                    seen = {mm.group(2)}
                    texts = [body]
                    frontier = [body]
                    for _ in range(2):
                        nxt = []
                        for t in frontier:
                            for cmn in set(re.findall(r"(?<![\w.])(?:this\.)?(\w+)\(", t)):
                                if cmn in bodies and cmn not in seen:
                                    seen.add(cmn)
                                    bb = jf.method_body(bodies[cmn])
                                    if bb:
                                        nxt.append(bb[2])
                        texts += nxt
                        frontier = nxt
                    full = "\n".join(texts)
                    builders = sorted({x for x in re.findall(r"\.(\w+)\(", full) if x in cwb})
                    perms = sorted({resolve(x, p) for x in re.findall(r"validateHas(?:Read|Create|Update|Delete)?Permission(?:To)?\(\s*([^,)]+)", full)})
                    cmdvals = sorted(set(re.findall(r'is\(\s*commandParam\s*,\s*"([^"]+)"', full)) |
                                     {resolve(x, p) for x in re.findall(r'is\(\s*commandParam\s*,\s*(\w+)\s*\)', full)})
                    typed = "dispatcher.dispatch" in full or "commandDispatcher" in full
                    qparams = re.findall(r'@QueryParam\(\s*"([^"]+)"', " ".join(jf.lines[i:b[0] + 6]))
                    full_path = "/" + "/".join(x.strip("/") for x in (base, sub) if x and x.strip("/"))
                    endpoints.append({"method": verbs[0], "path": full_path, "class": cls["name"], "java_method": mm.group(2),
                                      "file": p, "line": i + 1, "end": b[1], "app_id": jf.app,
                                      "summary": ann_attr(op, "summary"), "operation_id": ann_attr(op, "operationId"),
                                      "description": (ann_attr(op, "description") or "")[:600],
                                      "tag": tag, "permissions": perms, "builders": builders, "command_values": cmdvals,
                                      "typed_dispatch": typed, "query_params": sorted(set(qparams)),
                                      "consumes": next((t for t in pending if t.startswith("@Consumes")), ""),
                                      "produces": next((t for t in pending if t.startswith("@Produces")), "")})
                pending = []
            elif l and not l.startswith(("//", "*", "/*")):
                if mm is None and pending and not l.startswith("@"):
                    pending = []
            i += 1
    out["endpoints"] = endpoints
    print("endpoints", len(endpoints))

    # ---- validations (field-level)
    validations = []
    VAL_SKIP = {"reset", "parameter", "value", "parameterAtIndexArray", "resource", "build"}
    for p, jf in jfs.items():
        if ".parameter(" not in jf.text:
            continue
        text = jf.text
        starts = [0]
        for l in jf.lines:
            starts.append(starts[-1] + len(l) + 1)
        for m in re.finditer(r"\.parameter\(", text):
            # statement boundaries
            s = text.rfind(";", 0, m.start())
            s2 = text.rfind("{", 0, m.start())
            s2b = text.rfind("}", 0, m.start())
            s = max(s, s2, s2b) + 1
            e = text.find(";", m.end())
            stmt = re.sub(r"\s+", " ", text[s:e + 1]).strip()
            if ".value(" not in stmt and "failWith" not in stmt:
                continue
            line = text.count("\n", 0, m.start()) + 1
            endl = text.count("\n", 0, e) + 1
            pm = re.search(r"\.parameter\(\s*([^()]*(?:\([^()]*\))?[^()]*)\)", stmt)
            pexpr = pm.group(1) if pm else ""
            pname = resolve(pexpr, p)
            if pexpr.strip().startswith('"') is False and "+" in pexpr:
                pname = pexpr.strip()
            after = stmt[stmt.find(".value(") + 7:] if ".value(" in stmt else stmt[pm.end():] if pm else stmt
            # skip value(...) argument
            depth, k = 1, 0
            if ".value(" in stmt:
                while k < len(after) and depth:
                    depth += {"(": 1, ")": -1}.get(after[k], 0)
                    k += 1
                vexpr, after = after[:k - 1], after[k:]
            else:
                vexpr = ""
            checks = []
            for cm in re.finditer(r"\.(\w+)\(((?:[^()]|\([^()]*\))*)\)", after):
                if cm.group(1) not in VAL_SKIP:
                    args = cm.group(2).strip()
                    rargs = ", ".join(resolve(a, p) if re.match(r"^[A-Z_][A-Z0-9_.]*$|^\w+\.[A-Z_]+$", a.strip()) else a.strip()
                                      for a in re.split(r",(?![^()]*\))", args)) if args else ""
                    checks.append({"check": cm.group(1), "args": rargs[:300]})
            if not checks:
                continue
            meth = jf.enclosing_method(line)
            # condition context (if around statement)
            cond = None
            for k in range(line - 2, max(0, line - 5), -1):
                ll = jf.lines[k].strip()
                if ll.startswith(("if (", "} else if (", "else if (")):
                    cond = ll
                    break
                if ll.endswith(";") or ll.endswith("}"):
                    break
            validations.append({"file": p, "line": line, "end": endl, "app_id": jf.app, "class": jf.classes[0]["name"] if jf.classes else "",
                                "method": meth[1] if meth else None, "parameter": pname, "parameter_expr": pexpr.strip()[:120],
                                "value_expr": vexpr.strip()[:160], "checks": checks, "condition": cond, "statement": stmt[:600]})
    out["validations"] = validations
    print("validations", len(validations))

    # supported parameter sets
    supported = []
    for p, jf in jfs.items():
        for i, l in enumerate(jf.lines):
            if re.search(r"(Set<String>|List<String>)\s+\w*(?:SUPPORTED|supported|PARAMETERS|Parameters|REQUEST_DATA_PARAMETERS)\w*\s*=", l):
                txt, j = balanced_annotation(jf.lines, i) if "(" in l else (l, i)
                while not txt.rstrip().endswith(";") and j + 1 < len(jf.lines) and j - i < 120:
                    j += 1
                    txt += " " + jf.lines[j].strip()
                names = [resolve(x, p) for x in re.findall(r'("(?:[^"\\]|\\.)*"|\b[A-Z][A-Z0-9_]{2,}\b|\w+\.[A-Z][A-Z0-9_]+)', txt.split("=", 1)[1])]
                names = [n for n in names if n and not n.isupper() or (n and n.islower())]
                supported.append({"file": p, "line": i + 1, "end": j + 1, "app_id": jf.app, "class": jf.classes[0]["name"] if jf.classes else "",
                                  "name": re.search(r"\s(\w+)\s*=", l).group(1), "parameters": sorted(set(names))[:400]})
    out["supported_parameters"] = supported

    # ---- exception hierarchy and mappers
    parent = {c["name"]: c["extends"] for c in classes if c["kind"] == "class"}

    def ancestors(n):
        res = []
        while n in parent and parent[n] and len(res) < 12:
            n = parent[n]
            res.append(n)
        return res

    mappers = {}
    for p, jf in jfs.items():
        for c in jf.classes:
            m = re.search(r"ExceptionMapper<\s*(\w+)\s*>", c["implements"] or "")
            if m:
                st = re.search(r"(?:Response\.)?Status\.(\w+)", jf.text)
                mappers[m.group(1)] = {"mapper": c["name"], "status": st.group(1) if st else "DYNAMIC", "path": p, "line": c["line"]}
    out["exception_mappers"] = mappers

    def http_status(exc):
        for n in [exc] + ancestors(exc):
            if n in mappers:
                return mappers[n]["status"], n
        return ("INTERNAL_SERVER_ERROR(DefaultExceptionMapper)", "RuntimeException")

    exceptions = {}
    for c in classes:
        if c["name"].endswith("Exception") and c["kind"] == "class":
            jf = jfs[c["path"]]
            ctors = []
            for i, l in enumerate(jf.lines):
                if re.search(r"\bsuper\(", l):
                    txt, j = balanced_annotation(jf.lines, i)
                    lits = STR_RE.findall(txt)
                    if lits:
                        ctors.append({"line": i + 1, "code": lits[0], "message": lits[1] if len(lits) > 1 else None})
            anc = ancestors(c["name"])
            st, via = http_status(c["name"])
            catg = ("DOMAIN_RULE" if "AbstractPlatformDomainRuleException" in anc else
                    "NOT_FOUND" if "AbstractPlatformResourceNotFoundException" in anc else
                    "VALIDATION" if "PlatformApiDataValidationException" in anc or c["name"] == "PlatformApiDataValidationException" else
                    "DATA_INTEGRITY" if "PlatformDataIntegrityException" in anc else
                    "SERVICE_UNAVAILABLE" if "AbstractPlatformServiceUnavailableException" in anc else
                    "SECURITY" if any(x in anc for x in ("AuthenticationException", "AccessDeniedException")) or "Authoriz" in c["name"] else "TECHNICAL")
            exceptions[c["name"]] = {"name": c["name"], "path": c["path"], "line": c["line"], "app_id": c["app_id"], "ancestors": anc,
                                     "category": catg, "http_status": st, "mapped_via": via, "constructors": ctors[:12]}
    out["exceptions"] = exceptions

    # ---- throw sites (business rules / errors)
    throws = []
    for p, jf in jfs.items():
        if "throw new" not in jf.text and "orElseThrow" not in jf.text:
            continue
        for i, l in enumerate(jf.lines):
            m = re.search(r"throw new (\w+)\(", l) or re.search(r"orElseThrow\(\s*\(\)\s*->\s*new (\w+)\(", l)
            if not m:
                if "orElseThrow" in l and i + 1 < len(jf.lines):
                    m2 = re.search(r"new (\w+Exception)\(", jf.lines[i + 1])
                    if not m2:
                        continue
                    m = m2
                else:
                    continue
            exc = m.group(1)
            if exc in ("IllegalStateException", "IllegalArgumentException", "UnsupportedOperationException", "RuntimeException",
                       "NullPointerException") and "Exception" in exc:
                kind_hint = "TECHNICAL"
            txt, j = balanced_annotation(jf.lines, i)
            args = txt[txt.find(exc + "(") + len(exc) + 1:]
            lits = STR_RE.findall(args)
            # condition lookback
            cond, cond_line = None, None
            if "orElseThrow" in l or (i > 0 and "orElseThrow" in jf.lines[i - 1]):
                k = i
                while k > 0 and k > i - 6 and not re.search(r"(=|return)\s", jf.lines[k]):
                    k -= 1
                cond = "Optional vacío: " + re.sub(r"\s+", " ", " ".join(x.strip() for x in jf.lines[k:i + 1]))[:400]
                cond_line = k + 1
            else:
                for k in range(i, max(-1, i - 10), -1):
                    ll = jf.lines[k]
                    mm = re.search(r"\b(if|else if|while)\s*\(", ll)
                    if mm:
                        seg = " ".join(x.strip() for x in jf.lines[k:i + 1])
                        st = seg.find("(", seg.find(mm.group(1)))
                        depth, q = 0, st
                        while q < len(seg):
                            depth += {"(": 1, ")": -1}.get(seg[q], 0)
                            if depth == 0:
                                break
                            q += 1
                        cond = seg[st + 1:q][:500]
                        cond_line = k + 1
                        break
                    if re.match(r"\s*case\s+.+(:|->)", ll) or re.match(r"\s*default\s*(:|->)", ll):
                        cond = ll.strip()[:300]
                        cond_line = k + 1
                        break
                    if k < i and (ll.strip().endswith(";") or ll.strip() == "}" or METHOD_RE.match(ll)):
                        break
            meth = jf.enclosing_method(i + 1)
            exi = exceptions.get(exc)
            catg = exi["category"] if exi else ("TECHNICAL" if exc in ("IllegalStateException", "IllegalArgumentException", "UnsupportedOperationException",
                                                                       "RuntimeException", "NullPointerException", "ArithmeticException") else "EXTERNAL_OR_UNRESOLVED")
            code = lits[0] if lits else (exi["constructors"][0]["code"] if exi and exi["constructors"] else None)
            throws.append({"file": p, "line": i + 1, "end": j + 1, "app_id": jf.app, "class": jf.classes[0]["name"] if jf.classes else "",
                           "method": meth[1] if meth else None, "exception": exc, "category": catg,
                           "http_status": exi["http_status"] if exi else None, "code": code,
                           "message": lits[1] if len(lits) > 1 else (lits[0] if lits and not lits[0].startswith(("error.", "validation.")) else None),
                           "condition": cond, "condition_line": cond_line, "args": re.sub(r"\s+", " ", args)[:300]})
    out["throws"] = throws
    print("throws", len(throws))

    # failWithCode validations
    failcodes = []
    for p, jf in jfs.items():
        for i, l in enumerate(jf.lines):
            for m in re.finditer(r"\.(failWithCode|failWithCodeNoParameterAddedToErrorCode)\(\s*\"([^\"]+)\"", l):
                cond = None
                for k in range(i, max(-1, i - 8), -1):
                    mm = re.search(r"\b(if|else if)\s*\((.*)", jf.lines[k])
                    if mm:
                        cond = re.sub(r"\s+", " ", " ".join(x.strip() for x in jf.lines[k:i]))[:400]
                        break
                pm = re.search(r"\.parameter\(\s*([^)]+)\)", " ".join(jf.lines[max(0, i - 3):i + 1]))
                meth = jf.enclosing_method(i + 1)
                failcodes.append({"file": p, "line": i + 1, "app_id": jf.app, "class": jf.classes[0]["name"] if jf.classes else "",
                                  "method": meth[1] if meth else None, "code": m.group(2), "kind": m.group(1),
                                  "parameter": resolve(pm.group(1), p) if pm else None, "condition": cond})
    out["fail_codes"] = failcodes

    # ---- JPA entities
    entities = []
    for p, jf in jfs.items():
        if "@Entity" not in jf.text and "@MappedSuperclass" not in jf.text and "@Embeddable" not in jf.text:
            continue
        c0 = next((c for c in jf.classes if any(x in c["annotations"] for x in ("@Entity", "@MappedSuperclass", "@Embeddable"))), None)
        if not c0:
            continue
        tm = re.search(r'@Table\(\s*name\s*=\s*"([^"]+)"', c0["annotations"]) or re.search(r'@Table\(\s*name\s*=\s*"([^"]+)"', jf.text)
        fields = []
        pend = []
        for i, l in enumerate(jf.lines):
            s = l.strip()
            if s.startswith("@"):
                txt, j = balanced_annotation(jf.lines, i)
                pend.append(txt)
                continue
            fm = re.match(r"^\s*(?:private|protected|public)\s+(?:final\s+)?(?:transient\s+)?([\w<>, .?\[\]]+?)\s+(\w+)\s*(=.*)?;", l)
            if fm and "static" not in l:
                a = " ".join(pend)
                if "@Transient" in a:
                    pend = []
                    continue
                col = re.search(r'@Column\([^)]*name\s*=\s*"([^"]+)"', a)
                jc = re.search(r'@JoinColumn\([^)]*name\s*=\s*"([^"]+)"', a)
                rel = re.search(r"@(ManyToOne|OneToMany|OneToOne|ManyToMany|ElementCollection|Embedded|EmbeddedId)", a)
                fields.append({"name": fm.group(2), "java_type": fm.group(1).strip(), "line": i + 1,
                               "column": col.group(1) if col else (jc.group(1) if jc else None),
                               "relation": rel.group(1) if rel else None,
                               "nullable": None if "nullable" not in a else ("false" not in re.search(r"nullable\s*=\s*(\w+)", a).group(1)),
                               "length": (re.search(r"length\s*=\s*(\d+)", a) or [None, None])[1],
                               "precision": (re.search(r"precision\s*=\s*(\d+)", a) or [None, None])[1],
                               "scale": (re.search(r"scale\s*=\s*(\d+)", a) or [None, None])[1],
                               "enumerated": "@Enumerated" in a, "converter": (re.search(r"@Convert\(\s*converter\s*=\s*(\w+)", a) or [None, None])[1],
                               "version": "@Version" in a, "id": "@Id" in a})
                pend = []
            elif s and not s.startswith(("//", "*", "/*")):
                pend = []
        entities.append({"class": c0["name"], "path": p, "line": c0["line"], "app_id": jf.app, "table": tm.group(1) if tm else None,
                         "kind": "entity" if "@Entity" in c0["annotations"] else ("mapped_superclass" if "@MappedSuperclass" in c0["annotations"] else "embeddable"),
                         "extends": c0["extends"], "fields": fields})
    out["entities"] = entities
    print("entities", len(entities))

    # ---- Liquibase
    out.update(liquibase(inv))

    # ---- jobs
    jn = "fineract-core/src/main/java/org/apache/fineract/infrastructure/jobs/service/JobName.java"
    jobs = []
    jtxt = read(jn).split("\n")
    refs = defaultdict(list)
    for p, jf in jfs.items():
        if p == jn:
            continue
        for i, l in enumerate(jf.lines):
            for m in re.finditer(r"JobName\.(\w+)", l):
                refs[m.group(1)].append((p, i + 1))
    for i, l in enumerate(jtxt):
        m = re.match(r'\s*([A-Z_0-9]+)\(\s*"?([^"]*)"?', l)
        if m and m.group(1) != "JobName":
            name = m.group(2) if m.group(2) else jtxt[i + 1].strip().strip('"),/ ')
            jobs.append({"enum": m.group(1), "display_name": name, "line": i + 1, "file": jn,
                         "references": refs.get(m.group(1), [])[:15],
                         "app_id": app_for_path(refs[m.group(1)][0][0])[0] if refs.get(m.group(1)) else "APP-014"})
    out["jobs"] = jobs

    # ---- COB steps
    steps = []
    for p, jf in jfs.items():
        if "getEnumStyledName" in jf.text and jf.classes and jf.classes[0]["kind"] == "class":
            en = re.search(r'getEnumStyledName\(\)\s*\{\s*return\s+"([^"]+)"', jf.text)
            hn = re.search(r'getHumanReadableName\(\)\s*\{\s*return\s+"([^"]+)"', jf.text)
            if en:
                ln = jf.text[:jf.text.find("getEnumStyledName")].count("\n") + 1
                execb = jf.method_body("execute")
                steps.append({"class": jf.classes[0]["name"], "file": p, "line": ln, "app_id": jf.app, "enum": en.group(1),
                              "name": hn.group(1) if hn else None, "interface": jf.classes[0]["implements"],
                              "execute": [execb[0], execb[1]] if execb else None})
    out["cob_steps"] = steps

    # ---- business events
    events = []
    for p, jf in jfs.items():
        m = re.search(r'static final String TYPE\s*=\s*"([^"]+)"', jf.text)
        if m and jf.classes:
            c = jf.classes[0]
            ln = jf.text[:m.start()].count("\n") + 1
            events.append({"class": c["name"], "type": m.group(1), "file": p, "line": ln, "decl_line": c["line"], "app_id": jf.app,
                           "extends": c["extends"]})
    out["events"] = events

    # ---- avro
    avro = []
    for f in inv:
        if f["ext"] == ".avsc":
            try:
                js = json.loads(read(f["path"]))
            except Exception:
                continue
            for sch in (js if isinstance(js, list) else [js]):
                if isinstance(sch, dict):
                    avro.append({"file": f["path"], "name": sch.get("name"), "namespace": sch.get("namespace"), "type": sch.get("type"),
                                 "doc": sch.get("doc"), "fields": [{"name": x.get("name"), "type": json.dumps(x.get("type"))[:160],
                                                                     "doc": x.get("doc")} for x in sch.get("fields", []) if isinstance(x, dict)],
                                 "symbols": sch.get("symbols"), "app_id": "APP-015"})
    out["avro"] = avro

    # ---- configuration properties
    props = []
    for f in inv:
        if f["ext"] in (".properties", ".yml", ".yaml") and "/src/main/resources" in f["path"] and "i18n" not in f["path"] \
                and "messages" not in f["path"]:
            for i, l in enumerate(read(f["path"]).split("\n")):
                if f["ext"] == ".properties":
                    m = re.match(r"^\s*([\w.\-\[\]]+)\s*[=:]\s*(.*)$", l)
                    if m and not l.strip().startswith("#"):
                        val = redact(m.group(1), m.group(2).strip())
                        env = re.findall(r"\$\{(\w+)(?::([^}]*))?\}", m.group(2))
                        props.append({"file": f["path"], "line": i + 1, "key": m.group(1), "value": val[:300],
                                      "env_vars": [e[0] for e in env], "app_id": f["app_id"]})
                else:
                    m = re.match(r"^(\s*)([\w.\-]+):\s*(.*)$", l)
                    if m and m.group(3) and not l.strip().startswith("#"):
                        props.append({"file": f["path"], "line": i + 1, "key": m.group(2), "value": redact(m.group(2), m.group(3).strip())[:300],
                                      "env_vars": re.findall(r"\$\{(\w+)", m.group(3)), "app_id": f["app_id"]})
    out["properties"] = props

    # ---- imports between apps
    deps = defaultdict(lambda: {"count": 0, "evidence": []})
    for p, jf in jfs.items():
        for ln, imp in jf.imports:
            if imp.startswith("org.apache.fineract."):
                tp = imp[len("org.apache.fineract."):].split(".")
                # drop class names
                pkg = [x for x in tp if x[:1].islower()]
                tapp, _ = app_for_path("x/src/main/java/org/apache/fineract/" + "/".join(pkg) + "/X.java")
                if tapp != jf.app:
                    d = deps[(jf.app, tapp)]
                    d["count"] += 1
                    if len(d["evidence"]) < 5:
                        d["evidence"].append({"file": p, "line": ln, "import": imp})
    out["app_imports"] = [{"from": a, "to": b, **v} for (a, b), v in deps.items()]

    # ---- gradle module dependencies
    gmods = []
    for f in inv:
        if os.path.basename(f["path"]) in ("build.gradle", "dependencies.gradle") and f["path"].count("/") <= 2:
            for i, l in enumerate(read(f["path"]).split("\n")):
                for m in re.finditer(r"(\w+)\s*\(?\s*project\(\s*(?:path\s*:\s*)?['\"]:([\w\-]+)['\"]", l):
                    gmods.append({"module": f["module"], "file": f["path"], "line": i + 1, "configuration": m.group(1), "depends_on": m.group(2)})
    out["gradle_module_deps"] = gmods
    libs = []
    dfile = "buildSrc/src/main/groovy/org.apache.fineract.dependencies.gradle"
    dl = read(dfile).split("\n")
    curset = None
    for i, l in enumerate(dl):
        m = re.search(r"mavenBom\s+['\"]([^'\"]+)['\"]", l)
        if m:
            g, a, v = (m.group(1).split(":") + ["", ""])[:3]
            libs.append({"group": g, "artifact": a, "version": v, "kind": "bom", "file": dfile, "line": i + 1})
        m = re.search(r"dependencySet\(\s*group\s*:\s*['\"]([^'\"]+)['\"]\s*,\s*version\s*:\s*['\"]([^'\"]+)['\"]", l)
        if m:
            curset = (m.group(1), m.group(2))
        m2 = re.search(r"entry\s+['\"]([^'\"]+)['\"]", l)
        if m2 and curset:
            libs.append({"group": curset[0], "artifact": m2.group(1), "version": curset[1], "kind": "managed", "file": dfile, "line": i + 1})
        if curset and l.strip() == "}":
            curset = None
        m = re.search(r"dependency\s*\(?\s*['\"]([\w.\-]+):([\w.\-]+):([\w.\-]+)['\"]", l)
        if m:
            libs.append({"group": m.group(1), "artifact": m.group(2), "version": m.group(3), "kind": "managed", "file": dfile, "line": i + 1})
    # plugins in build.gradle
    for i, l in enumerate(read("build.gradle").split("\n")):
        m = re.search(r"id\s+['\"]([\w.\-]+)['\"]\s+version\s+['\"]([^'\"]+)['\"]", l)
        if m:
            libs.append({"group": m.group(1), "artifact": "(gradle-plugin)", "version": m.group(2), "kind": "gradle_plugin", "file": "build.gradle", "line": i + 1})
    out["libraries"] = libs

    # ---- deployment / CI
    deploy = []
    for f in inv:
        p = f["path"]
        if os.path.basename(p).startswith("Dockerfile") or p.endswith(".dockerfile"):
            for i, l in enumerate(read(p).split("\n")):
                if re.match(r"\s*FROM\s", l, re.I):
                    deploy.append({"kind": "docker_base_image", "file": p, "line": i + 1, "value": l.strip()})
        if os.path.basename(p).startswith("docker-compose") or (p.startswith("kubernetes/") and f["ext"] in (".yml", ".yaml")) or \
                (f["ext"] in (".yml", ".yaml") and "/docker/" in p):
            for i, l in enumerate(read(p).split("\n")):
                m = re.match(r"\s*(image|kind):\s*(\S+)", l)
                if m:
                    deploy.append({"kind": "container_" + m.group(1), "file": p, "line": i + 1, "value": m.group(2)})
        if p.startswith(".github/workflows/"):
            for i, l in enumerate(read(p).split("\n")):
                m = re.search(r"uses:\s*([\w\-./]+)@([\w.\-]+)", l)
                if m:
                    deploy.append({"kind": "gha_action", "file": p, "line": i + 1, "value": m.group(1), "ref": m.group(2),
                                   "pinned_sha": bool(re.fullmatch(r"[0-9a-f]{40}", m.group(2)))})
                m = re.match(r"^name:\s*(.+)", l)
                if m:
                    deploy.append({"kind": "gha_workflow", "file": p, "line": i + 1, "value": m.group(1).strip()})
                if re.search(r"pull_request_target", l):
                    deploy.append({"kind": "gha_pull_request_target", "file": p, "line": i + 1, "value": l.strip()})
    out["deployment"] = deploy

    # ---- enums
    enums = []
    for c in classes:
        if c["kind"] == "enum":
            jf = jfs[c["path"]]
            vals = []
            for i in range(c["line"], min(len(jf.lines), c["line"] + 300)):
                s = jf.lines[i].strip()
                if not s or s.startswith(("//", "*", "/*", "@")):
                    continue
                m = re.match(r"^([A-Z][A-Z0-9_]*)\s*(\(([^)]*)\))?\s*([,;{]|$)", s)
                if m:
                    vals.append({"name": m.group(1), "args": (m.group(3) or "")[:120], "line": i + 1})
                    if s.rstrip().endswith(";"):
                        break
                elif vals:
                    break
            if vals:
                enums.append({"name": c["name"], "path": c["path"], "line": c["line"], "app_id": c["app_id"], "values": vals})
    out["enums"] = enums

    # ---- state machines (Loan lifecycle) - transitions
    sm = []
    smf = "fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/domain/DefaultLoanLifecycleStateMachine.java"
    sl = read(smf).split("\n")
    cur = None
    for i, l in enumerate(sl):
        m = re.match(r"\s*case\s+([A-Z_, ]+)\s*->", l)
        if m and i > 120:
            cur = (m.group(1).strip(), i + 1)
            inline = re.search(r"->\s*newState\s*=\s*(\w+)\(\)", l)
            if inline:
                sm.append({"event": cur[0], "from": "ANY", "to_fn": inline.group(1), "line": i + 1, "file": smf})
        if cur:
            m = re.search(r"(hasStateOf|anyOfAllowedWhenComingFrom)\((.*)\)\)\s*\{", l)
            if m:
                frm = re.findall(r"LoanStatus\.(\w+)", m.group(2))
                k = i + 1
                to = re.search(r"newState\s*=\s*(\w+)\(", sl[k]) if k < len(sl) else None
                sm.append({"event": cur[0], "from": frm, "to_fn": to.group(1) if to else None, "line": i + 1, "file": smf})
    fnmap = {}
    for i, l in enumerate(sl):
        m = re.search(r"private LoanStatus (\w+)\(\)", l)
        if m:
            mm = re.search(r"LoanStatus\.(\w+)", sl[i + 1])
            if mm:
                fnmap[m.group(1)] = mm.group(1)
    for t in sm:
        t["to"] = fnmap.get(t["to_fn"], t["to_fn"])
    out["loan_state_machine"] = sm

    # ---- @Transactional services
    trx = []
    for p, jf in jfs.items():
        if "@Transactional" in jf.text:
            ms = []
            for i, l in enumerate(jf.lines):
                if l.strip().startswith("@Transactional"):
                    for k in range(i + 1, min(len(jf.lines), i + 6)):
                        mm = METHOD_RE.match(jf.lines[k])
                        if mm:
                            ms.append({"method": mm.group(2), "line": i + 1, "annotation": l.strip()[:160]})
                            break
                        cm = CLASS_RE.match(jf.lines[k])
                        if cm:
                            ms.append({"method": "(class-level)", "line": i + 1, "annotation": l.strip()[:160]})
                            break
            if ms:
                trx.append({"file": p, "class": jf.classes[0]["name"] if jf.classes else "", "app_id": jf.app, "methods": ms})
    out["transactional"] = trx

    # ---- external integration markers
    out["integration_hits"] = integration_hits(inv)

    # ---- security markers
    sec = []
    SECPAT = {
        "basic_auth": r"BasicAuthenticationFilter|httpBasic|TenantAwareBasicAuthenticationFilter",
        "oauth2_resource_server": r"oauth2ResourceServer|JwtDecoder|issuer-uri",
        "two_factor": r"TwoFactor|twofactor",
        "csrf": r"\.csrf\(",
        "password_encoder": r"PasswordEncoder|BCrypt|Pbkdf2|DelegatingPasswordEncoder",
        "password_policy": r"PasswordValidationPolicy|password.*regex",
        "tls_server": r"server\.ssl\.|server\.port",
        "cors": r"[Cc]ors",
        "tenant_header": r"Fineract-Platform-TenantId|TENANT_ID_HEADER",
        "sql_validation": r"SqlValidator|SQLInjectionValidator|sqlValidator",
        "datatable_sql": r"PreparedStatement|jdbcTemplate\.query",
        "rate_limit": r"[Rr]ateLimit|RateLimiter",
        "actuator": r"management\.endpoints?",
        "data_access_by_office": r"hierarchy|getOffice\(\)\.getHierarchy|officeHierarchy",
        "maker_checker": r"[Mm]akerChecker|maker-checker",
        "audit_log": r"m_portfolio_command_source|CommandSource",
        "login_lockout": r"[Ll]ockout|failed.*attempt|isAccountNonLocked",
        "password_expiry": r"passwordNeverExpires|password_never_expires|isPasswordResetRequired",
        "instance_mode": r"FINERACT_MODE|fineract\.mode\.(read|write|batch)",
    }
    for f in inv:
        if f["category"] in ("production_code", "configuration") and f["ext"] in (".java", ".properties", ".yml", ".yaml", ".xml"):
            t = read(f["path"])
            for k, pat in SECPAT.items():
                if re.search(pat, t):
                    for i, l in enumerate(t.split("\n")):
                        if re.search(pat, l):
                            sec.append({"marker": k, "file": f["path"], "line": i + 1, "app_id": f["app_id"], "text": l.strip()[:200]})
                            break
    out["security_markers"] = sec

    # ---- tests
    tests = []
    lit_index = {}
    for p in java_test:
        t = read(p)
        app, _ = app_for_path(p)
        n_tests = len(re.findall(r"@Test\b|@ParameterizedTest\b", t))
        tests.append({"file": p, "app_id": app, "tests": n_tests, "kind": category(p), "module": p.split("/")[0]})
        for i, l in enumerate(t.split("\n")):
            for m in STR_RE.finditer(l):
                s = m.group(1)
                if 6 <= len(s) <= 140 and ("." in s or "_" in s or s[:1].isupper()):
                    lit_index.setdefault(s, f"{p}#L{i + 1}")
    features = []
    for f in inv:
        if f["ext"] == ".feature":
            t = read(f["path"])
            feat = re.search(r"^\s*Feature:\s*(.+)$", t, re.M)
            scen = re.findall(r"^\s*Scenario(?: Outline)?:\s*(.+)$", t, re.M)
            for i, l in enumerate(t.split("\n")):
                for m in STR_RE.finditer(l):
                    lit_index.setdefault(m.group(1), f"{f['path']}#L{i + 1}")
            features.append({"file": f["path"], "feature": feat.group(1).strip() if feat else None, "scenarios": len(scen),
                             "scenario_titles": scen[:400]})
    out["tests"] = tests
    out["features"] = features
    wjson(WORK / "test_literals.json", lit_index, indent=None)

    # ---- docs
    docs = []
    for f in inv:
        if f["ext"] in (".adoc", ".md"):
            hs = [(i + 1, l.strip()) for i, l in enumerate(read(f["path"]).split("\n")) if re.match(r"^(={1,4}|#{1,4})\s+\S", l)]
            docs.append({"file": f["path"], "headings": hs[:80], "app_id": f["app_id"], "lines": f["lines"]})
    out["docs"] = docs

    out["constants_count"] = len(consts)
    wjson(WORK / "extract.json", out, indent=None)
    print({k: (len(v) if hasattr(v, "__len__") else v) for k, v in out.items()})


INTEGRATIONS = {
    "EXT-KAFKA": ("Apache Kafka (broker de eventos externos y particionado remoto COB)", r"KafkaTemplate|spring\.kafka|fineract\.events\.external\.producer\.kafka|KafkaExternalEventProducer|fineract\.remote-job-message-handler\.kafka"),
    "EXT-ACTIVEMQ": ("Apache ActiveMQ / broker JMS", r"ActiveMQ|JmsTemplate|fineract\.events\.external\.producer\.jms|fineract\.remote-job-message-handler\.jms"),
    "EXT-RDBMS": ("Base de datos relacional (PostgreSQL / MariaDB / MySQL)", r"jdbc:(postgresql|mariadb|mysql)|org\.postgresql\.Driver|org\.mariadb\.jdbc\.Driver|com\.mysql"),
    "EXT-S3": ("Amazon S3 (almacenamiento documental)", r"S3Client|AmazonS3|S3ContentStoreService|fineract\.content\.s3"),
    "EXT-SMTP": ("Servidor SMTP de correo", r"JavaMailSender|SMTPCredentialsData|mail\.smtp|SMTP"),
    "EXT-SMS-GATEWAY": ("Message Gateway SMS externo", r"SmsMessageScheduledJobService|messagegateway|MessageGateway|SEND_MESSAGES_TO_SMS_GATEWAY"),
    "EXT-FCM": ("Google Firebase Cloud Messaging (push)", r"fcm\.googleapis|NotificationSender|gcm/domain/Sender"),
    "EXT-THITSAWORKS": ("Buró de crédito ThitsaWorks (Myanmar)", r"ThitsaWorks|thitsaworks"),
    "EXT-PENTAHO": ("Motor de informes Pentaho (plugin externo)", r"[Pp]entaho"),
    "EXT-TWILIO": ("Twilio (webhook SMS)", r"Twilio|twilio"),
    "EXT-WEBHOOK-TARGETS": ("Endpoints HTTP de terceros configurados en hooks", r"WebHookProcessor|WebHookService|processWebHook"),
    "EXT-OAUTH2-IDP": ("Proveedor de identidad OAuth2/OIDC (emisor JWT)", r"issuer-uri|jwk-set-uri|oauth2ResourceServer"),
    "EXT-WEB-APP": ("Mifos Web App / Community App (UI externa)", r"openMF/web-app|community-app|web-app"),
    "EXT-SELFSERVICE": ("Self-service plugin (repositorio externo)", r"selfservice-plugin|self-service"),
    "EXT-INTEROP-SWITCH": ("Switch/hub de pagos interoperables (consumidor de /interoperation)", r"@Path\(\"/v1/interoperation"),
    "EXT-OTEL": ("Observabilidad (Micrometer / OpenTelemetry / Prometheus)", r"micrometer|opentelemetry|otel\.|prometheus"),
    "EXT-QUARTZ-STORE": ("Quartz scheduler (JobStore en BD)", r"org\.quartz|SchedulerFactoryBean|quartz"),
    "EXT-LOCALSTACK": ("LocalStack (emulación S3 en desarrollo)", r"[Ll]ocalstack"),
}


def integration_hits(inv):
    res = {}
    cands = [f for f in inv if f["category"] in ("production_code", "configuration", "deployment", "documentation", "interface_contract")
             and f["ext"] in (".java", ".properties", ".yml", ".yaml", ".xml", ".md", ".adoc", "Dockerfile", ".json") and f["size_bytes"] < 2_000_000]
    texts = {f["path"]: read(f["path"]) for f in cands}
    for k, (name, pat) in INTEGRATIONS.items():
        rx = re.compile(pat)
        hits = []
        for p, t in texts.items():
            if rx.search(t):
                for i, l in enumerate(t.split("\n")):
                    if rx.search(l):
                        hits.append({"file": p, "line": i + 1, "text": l.strip()[:200], "app_id": app_for_path(p)[0]})
                        break
        res[k] = {"name": name, "pattern": pat, "files": len(hits), "hits": hits[:60]}
    return res


# --------------------------------------------------------------------------- liquibase
def liquibase(inv):
    resdirs = sorted({f["path"].split("/src/main/resources/")[0] + "/src/main/resources" for f in inv if "/src/main/resources/" in f["path"]})

    def find_cp(rel):
        rel = rel.lstrip("/")
        for d in resdirs:
            if (SRC / d / rel).exists():
                return f"{d}/{rel}"
        return None

    order = []
    seen = set()

    def walk(path, schema):
        if path in seen or not (SRC / path).exists():
            return
        seen.add(path)
        try:
            tree = etree.parse(str(SRC / path))
        except Exception:
            return
        has_cs = False
        for el in tree.getroot():
            if not isinstance(el.tag, str):
                continue
            tag = etree.QName(el).localname
            if tag == "include":
                f = el.get("file")
                if el.get("relativeToChangelogFile") == "true":
                    walk(os.path.normpath(os.path.join(os.path.dirname(path), f)), schema)
                else:
                    cp = find_cp(f)
                    if cp:
                        walk(cp, schema)
            elif tag == "includeAll":
                pth = el.get("path")
                if el.get("relativeToChangelogFile") == "true":
                    dirs = [os.path.normpath(os.path.join(os.path.dirname(path), pth))]
                else:
                    dirs = [f"{d}/{pth.strip('/')}" for d in resdirs if (SRC / d / pth.strip("/")).is_dir()]
                for d in dirs:
                    subs = sorted(str(x.relative_to(SRC)) for x in (SRC / d).rglob("*.xml"))
                    for s in subs:
                        walk(s, schema)
            elif tag == "changeSet":
                has_cs = True
        if has_cs:
            order.append((path, schema))

    walk("fineract-provider/src/main/resources/db/changelog/tenant-store/changelog-tenant-store.xml", "tenant-store")
    walk("fineract-provider/src/main/resources/db/changelog/tenant/changelog-tenant.xml", "tenant")
    # any changelog not reached
    for f in inv:
        if f["category"] == "db_migration" and f["ext"] == ".xml" and f["path"] not in seen and "/src/main/" in f["path"]:
            walk(f["path"], "tenant(unreferenced-from-master)")

    tables = {}
    special = defaultdict(list)
    ops = Counter()
    changesets = 0
    SPECIAL = {"m_permission", "c_configuration", "job", "m_batch_business_steps", "stretchy_report", "m_code", "m_code_value", "m_role",
               "m_appuser", "x_registered_table", "m_hook_templates", "m_hook_schema", "r_enum_value", "c_external_service",
               "c_external_service_properties", "m_entity_datatable_check", "stretchy_parameter", "m_account_number_format",
               "m_creditbureau", "m_tax_component", "m_payment_type", "m_currency", "m_external_event_configuration", "m_role_permission",
               "tenants", "tenant_server_connections", "timezones", "m_working_days", "scheduler_detail", "m_report_mailing_job_configuration",
               "m_business_date", "m_survey_lookup_tables"}

    def tbl(name, schema):
        return tables.setdefault(name, {"name": name, "schema": schema, "columns": {}, "fks": [], "uniques": [], "indexes": [], "history": [],
                                        "created": None, "dropped": None})

    for path, schema in order:
        try:
            tree = etree.parse(str(SRC / path))
        except Exception:
            continue
        for cs in tree.getroot():
            if not isinstance(cs.tag, str) or etree.QName(cs).localname != "changeSet":
                continue
            changesets += 1
            csid = cs.get("id")
            ctx = cs.get("context") or cs.get("contextFilter")
            dbms = cs.get("dbms")
            for el in cs.iter():
                if not isinstance(el.tag, str):
                    continue
                tag = etree.QName(el).localname
                ops[tag] += 1
                tn = el.get("tableName")
                loc = {"file": path, "line": el.sourceline, "changeset": csid, "dbms": dbms, "context": ctx}
                if tag == "createTable":
                    t = tbl(tn, schema)
                    t["created"] = t["created"] or loc
                    t["dropped"] = None
                    t["history"].append(dict(loc, op="createTable"))
                    for c in el:
                        if isinstance(c.tag, str) and etree.QName(c).localname == "column":
                            cons = next((x for x in c if isinstance(x.tag, str) and etree.QName(x).localname == "constraints"), None)
                            t["columns"][c.get("name")] = {"name": c.get("name"), "type": c.get("type"), "line": c.sourceline, "file": path,
                                                          "nullable": None if cons is None or cons.get("nullable") is None else cons.get("nullable") != "false",
                                                          "pk": cons is not None and cons.get("primaryKey") == "true",
                                                          "unique": cons is not None and cons.get("unique") == "true",
                                                          "default": c.get("defaultValue") or c.get("defaultValueNumeric") or c.get("defaultValueBoolean") or c.get("defaultValueComputed") or c.get("defaultValueDate"),
                                                          "autoincrement": c.get("autoIncrement") == "true",
                                                          "fk_ref": cons.get("references") if cons is not None else None}
                elif tag == "addColumn" and tn:
                    t = tbl(tn, schema)
                    t["history"].append(dict(loc, op="addColumn"))
                    for c in el:
                        if isinstance(c.tag, str) and etree.QName(c).localname == "column":
                            cons = next((x for x in c if isinstance(x.tag, str) and etree.QName(x).localname == "constraints"), None)
                            t["columns"][c.get("name")] = {"name": c.get("name"), "type": c.get("type"), "line": c.sourceline, "file": path,
                                                          "nullable": None if cons is None or cons.get("nullable") is None else cons.get("nullable") != "false",
                                                          "pk": False, "unique": cons is not None and cons.get("unique") == "true",
                                                          "default": c.get("defaultValue") or c.get("defaultValueNumeric") or c.get("defaultValueBoolean") or c.get("defaultValueComputed"),
                                                          "autoincrement": False, "fk_ref": None}
                elif tag == "dropColumn" and tn:
                    t = tbl(tn, schema)
                    names = [el.get("columnName")] + [c.get("name") for c in el if isinstance(c.tag, str) and etree.QName(c).localname == "column"]
                    for n in names:
                        if n:
                            t["columns"].pop(n, None)
                    t["history"].append(dict(loc, op="dropColumn", columns=[n for n in names if n]))
                elif tag == "renameColumn" and tn:
                    t = tbl(tn, schema)
                    o, n = el.get("oldColumnName"), el.get("newColumnName")
                    if o in t["columns"]:
                        col = t["columns"].pop(o)
                        col["name"] = n
                        col["renamed_from"] = o
                        t["columns"][n] = col
                    t["history"].append(dict(loc, op="renameColumn", old=o, new=n))
                elif tag == "modifyDataType" and tn:
                    t = tbl(tn, schema)
                    c = t["columns"].get(el.get("columnName"))
                    if c:
                        c["type"] = el.get("newDataType")
                    t["history"].append(dict(loc, op="modifyDataType", column=el.get("columnName"), new=el.get("newDataType")))
                elif tag in ("addNotNullConstraint", "dropNotNullConstraint") and tn:
                    t = tbl(tn, schema)
                    c = t["columns"].get(el.get("columnName"))
                    if c:
                        c["nullable"] = tag == "dropNotNullConstraint"
                    t["history"].append(dict(loc, op=tag, column=el.get("columnName")))
                elif tag == "dropTable" and tn:
                    t = tbl(tn, schema)
                    t["dropped"] = loc
                    t["history"].append(dict(loc, op="dropTable"))
                elif tag == "renameTable":
                    o, n = el.get("oldTableName"), el.get("newTableName")
                    if o in tables:
                        t = tables.pop(o)
                        t["name"] = n
                        t["renamed_from"] = o
                        tables[n] = t
                        t["history"].append(dict(loc, op="renameTable", old=o))
                elif tag == "addForeignKeyConstraint":
                    bt = el.get("baseTableName")
                    if bt:
                        tbl(bt, schema)["fks"].append({"name": el.get("constraintName"), "columns": el.get("baseColumnNames"),
                                                       "ref_table": el.get("referencedTableName"), "ref_columns": el.get("referencedColumnNames"),
                                                       "on_delete": el.get("onDelete"), **loc})
                elif tag == "dropForeignKeyConstraint":
                    bt = el.get("baseTableName")
                    if bt in tables:
                        tables[bt]["fks"] = [f for f in tables[bt]["fks"] if f["name"] != el.get("constraintName")]
                elif tag == "addUniqueConstraint" and tn:
                    tbl(tn, schema)["uniques"].append({"name": el.get("constraintName"), "columns": el.get("columnNames"), **loc})
                elif tag == "addPrimaryKey" and tn:
                    t = tbl(tn, schema)
                    for cn in (el.get("columnNames") or "").split(","):
                        if cn.strip() in t["columns"]:
                            t["columns"][cn.strip()]["pk"] = True
                elif tag == "createIndex" and tn:
                    tbl(tn, schema)["indexes"].append({"name": el.get("indexName"), "unique": el.get("unique"),
                                                       "columns": ",".join(c.get("name") for c in el if isinstance(c.tag, str) and c.get("name")), **loc})
                elif tag in ("insert", "update", "delete") and tn in SPECIAL:
                    vals = {}
                    for c in el:
                        if isinstance(c.tag, str) and etree.QName(c).localname == "column":
                            v = c.get("value") or c.get("valueNumeric") or c.get("valueBoolean") or c.get("valueComputed") or c.get("valueDate")
                            vals[c.get("name")] = redact(c.get("name"), v) if v else v
                    wh = next((x.text for x in el if isinstance(x.tag, str) and etree.QName(x).localname == "where"), None)
                    special[tn].append({"op": tag, "values": vals, "where": wh, **loc})
    for t in tables.values():
        t["columns"] = list(t["columns"].values())
        t["app_id"], t["app_rule"] = app_for_table(t["name"])
    live = {k: v for k, v in tables.items() if not v["dropped"]}
    return {"tables": list(live.values()), "dropped_tables": [k for k, v in tables.items() if v["dropped"]], "seed_data": special,
            "liquibase_ops": dict(ops), "liquibase_changesets": changesets, "liquibase_files_in_order": order}


if __name__ == "__main__":
    main()
