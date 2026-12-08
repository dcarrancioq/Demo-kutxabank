/**
 * Sincroniza la especificación DOM-F04 (requisitos heredados, contrato, eventos, modelo de datos) en
 * packages/shared/src/generated. Debe ejecutarse después de `npm run sync -w functional-tests`
 * (que lee el corpus del repositorio) y de scripts/extract-supported-params.py.
 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const app = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const repo = resolve(app, '..');
const spec = join(repo, 'dominios to-be_fineract/DOM-F04-Depositos-Ahorro');
const data = join(app, 'functional-tests/data');
const out = join(app, 'packages/shared/src/generated');
mkdirSync(out, { recursive: true });
const read = (p) => JSON.parse(readFileSync(p, 'utf8'));
const write = (name, value) => writeFileSync(join(out, name), JSON.stringify(value) + '\n');

const reqs = read(join(data, 'requirements.json'));
const param = (t) => /«([^»]+)»/.exec(t)?.[1] ?? null;

// Restricciones DataValidatorBuilder por método validador: el motor de validación TO-BE las ejecuta tal cual.
const rules = {};
for (const r of reqs) {
  if (r.type !== 'VAL' || !r.title.startsWith('Validar «')) continue;
  (rules[r.component] ??= []).push({ id: r.id, param: param(r.title), constraints: r.constraints ?? [] });
}
write('validation-rules.json', rules);

write(
  'requirements.json',
  reqs.map((r) => ({
    id: r.id,
    role: r.role,
    app: r.app,
    type: r.type,
    mapping: r.mapping,
    capability: r.capability,
    title: r.title,
    component: r.component,
    evidence: r.evidence,
  })),
);
write(
  'operations.json',
  read(join(data, 'operations.json')).map((o) => ({
    method: o.method,
    path: o.path,
    operationId: o.operationId,
    summary: o.summary,
    asIs: o.asIs,
  })),
);
const asyncapi = read(join(spec, 'contracts/asyncapi.json'));
write(
  'events.json',
  Object.entries(asyncapi.channels).map(([name, ch]) => ({ name, description: ch.description })),
);
const dm = read(join(spec, 'data-model.json'));
write(
  'data-model.json',
  dm.tables.map((t) => ({
    name: t.name,
    columns: t.columns.map((c) => c.name),
    requirement: t.as_is_requirement,
  })),
);

const jobs = reqs
  .filter((r) => r.type === 'BAT' && r.title.startsWith('Job'))
  .map((r) => {
    const [, displayName, name] = /Job «([^»]+)» \((\w+)\)/.exec(r.title);
    const [, cron] = /cron «([^»]+)»/.exec(r.description);
    return { requirement: r.id, name, displayName, cron, active: /activo=true/.test(r.description) };
  });
const steps = reqs
  .filter((r) => r.type === 'BAT' && r.title.startsWith('Paso COB'))
  .map((r) => ({
    requirement: r.id,
    stepName: /Paso COB (\w+)/.exec(r.title)[1],
    stepDescription: /paso «([^»]+)»/.exec(r.description)?.[1] ?? '',
  }));
write('jobs.json', { jobs, steps });

write(
  'configurations.json',
  reqs
    .filter((r) => r.type === 'CFG')
    .map((r) => {
      const d = r.description;
      const v = /valor inicial=([^,]+)/.exec(d)?.[1];
      return {
        requirement: r.id,
        name: /parámetro global «([^»]+)»/.exec(d)?.[1] ?? param(r.title),
        description: /\(([^)]*)\)/.exec(d)?.[1] ?? '',
        value: v && v !== 'N/D' ? Number(v) : null,
        enabled: /habilitado=true/.test(d),
        trapDoor: /trap-door=true/.test(d),
      };
    }),
);
write(
  'permissions.json',
  reqs.filter((r) => r.type === 'AUTH').map((r) => ({ requirement: r.id, code: r.permission })),
);
console.log(
  `Reglas de validación: ${Object.keys(rules).length} métodos · requisitos ${reqs.length} · jobs ${jobs.length} · pasos COB ${steps.length}`,
);
