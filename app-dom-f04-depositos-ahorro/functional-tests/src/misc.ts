/** Casos de datos (DATA), procesos batch/COB (BAT), configuración (CFG) e interfaz (UI). */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { brief } from './http.js';
import { savingsProductBody } from './fixtures.js';
import type { Case, Ctx, Outcome, Req } from './types.js';
import { fail, pass } from './types.js';

const ENTITY_TABLE: Record<string, string> = {
  DepositPreClosureDetail: 'm_deposit_account_term_and_preclosure',
  DepositTermDetail: 'm_deposit_account_term_and_preclosure',
  DepositProductAmountDetails: 'm_deposit_product_term_and_preclosure',
  DepositRecurringDetail: 'm_deposit_account_recurring_detail',
  FixedDepositAccount: 'm_savings_account',
  RecurringDepositAccount: 'm_savings_account',
  FixedDepositProduct: 'm_savings_product',
  RecurringDepositProduct: 'm_savings_product',
  SavingsAccountSummary: 'm_savings_account',
};

const tableColumns = (c: Ctx): Promise<Record<string, string[]>> =>
  c.lazy('datamodel', async () => {
    if (c.target.key === 'as-is') {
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
          "select table_name, column_name from information_schema.columns where table_schema='public'",
        ],
        { encoding: 'utf8' },
      );
      const m: Record<string, string[]> = {};
      for (const l of out.trim().split('\n')) {
        const [t, col] = l.split('|');
        (m[t] ??= []).push(col);
      }
      return m;
    }
    return (await c.h.get('/v1/internal/datamodel')).json?.tables ?? {};
  });

const jobs = (c: Ctx) => c.lazy('jobs', async () => (await c.h.get('/v1/jobs')).json ?? []);

const runJob = async (c: Ctx, job: any) => {
  const before = (await c.h.get(`/v1/jobs/${job.jobId}/runhistory`)).json?.totalFilteredRecords ?? 0;
  const r = await c.h.post(`/v1/jobs/${job.jobId}`, {}, { command: 'executeJob' });
  if (r.status >= 300) return { r, run: null };
  for (let i = 0; i < 60; i++) {
    await new Promise((s) => setTimeout(s, 1000));
    const h = (await c.h.get(`/v1/jobs/${job.jobId}/runhistory`)).json;
    if ((h?.totalFilteredRecords ?? 0) > before) return { r, run: h.pageItems?.[0] };
  }
  return { r, run: null };
};

export const buildMiscCases = (reqs: Req[]): Case[] => {
  const cases: Case[] = [];
  for (const r of reqs.filter((x) => x.type === 'DATA')) {
    const tbl = /«([a-z_]+)»/.exec(r.description)?.[1] ?? /tabla ([a-z_]+)/.exec(r.title)?.[1];
    const entity = /Estructura (?:entity|embeddable) (\w+)/.exec(r.title)?.[1];
    const table = tbl ?? (entity ? ENTITY_TABLE[entity] : undefined);
    const cols = Number(/con (\d+) columnas/.exec(r.description)?.[1] ?? NaN);
    const base: Omit<Case, 'run'> = {
      id: `TC-${r.id}`,
      family: 'Datos',
      title: r.title,
      reqs: [r.id],
      actor: 'Sistema',
      precondition: 'Esquema desplegado',
      data: table ?? '—',
      action: 'Inspección del esquema persistido',
      expected: table
        ? `Existe la tabla ${table}${Number.isFinite(cols) ? ` con ${cols} columnas` : ''}`
        : 'Estructura localizada',
    };
    if (!table) {
      cases.push({
        ...base,
        notExecutable:
          'La tabla de la entidad no se localizó en los changelogs procesados (no observable en el esquema)',
      });
      continue;
    }
    cases.push({
      ...base,
      run: async (c) => {
        const m = await tableColumns(c);
        const got = m[table];
        if (!got) return fail(`Tabla ${table} ausente`);
        if (Number.isFinite(cols) && got.length !== cols)
          return fail(`Tabla ${table} con ${got.length} columnas (esperadas ${cols})`);
        return pass(`Tabla ${table} con ${got.length} columnas`);
      },
    });
  }
  for (const r of reqs.filter((x) => x.type === 'BAT')) {
    const step = /Paso COB (\w+)/.exec(r.title)?.[1];
    const job = /Job «([^»]+)»/.exec(r.title)?.[1];
    const cron = /cron «([^»]+)»/.exec(r.description)?.[1];
    cases.push({
      id: `TC-${r.id}`,
      family: 'Procesos batch y COB',
      title: r.title,
      reqs: [r.id],
      actor: 'Planificador',
      precondition: 'Jobs registrados',
      data: step ?? job ?? '—',
      action: step
        ? 'GET /v1/jobs/SAVINGS_CLOSE_OF_BUSINESS/available-steps'
        : `Consulta del job, verificación del cron y ejecución manual (command=executeJob)`,
      expected: step
        ? `El paso ${step} figura entre los pasos del COB de ahorro`
        : `Job registrado con cron «${cron}» y ejecución finalizada con estado success`,
      run: async (c: Ctx): Promise<Outcome> => {
        if (step) {
          const s = await c.h.get('/v1/jobs/SAVINGS_CLOSE_OF_BUSINESS/available-steps');
          return (s.json?.availableBusinessSteps ?? []).some((x: any) => x.stepName === step)
            ? pass(`${brief(s)} · ${step} disponible`)
            : fail(`${brief(s)} · ${step} no disponible`);
        }
        const j = (await jobs(c)).find((x: any) => x.displayName === job);
        if (!j) return fail(`Job «${job}» no registrado`);
        const lines = [`Job ${j.jobId} «${j.displayName}» cron «${j.cronExpression}» activo=${j.active}`];
        let ok = !cron || j.cronExpression === cron;
        if (!ok) lines.push(`✘ cron distinto del declarado «${cron}»`);
        let accountId: number | null = null;
        if (job === 'Post Interest For Savings') {
          const p = (
            await c.h.post(
              '/v1/savingsproducts',
              savingsProductBody(`J${Math.random().toString(36).slice(2, 7)}`),
            )
          ).json?.resourceId;
          accountId = await c.ops.activeSavings(1000, { productId: p });
        }
        const { r: er, run } = await runJob(c, j);
        lines.push(`${brief(er)} · ejecución ${run ? run.status : 'no registrada'}`);
        ok &&= run?.status === 'success';
        if (accountId) {
          const a = await c.h.get(`/v1/savingsaccounts/${accountId}`, { associations: 'transactions' });
          const posted = (a.json?.transactions ?? []).filter(
            (t: any) => t.transactionType?.interestPosting,
          ).length;
          lines.push(`${posted > 0 ? '✔' : '✘'} abonos de interés generados por el job: ${posted}`);
          ok &&= posted > 0;
        }
        return { verdict: ok ? 'PASS' : 'FAIL', observed: lines.join('\n') };
      },
    });
  }
  for (const r of reqs.filter((x) => x.type === 'CFG')) {
    const name = /«([^»]+)»/.exec(r.title)?.[1] ?? '';
    const full = /parámetro global «([^»]+)»/.exec(r.description)?.[1] ?? name;
    const enabled = /habilitado=(true|false)/.exec(r.description)?.[1];
    cases.push({
      id: `TC-${r.id}`,
      family: 'Configuración',
      title: r.title,
      reqs: [r.id],
      actor: 'Administrador',
      precondition: 'Configuración global inicial',
      data: full,
      action: `GET /v1/configurations/name/${full}`,
      expected: `Parámetro presente${enabled ? ` con enabled=${enabled}` : ''}`,
      run: async (c) => {
        const g = await c.h.get(`/v1/configurations/name/${full}`);
        if (g.status !== 200) return fail(brief(g));
        const ok = !enabled || String(g.json?.enabled) === enabled;
        return {
          verdict: ok ? 'PASS' : 'FAIL',
          observed: `${brief(g)} · enabled=${g.json?.enabled} value=${g.json?.value}`,
        };
      },
    });
  }
  for (const r of reqs.filter((x) => x.type === 'UI')) {
    cases.push({
      id: `TC-${r.id}`,
      family: 'Interfaz de usuario',
      title: r.title,
      reqs: [r.id],
      actor: 'Usuario de oficina',
      precondition: 'Interfaz desplegada',
      data: 'Escenarios Playwright',
      action: 'Ejecución de la batería E2E',
      expected: 'Pantallas de productos, cuentas, movimientos, depósitos e intereses operativas',
      run: async (c) => {
        if (c.target.key === 'as-is')
          return {
            verdict: 'NOT_ACCESSIBLE',
            observed:
              'Fineract es solo backend; la UI (openMF/web-app) es un repositorio externo no incluido en el análisis',
          };
        const f = join(import.meta.dirname, '../results/e2e.json');
        if (!existsSync(f))
          return { verdict: 'NOT_EXECUTABLE', observed: 'Sin resultados Playwright (results/e2e.json)' };
        const e = JSON.parse(readFileSync(f, 'utf8'));
        const st = e.stats ?? {};
        return (st.unexpected ?? 1) === 0
          ? pass(`Playwright: ${st.expected} escenarios OK`)
          : fail(`Playwright: ${st.unexpected} fallos de ${(st.expected ?? 0) + (st.unexpected ?? 0)}`);
      },
    });
  }
  return cases;
};
