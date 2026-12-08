/** Ejecuta el plan de pruebas funcionales contra un entorno (as-is | to-be) y guarda los resultados. */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Http, TARGETS } from './http.js';
import { Ops, setupWorld } from './fixtures.js';
import { buildPlan } from './plan.js';
import type { Ctx, Outcome, Req } from './types.js';

const key = (process.argv[2] ?? 'to-be') as keyof typeof TARGETS;
const only = process.argv[3] ? new RegExp(process.argv[3]) : null;
const target = TARGETS[key];
const dataDir = join(import.meta.dirname, '../data');
const reqs: Req[] = JSON.parse(readFileSync(join(dataDir, 'requirements.json'), 'utf8'));
const plan = buildPlan(reqs);

const asIsEvents = () => {
  try {
    const out = execFileSync(
      'docker',
      [
        'exec',
        process.env.ASIS_DB_CONTAINER ?? 'fineract-db',
        'psql',
        '-U',
        'postgres',
        '-d',
        'fineract_default',
        '-At',
        '-F',
        '|',
        '-c',
        'select type, aggregate_root_id from m_external_event order by id',
      ],
      { encoding: 'utf8' },
    );
    return out
      .trim()
      .split('\n')
      .filter(Boolean)
      .map((l) => {
        const [type, id] = l.split('|');
        return { type, aggregateRootId: id ? Number(id) : null };
      });
  } catch {
    return null;
  }
};

const main = async () => {
  const h = new Http(target);
  const started = new Date().toISOString();
  const health = await (
    key === 'as-is'
      ? new Http({ ...target, baseUrl: target.baseUrl.replace(/\/api$/, '') }).get('/actuator/health')
      : h.get('/health')
  ).catch((e) => ({ status: 0, text: String(e) }) as any);
  if (health.status !== 200) throw new Error(`${target.label} no responde (${health.status})`);
  const run = `${key === 'as-is' ? 'A' : 'B'}${Date.now().toString(36)}`;
  const w = await setupWorld(h, run);
  const ops = new Ops(h, w);
  const cache = new Map<string, Promise<unknown>>();
  const ctx: Ctx = {
    h,
    w,
    ops,
    target,
    lazy: (k, make) => {
      if (!cache.has(k)) cache.set(k, make());
      return cache.get(k) as any;
    },
    events: async () =>
      key === 'as-is' ? asIsEvents() : ((await h.get('/v1/internal/externalevents')).json ?? null),
  };
  const results: Record<string, Outcome & { ms: number }> = {};
  const runnable = plan.cases.filter((c) => c.run && (!only || only.test(c.id)));
  let i = 0;
  for (const c of runnable) {
    const t0 = Date.now();
    let out: Outcome;
    try {
      out = await c.run!(ctx);
    } catch (e: any) {
      out = {
        verdict: 'NOT_EXECUTABLE',
        observed: `Precondición no satisfecha: ${String(e?.message ?? e).slice(0, 400)}`,
      };
    }
    results[c.id] = { ...out, ms: Date.now() - t0 };
    if (++i % 50 === 0) process.stdout.write(`${i}/${runnable.length}\n`);
  }
  const file = join(import.meta.dirname, `../results/${key}.json`);
  const prev = only && existsSync(file) ? JSON.parse(readFileSync(file, 'utf8').toString() || '{}') : null;
  const summary = Object.values(results).reduce<Record<string, number>>(
    (a, r) => ((a[r.verdict] = (a[r.verdict] ?? 0) + 1), a),
    {},
  );
  writeFileSync(
    file,
    JSON.stringify(
      {
        target: { key, label: target.label, baseUrl: target.baseUrl },
        health: health.text?.slice(0, 200),
        started,
        finished: new Date().toISOString(),
        world: w,
        summary,
        results: { ...(prev?.results ?? {}), ...results },
      },
      null,
      1,
    ),
  );
  console.log(target.label, summary);
};
main().catch((e) => {
  console.error(e);
  process.exit(1);
});
