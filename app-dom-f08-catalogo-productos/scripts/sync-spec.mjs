// Genera packages/shared/src/generated/spec.json a partir de la especificación TO-BE de DOM-F08
// (functional-requirements.jsonl, inherited-requirements.csv, contracts/openapi.json, data-model.json).
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const specDir = join(root, '..', 'dominios to-be_fineract', 'DOM-F08-Producto-Precios');

const parseCsv = (text) => {
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') {
        cell += '"';
        i++;
      } else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"') quoted = true;
    else if (c === ',') {
      row.push(cell);
      cell = '';
    } else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
    } else cell += c;
  }
  if (cell || row.length) rows.push([...row, cell]);
  const [head, ...body] = rows.filter((r) => r.length > 1);
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
};

const frs = readFileSync(join(specDir, 'functional-requirements.jsonl'), 'utf8')
  .split('\n')
  .filter(Boolean)
  .map((l) => JSON.parse(l));
const inherited = parseCsv(readFileSync(join(specDir, 'inherited-requirements.csv'), 'utf8'));
const openapi = JSON.parse(readFileSync(join(specDir, 'contracts', 'openapi.json'), 'utf8'));
const dataModel = JSON.parse(readFileSync(join(specDir, 'data-model.json'), 'utf8'));

const count = (arr, key) =>
  Object.entries(arr.reduce((acc, r) => ({ ...acc, [r[key]]: (acc[r[key]] ?? 0) + 1 }), {}))
    .map(([k, v]) => ({ key: k, count: v }))
    .sort((a, b) => b.count - a.count);

const operations = [];
for (const [path, methods] of Object.entries(openapi.paths)) {
  for (const [method, op] of Object.entries(methods)) {
    if (typeof op !== 'object' || !op.operationId) continue;
    operations.push({
      method: method.toUpperCase(),
      path,
      operationId: op.operationId,
      summary: op.summary ?? '',
      asIsApplication: op['x-as-is']?.application ?? null,
      asIsClass: op['x-as-is']?.class ?? null,
      requirements: op['x-as-is']?.requirements ?? [],
    });
  }
}

const spec = {
  domainId: 'DOM-F08',
  domainName: 'Catálogo de Productos y Precios',
  status: 'PROPOSED',
  source: 'dominios to-be_fineract/DOM-F08-Producto-Precios',
  functionalRequirements: frs.map((r) => ({
    id: r.requirement_id,
    title: r.title,
    description: r.description,
    sourceRequirementCount: (r.source_requirements ?? []).length,
    sourceApplications: r.source_applications ?? [],
    mappingTypes: r.mapping_types ?? [],
    status: r.status,
  })),
  inherited: {
    total: inherited.length,
    byCapability: count(inherited, 'capability'),
    byType: count(inherited, 'requirement_type'),
    byMappingType: count(inherited, 'mapping_type'),
    byApplication: count(inherited, 'as_is_application'),
    byApproval: count(inherited, 'approval_status'),
  },
  contract: { openapi: openapi.openapi, operations },
  tables: dataModel.tables.map((t) => ({
    name: t.name,
    columns: t.columns.length,
    requirement: t.as_is_requirement,
  })),
};

const out = join(root, 'packages', 'shared', 'src', 'generated', 'spec.json');
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify(spec, null, 2) + '\n');
console.log(
  `spec.json: ${spec.functionalRequirements.length} FR, ${spec.inherited.total} heredados, ${operations.length} operaciones, ${spec.tables.length} tablas`,
);
