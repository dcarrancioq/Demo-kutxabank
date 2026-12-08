"""Genera apps/api/prisma/schema.prisma desde el modelo de datos DOM-F04 (data-model.json, 20 tablas observadas en
los changelogs Liquibase de Fineract) más las tablas de adaptador (prefijo ext_) que replican, en modo lectura,
los datos de referencia de otros dominios que DOM-F04 consume por contrato."""
import json, pathlib, re
here = pathlib.Path(__file__).resolve().parent
app = here.parent
dm = json.loads((app.parent / 'dominios to-be_fineract/DOM-F04-Depositos-Ahorro/data-model.json').read_text())

def ptype(t):
    t = t.upper()
    if t.startswith(('BIGINT', 'INT', 'SMALLINT')): return 'Int'
    if t.startswith('DECIMAL'): return 'Float'
    if t.startswith('BOOLEAN'): return 'Boolean'
    if t == 'DATE': return 'String'
    if t.startswith(('TIMESTAMP', 'DATETIME', 'TIME')): return 'DateTime'
    return 'String'

def model_name(table):
    return ''.join(p.capitalize() for p in re.sub(r'^m_', '', table).split('_'))

out = ['// Generado por scripts/gen-prisma.py — no editar a mano.',
       '// Tablas del dominio DOM-F04: mismas tablas y columnas que el modelo observado en Fineract (data-model.json).',
       '// Fechas de negocio (DATE) como texto ISO yyyy-mm-dd; importes DECIMAL(19,6) como Float redondeado en la capa de dominio.',
       '// Las restricciones NOT NULL y las claves foráneas se aplican en la capa de dominio (Zod y servicios).',
       '', 'generator client {\n  provider = "prisma-client-js"\n}', '',
       'datasource db {\n  provider = "sqlite"\n  url      = env("DATABASE_URL")\n}', '']
for t in dm['tables']:
    pks = [c['name'] for c in t['columns'] if c['pk']]
    lines = [f'/// {t["name"]} — tabla DOM-F04 ({len(t["columns"])} columnas)', f'model {model_name(t["name"])} {{']
    for c in t['columns']:
        ty = ptype(c['type'])
        if c['pk'] and len(pks) == 1:
            attr = ' @id' + (' @default(autoincrement())' if c.get('autoincrement') or c['name'] == 'id' and ty == 'Int' else '')
            lines.append(f'  {c["name"]} {ty}{attr}')
        elif (len(pks) > 1 and c['pk']) or not pks:
            lines.append(f'  {c["name"]} {ty}')
        else:
            lines.append(f'  {c["name"]} {ty}?')
    if len(pks) > 1: lines.append(f'  @@id([{", ".join(pks)}])')
    if not pks:
        cols = [c['name'] for c in t['columns']]
        lines.append(f'  @@id([{", ".join(cols)}])')
    lines.append(f'  @@map("{t["name"]}")')
    lines.append('}')
    out += lines + ['']
out.append((here / 'ext-models.prisma').read_text())
(app / 'apps/api/prisma').mkdir(parents=True, exist_ok=True)
(app / 'apps/api/prisma/schema.prisma').write_text('\n'.join(out))
print('modelos de dominio:', len(dm['tables']))
