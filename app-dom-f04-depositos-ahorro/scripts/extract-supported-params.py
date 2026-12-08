"""Extrae de Apache Fineract (checkout estático) los conjuntos de parámetros admitidos por cada método validador
(checkForUnsupportedParameters) para que DOM-F04 rechace los mismos parámetros no soportados que el AS-IS."""
import json, re, sys, pathlib
root = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
dirs = [root / 'fineract-savings/src/main/java', root / 'fineract-core/src/main/java/org/apache/fineract/portfolio/savings',
        root / 'fineract-core/src/main/java/org/apache/fineract/infrastructure/core']
files = [p for d in dirs for p in d.rglob('*.java')]
src = {p: p.read_text(errors='ignore') for p in files}
consts, sets, methods = {}, {}, {}
for p, s in src.items():
    for m in re.finditer(r'(?:static\s+final\s+)?String\s+(\w+)\s*=\s*"([^"]*)"\s*;', s):
        consts.setdefault(m.group(1), m.group(2))
for p, s in src.items():
    for m in re.finditer(r'Set<String>\s+(\w+)\s*=\s*new\s+HashSet<>\(\s*(?:Arrays\.asList|List\.of)\(([^;]*?)\)\s*\)\s*;', s, re.S):
        sets[m.group(1)] = [t.strip().split('.')[-1] for t in m.group(2).split(',') if t.strip()]
    for m in re.finditer(r'Set<String>\s+(\w+)\s*=\s*(\w+)\(\)\s*;', s):
        body = re.search(r'Set<String>\s+' + m.group(2) + r'\(\)\s*\{(.*?)\n    \}', s, re.S)
        if body:
            items = []
            for a in re.finditer(r'\.addAll\(([\w.]+)\)', body.group(1)): items.append('@' + a.group(1).split('.')[-1])
            for a in re.finditer(r'\.add\(([\w.]+)\)', body.group(1)): items.append(a.group(1).split('.')[-1])
            sets[m.group(1)] = items
def resolve(name, seen=()):
    res = set()
    for t in sets.get(name, []):
        if t.startswith('@'):
            if t[1:] not in seen: res |= resolve(t[1:], seen + (name,))
        elif t in consts: res.add(consts[t])
        elif t.startswith('"'): res.add(t.strip('"'))
    return res
for p, s in src.items():
    cls = p.stem
    for m in re.finditer(r'\n    (?:public|private|protected)[^\n;=]*?\s(\w+)\(([^)]*)\)\s*(?:throws [\w, ]+)?\{', s):
        start = m.end(); depth = 1; i = start
        while depth and i < len(s):
            depth += {'{': 1, '}': -1}.get(s[i], 0); i += 1
        body = s[start:i]
        for u in re.finditer(r'checkForUnsupportedParameters\([^,]+,\s*[^,]+,\s*(?:new HashSet<>\()?([\w.]+)', body):
            setname = u.group(1).split('.')[-1]
            # variable local creada a partir de un conjunto global
            local = re.search(r'Set<String>\s+' + setname + r'\s*=\s*new HashSet<>\(([\w.]+)\)', body)
            # conjunto local declarado con literales dentro del propio método (prevalece sobre homónimos de otros métodos)
            lit = re.search(r'Set<String>\s+' + setname + r'\s*=\s*new\s+HashSet<>\(\s*(?:Arrays\.asList|List\.of)\(([^;]*?)\)\s*\)\s*;', body, re.S)
            if lit:
                toks = [t.strip() for t in lit.group(1).split(',') if t.strip()]
                names = {t.strip('"') if t.startswith('"') else consts.get(t.split('.')[-1], t.split('.')[-1]) for t in toks}
            else:
                names = resolve(local.group(1).split('.')[-1]) if local else resolve(setname)
            for a in re.finditer(setname + r'\.add\(([\w.]+)\)', body):
                k = a.group(1).split('.')[-1]; names.add(consts.get(k, k))
            if names: methods[f'{cls}.{m.group(1)}'] = sorted(names)
out.write_text(json.dumps(methods, indent=1, sort_keys=True))
print(len(consts), 'constantes,', len(sets), 'conjuntos,', len(methods), 'métodos')
