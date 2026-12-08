/**
 * Sincroniza el catálogo de requisitos (propietarios + consumidores) y las operaciones del contrato
 * DOM-F04 desde el corpus del repositorio (findings AS-IS y dominio TO-BE). Solo lectura.
 */
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const repo = resolve(import.meta.dirname, '../../..');
const spec = join(repo, 'dominios to-be_fineract/DOM-F04-Depositos-Ahorro');
const asis = join(repo, 'findings as-is_fineract');

const parseCsv = (text: string) => {
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = '';
  let q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"' && text[i + 1] === '"') {
        cell += '"';
        i++;
      } else if (ch === '"') q = false;
      else cell += ch;
    } else if (ch === '"') q = true;
    else if (ch === ',') {
      row.push(cell);
      cell = '';
    } else if (ch === '\n') {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
    } else if (ch !== '\r') cell += ch;
  }
  if (cell || row.length) {
    row.push(cell);
    rows.push(row);
  }
  const [head, ...body] = rows;
  return body.filter((r) => r.length > 1).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
};

const inherited = parseCsv(readFileSync(join(spec, 'inherited-requirements.csv'), 'utf8'));
const apps = new Set(inherited.map((r) => r.as_is_application));
const details = new Map<string, any>();
for (const dir of readdirSync(asis)) {
  const app = dir.slice(0, 7);
  if (!apps.has(app)) continue;
  for (const line of readFileSync(join(asis, dir, 'requirements.jsonl'), 'utf8').split('\n')) {
    if (!line.trim()) continue;
    const r = JSON.parse(line);
    details.set(r.requirement_id, r);
  }
}

const reqs = inherited.map((row) => {
  const d = details.get(row.requirement_id) ?? {};
  const ref = (d.code_references ?? [])[0] ?? {};
  return {
    id: row.requirement_id,
    role: row.role,
    app: row.as_is_application,
    type: row.requirement_type,
    mapping: row.mapping_type,
    capability: row.capability,
    applicability: row.applicability,
    title: row.title,
    description: d.functional_description ?? '',
    component: d.component ?? '',
    constraints: d.constraints ?? null,
    inputs: d.inputs ?? null,
    decisionRules: d.decision_rules ?? null,
    permission: d.permission ?? null,
    relatedCommand: d.related_command ?? null,
    actors: d.actors ?? [],
    acceptance: (d.acceptance_criteria ?? [])[0] ?? null,
    evidence: ref.url ?? null,
    file: ref.file ?? null,
    lines: ref.lines ?? null,
  };
});

const openapi = JSON.parse(readFileSync(join(spec, 'contracts/openapi.json'), 'utf8'));
const operations: any[] = [];
for (const [path, item] of Object.entries<any>(openapi.paths)) {
  for (const [method, op] of Object.entries<any>(item)) {
    if (!['get', 'post', 'put', 'delete'].includes(method)) continue;
    operations.push({
      method: method.toUpperCase(),
      path,
      operationId: op.operationId,
      summary: op.summary,
      asIs: op['x-as-is'],
      queryParams: (op.parameters ?? []).filter((p: any) => p.in === 'query').map((p: any) => p.name),
    });
  }
}
const asyncapi = JSON.parse(readFileSync(join(spec, 'contracts/asyncapi.json'), 'utf8'));

writeFileSync(join(import.meta.dirname, '../data/requirements.json'), JSON.stringify(reqs, null, 1));
writeFileSync(join(import.meta.dirname, '../data/operations.json'), JSON.stringify(operations, null, 1));
writeFileSync(join(import.meta.dirname, '../data/events.json'), JSON.stringify(asyncapi, null, 1));
console.log(
  `requisitos=${reqs.length} (sin detalle=${reqs.filter((r) => !r.description).length}) operaciones=${operations.length}`,
);
