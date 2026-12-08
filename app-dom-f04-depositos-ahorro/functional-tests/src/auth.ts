/** Casos de autorización (AUTH): catálogo de permisos y aplicación efectiva de permisos sobre un usuario sintético. */
import { brief, Resp } from './http.js';
import { DF, T } from './dates.js';
import { savingsProductBody } from './fixtures.js';
import type { Case, Ctx, Outcome, Req } from './types.js';
import { fail, pass } from './types.js';

const PASSWORD = 'Fx7#kQ2!mP9@zL';
const READ_ONLY = [
  'READ_SAVINGSACCOUNT',
  'READ_SAVINGSPRODUCT',
  'READ_FIXEDDEPOSITACCOUNT',
  'READ_RECURRINGDEPOSITACCOUNT',
];
const ENFORCED = [
  ...READ_ONLY,
  'DEPOSIT_SAVINGSACCOUNT',
  'APPROVE_SAVINGSACCOUNT',
  'CREATE_SAVINGSPRODUCT',
  'WITHDRAWAL_SAVINGSACCOUNT',
];

const catalog = (c: Ctx) =>
  c.lazy('permissions', async () => {
    const r = await c.h.get('/v1/permissions');
    return new Set<string>((r.json ?? []).map((p: any) => p.code));
  });

const scratchRole = (c: Ctx) =>
  c.lazy(
    'scratchRole',
    async () =>
      (
        await c.h.post('/v1/roles', {
          name: `Permisos checker ${c.w.run}`,
          description: 'Rol sintético para verificar permisos',
        })
      ).json?.resourceId as number,
  );

const readOnlyUser = (c: Ctx) =>
  c.lazy('readOnlyUser', async () => {
    const role = await c.h.post('/v1/roles', {
      name: `Consulta ahorro ${c.w.run}`,
      description: 'Rol sintético de solo lectura',
    });
    await c.h.put(`/v1/roles/${role.json?.resourceId}/permissions`, {
      permissions: Object.fromEntries(READ_ONLY.map((p) => [p, true])),
    });
    const username = `consulta.${c.w.run}`.toLowerCase();
    const u = await c.h.post('/v1/users', {
      username,
      firstname: 'Consulta',
      lastname: 'Ahorro',
      email: 'consulta@example.invalid',
      officeId: 1,
      roles: [role.json?.resourceId],
      sendPasswordToEmail: false,
      password: PASSWORD,
      repeatPassword: PASSWORD,
      passwordNeverExpires: true,
    });
    if (u.status >= 300) throw new Error(`alta usuario: ${brief(u)}`);
    return c.h.as(username, PASSWORD);
  });

export const buildAuthCases = (reqs: Req[]): Case[] => {
  const auth = reqs.filter((r) => r.type === 'AUTH');
  const cases: Case[] = auth.map((r) => ({
    id: `TC-${r.id}`,
    family: 'Autorización',
    title: `Permiso ${r.permission} registrado en el catálogo`,
    reqs: [r.id],
    actor: 'Administrador de seguridad',
    precondition: 'Usuario administrador autenticado',
    data: `Código de permiso ${r.permission}`,
    action: 'GET /v1/permissions y, si no se lista, PUT /v1/roles/{id}/permissions',
    expected: `El permiso ${r.permission} existe: figura en el catálogo o puede asignarse a un rol`,
    run: async (c: Ctx): Promise<Outcome> => {
      const code = r.permission ?? '';
      if ((await catalog(c)).has(code)) return pass(`${code} presente en GET /v1/permissions`);
      const role = await scratchRole(c);
      const a = await c.h.put(`/v1/roles/${role}/permissions`, { permissions: { [code]: true } });
      return a.status === 200
        ? pass(`${code} no se lista en GET /v1/permissions, pero es asignable a un rol: ${brief(a)}`)
        : fail(`${code} ausente del catálogo y no asignable: ${brief(a)}`);
    },
  }));
  const steps: [string, (h: any, c: Ctx, id: number) => Promise<Resp>, number[]][] = [
    ['Consulta de cuenta (READ_SAVINGSACCOUNT)', (h, _c, id) => h.get(`/v1/savingsaccounts/${id}`), [200]],
    ['Consulta de productos (READ_SAVINGSPRODUCT)', (h) => h.get('/v1/savingsproducts'), [200]],
    [
      'Ingreso sin DEPOSIT_SAVINGSACCOUNT',
      (h, c, id) =>
        h.post(
          `/v1/savingsaccounts/${id}/transactions`,
          { transactionDate: T(0), transactionAmount: 10, paymentTypeId: c.w.paymentTypeId, ...DF },
          { command: 'deposit' },
        ),
      [403],
    ],
    [
      'Reintegro sin WITHDRAWAL_SAVINGSACCOUNT',
      (h, c, id) =>
        h.post(
          `/v1/savingsaccounts/${id}/transactions`,
          { transactionDate: T(0), transactionAmount: 10, paymentTypeId: c.w.paymentTypeId, ...DF },
          { command: 'withdrawal' },
        ),
      [403],
    ],
    [
      'Aprobación sin APPROVE_SAVINGSACCOUNT',
      (h, c) =>
        c.ops
          .submitSavings()
          .then((p) =>
            h.post(`/v1/savingsaccounts/${p}`, { approvedOnDate: T(0), ...DF }, { command: 'approve' }),
          ),
      [403],
    ],
    [
      'Alta de producto sin CREATE_SAVINGSPRODUCT',
      (h) => h.post('/v1/savingsproducts', savingsProductBody(`Z${Date.now().toString(36)}`)),
      [403],
    ],
  ];
  cases.push({
    id: 'TC-AUTH-ENF-01',
    family: 'Autorización',
    title: 'Aplicación efectiva de permisos a un usuario de solo lectura',
    reqs: auth.filter((r) => ENFORCED.includes(r.permission ?? '')).map((r) => r.id),
    actor: 'Usuario con rol de solo lectura',
    precondition: `Rol con ${READ_ONLY.join(', ')}; cuenta activa con saldo 100`,
    data: 'Usuario y rol sintéticos',
    action: 'Consulta, ingreso, reintegro, aprobación y alta de producto con el usuario de solo lectura',
    expected: 'Consultas 200; operaciones de escritura 403 (error.msg.not.authorized)',
    run: async (c: Ctx) => {
      const h = await readOnlyUser(c);
      const id = await c.ops.activeSavings(100);
      const lines: string[] = [];
      let ok = true;
      for (const [label, f, exp] of steps) {
        const r = await f(h, c, id);
        const good = exp.includes(r.status);
        ok &&= good;
        lines.push(`${good ? '✔' : '✘'} ${label}: ${brief(r)}`);
      }
      return { verdict: ok ? 'PASS' : 'FAIL', observed: lines.join('\n') };
    },
  });
  cases.push({
    id: 'TC-AUTH-ENF-02',
    family: 'Autorización',
    title: 'Credenciales inválidas',
    reqs: [],
    actor: 'Usuario no autenticado',
    precondition: '—',
    data: 'Usuario mifos con contraseña incorrecta',
    action: 'GET /v1/savingsaccounts',
    expected: 'HTTP 401',
    run: async (c: Ctx) => {
      const r = await c.h.as('mifos', 'incorrecta').get('/v1/savingsaccounts');
      return r.status === 401 ? pass(brief(r)) : fail(brief(r));
    },
  });
  return cases;
};
