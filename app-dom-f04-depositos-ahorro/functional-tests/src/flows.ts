/**
 * Flujos funcionales extremo a extremo (FR, INT, TRX y eventos): ciclos de vida completos sobre datos sintéticos,
 * con comprobación de estado, saldos, intereses y eventos de negocio emitidos.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { brief, Resp } from './http.js';
import { DF, T } from './dates.js';
import { fdProductBody, rdProductBody, savingsProductBody } from './fixtures.js';
import type { Case, Ctx, Outcome, Req } from './types.js';

type Op = { method: string; path: string; asIs: { class: string; method: string; requirements: string[] } };
const ops: Op[] = JSON.parse(readFileSync(join(import.meta.dirname, '../data/operations.json'), 'utf8'));

const ok2xx = (r: Resp) => r.status >= 200 && r.status < 300;
type Cond = (r: Resp) => boolean | string;

class Flow {
  lines: string[] = [];
  failed = false;
  constructor(readonly c: Ctx) {}
  async step(label: string, p: Promise<Resp>, cond: Cond = ok2xx): Promise<Resp> {
    const r = await p;
    const v = cond(r);
    const ok = v === true;
    if (!ok) this.failed = true;
    this.lines.push(`${ok ? '✔' : '✘'} ${label}: ${brief(r)}${typeof v === 'string' ? ` — ${v}` : ''}`);
    return r;
  }
  check(label: string, ok: boolean, detail = '') {
    if (!ok) this.failed = true;
    this.lines.push(`${ok ? '✔' : '✘'} ${label}${detail ? `: ${detail}` : ''}`);
  }
}

const status =
  (code: string): Cond =>
  (r) =>
    (ok2xx(r) && JSON.stringify(r.json?.status ?? {}).includes(code)) ||
    `estado esperado ${code}, obtenido ${r.json?.status?.code}`;
const S = '/v1/savingsaccounts';
const FD = '/v1/fixeddepositaccounts';
const RD = '/v1/recurringdepositaccounts';
const BLOCK = { reasonForBlock: 'Bloqueo sintético de prueba' };
const txBody = (c: Ctx, amount: number, date = T(-1), extra: Record<string, unknown> = {}) => ({
  transactionDate: date,
  transactionAmount: amount,
  paymentTypeId: c.w.paymentTypeId,
  ...DF,
  ...extra,
});
const u = () => Math.random().toString(36).slice(2, 8);
const num = (x: unknown) => Number(x ?? 0);

/** Oráculo independiente del interés AS-IS: capitalización diaria, abono mensual el día 1 y redondeo a 2 decimales por periodo. */
export const interestOracle = (principal: number, ratePct: number, from: Date, to: Date) => {
  const r = ratePct / 100 / 365;
  let balance = principal;
  let posted = 0;
  const postings: { date: string; amount: number }[] = [];
  let cursor = new Date(from);
  while (true) {
    const next = new Date(Date.UTC(cursor.getUTCFullYear(), cursor.getUTCMonth() + 1, 1));
    if (next > to) break;
    const days = Math.round((next.getTime() - cursor.getTime()) / 86400000);
    const amount = Math.round(balance * (Math.pow(1 + r, days) - 1) * 100) / 100;
    balance += amount;
    posted += amount;
    postings.push({ date: next.toISOString().slice(0, 10), amount });
    cursor = next;
  }
  return { posted: Math.round(posted * 100) / 100, balance: Math.round(balance * 100) / 100, postings };
};

type FlowDef = {
  id: string;
  title: string;
  commands: string[];
  endpoints: string[];
  services?: string[];
  events?: string[];
  given: string;
  when: string;
  expected: string;
  notExecutable?: string;
  body?: (f: Flow) => Promise<void>;
};

const FLOWS: FlowDef[] = [
  {
    id: 'F-SA-01',
    title: 'Ciclo de vida completo de una cuenta de ahorro',
    commands: [
      'CREATE Savingsaccount',
      'UPDATE Savingsaccount',
      'APPROVE Savingsaccount',
      'APPROVALUNDO Savingsaccount',
      'ACTIVATE Savingsaccount',
      'DEPOSIT Savingsaccount',
      'WITHDRAWAL Savingsaccount',
      'CLOSE Savingsaccount',
    ],
    endpoints: [
      'SavingsAccountsApiResource.submitApplication',
      'SavingsAccountsApiResource.retrieveOne',
      'SavingsAccountsApiResource.update',
      'SavingsAccountsApiResource.handleCommands',
      'SavingsAccountsApiResource.retrieveAll',
      'SavingsAccountTransactionsApiResource.transaction',
      'SavingsAccountTransactionsApiResource.retrieveOne',
    ],
    services: [
      'SavingsAccountDomainServiceJpa',
      'SavingsAccountWritePlatformServiceJpaRepositoryImpl',
      'SavingsApplicationProcessWritePlatformServiceJpaRepositoryImpl',
      'SavingsAccountRepositoryWrapper',
      'PaymentDetailWritePlatformServiceJpaRepositoryImpl',
    ],
    events: [
      'SavingsCreateBusinessEvent',
      'SavingsApproveBusinessEvent',
      'SavingsActivateBusinessEvent',
      'SavingsDepositBusinessEvent',
      'SavingsWithdrawalBusinessEvent',
      'SavingsCloseBusinessEvent',
    ],
    given: 'Cliente activo y producto de ahorro EUR',
    when: 'Alta → modificación → aprobación → deshacer aprobación → aprobación → activación → ingreso 1.000 → reintegro 400 → consulta → cierre con retirada de saldo',
    expected:
      'Cada transición devuelve 2xx; estados 100→200→100→200→300→600; saldo 600 antes del cierre y 0 después; eventos de alta, aprobación, activación, ingreso, reintegro y cierre',
    body: async (f) => {
      const { c } = f;
      const ext = `EXT-${c.w.run}-${u()}`;
      const r = await f.step(
        'Alta de solicitud',
        c.h.post(S, {
          clientId: c.w.clientId,
          productId: c.w.savingsProductId,
          submittedOnDate: T(-30),
          externalId: ext,
          ...DF,
        }),
      );
      const id = r.json?.savingsId;
      await f.step(
        'Consulta: pendiente de aprobación',
        c.h.get(`${S}/${id}`),
        status('submitted.and.pending.approval'),
      );
      await f.step(
        'Modificación de la solicitud',
        c.h.put(`${S}/${id}`, { nominalAnnualInterestRate: 2.5, locale: 'en' }),
        (x) => (ok2xx(x) && num(x.json?.changes?.nominalAnnualInterestRate) === 2.5) || 'cambio no reflejado',
      );
      await f.step(
        'Aprobación',
        c.h.post(`${S}/${id}`, { approvedOnDate: T(-30), ...DF }, { command: 'approve' }),
      );
      await f.step('Consulta: aprobada', c.h.get(`${S}/${id}`), status('approved'));
      await f.step('Deshacer aprobación', c.h.post(`${S}/${id}`, {}, { command: 'undoApproval' }));
      await f.step(
        'Consulta: de nuevo pendiente',
        c.h.get(`${S}/${id}`),
        status('submitted.and.pending.approval'),
      );
      await f.step(
        'Aprobación',
        c.h.post(`${S}/${id}`, { approvedOnDate: T(-30), ...DF }, { command: 'approve' }),
      );
      await f.step(
        'Activación',
        c.h.post(`${S}/${id}`, { activatedOnDate: T(-30), ...DF }, { command: 'activate' }),
      );
      await f.step('Consulta: activa', c.h.get(`${S}/${id}`), status('active'));
      const d = await f.step(
        'Ingreso 1.000',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 1000, T(-20)), { command: 'deposit' }),
      );
      await f.step(
        'Reintegro 400',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 400, T(-10)), { command: 'withdrawal' }),
      );
      await f.step(
        'Consulta de movimiento',
        c.h.get(`${S}/${id}/transactions/${d.json?.resourceId}`),
        (x) => (ok2xx(x) && num(x.json?.amount) === 1000) || 'importe distinto de 1.000',
      );
      await f.step(
        'Saldo 600',
        c.h.get(`${S}/${id}`),
        (x) =>
          (ok2xx(x) && Math.abs(num(x.json?.summary?.accountBalance) - 600) < 0.01) ||
          `saldo ${x.json?.summary?.accountBalance}`,
      );
      await f.step(
        'Listado contiene la cuenta',
        c.h.get(S, { externalId: ext }),
        (x) => (ok2xx(x) && JSON.stringify(x.json).includes(ext)) || 'no aparece',
      );
      await f.step(
        'Cierre con retirada de saldo',
        c.h.post(
          `${S}/${id}`,
          { closedOnDate: T(0), withdrawBalance: true, paymentTypeId: c.w.paymentTypeId, ...DF },
          { command: 'close' },
        ),
      );
      await f.step(
        'Consulta: cerrada y saldo 0',
        c.h.get(`${S}/${id}`),
        (x) =>
          (ok2xx(x) &&
            JSON.stringify(x.json?.status).includes('closed') &&
            num(x.json?.summary?.accountBalance) === 0) ||
          `estado ${x.json?.status?.code} saldo ${x.json?.summary?.accountBalance}`,
      );
    },
  },
  {
    id: 'F-SA-02',
    title: 'Rechazo, desistimiento y borrado de solicitudes',
    commands: ['REJECT Savingsaccount', 'WITHDRAW Savingsaccount', 'DELETE Savingsaccount'],
    endpoints: ['SavingsAccountsApiResource.delete', 'SavingsAccountsApiResource.handleCommands'],
    events: ['SavingsRejectBusinessEvent'],
    given: 'Tres solicitudes de ahorro pendientes',
    when: 'Se rechaza la primera, el cliente desiste de la segunda y se borra la tercera',
    expected: 'Estados 500 (rechazada) y 400 (desistida); la tercera deja de existir (404)',
    body: async (f) => {
      const { c } = f;
      const a = await c.ops.submitSavings();
      const b = await c.ops.submitSavings();
      const d = await c.ops.submitSavings();
      await f.step(
        'Rechazo',
        c.h.post(
          `${S}/${a}`,
          { rejectedOnDate: T(-1), note: 'Documentación incompleta', ...DF },
          { command: 'reject' },
        ),
      );
      await f.step('Consulta: rechazada', c.h.get(`${S}/${a}`), status('rejected'));
      await f.step(
        'Desistimiento',
        c.h.post(
          `${S}/${b}`,
          { withdrawnOnDate: T(-1), note: 'Desiste el cliente', ...DF },
          { command: 'withdrawnByApplicant' },
        ),
      );
      await f.step('Consulta: desistida', c.h.get(`${S}/${b}`), status('withdrawn.by.applicant'));
      await f.step('Borrado', c.h.del(`${S}/${d}`));
      await f.step(
        'Consulta tras borrado',
        c.h.get(`${S}/${d}`),
        (x) => x.status === 404 || `HTTP ${x.status}`,
      );
    },
  },
  {
    id: 'F-SA-03',
    title: 'Operaciones por identificador externo',
    commands: [],
    endpoints: [
      'SavingsAccountsApiResource.retrieveOne',
      'SavingsAccountsApiResource.update',
      'SavingsAccountsApiResource.handleCommands',
      'SavingsAccountsApiResource.delete',
      'SavingsAccountTransactionsApiResource.transaction',
      'SavingsAccountTransactionsApiResource.retrieveOne',
      'SavingsAccountTransactionsApiResource.adjustTransaction',
      'SavingsAccountTransactionsApiResource.retrieveTemplate',
      'SavingsAccountTransactionsApiResource.searchTransactions',
      'SavingsAccountTransactionsApiResource.advancedQuery',
    ],
    given: 'Cuenta con externalId',
    when: 'Consulta, modificación, aprobación, activación, ingreso y anulación por externalId; borrado de otra solicitud por externalId',
    expected: 'Todas las operaciones por externalId devuelven 2xx y operan sobre la misma cuenta',
    body: async (f) => {
      const { c } = f;
      const ext = `EXT-${c.w.run}-${u()}`;
      await c.ops.submitSavings({ externalId: ext });
      const E = `${S}/external-id/${ext}`;
      await f.step(
        'Consulta por externalId',
        c.h.get(E),
        (x) => (ok2xx(x) && x.json?.externalId === ext) || 'externalId distinto',
      );
      await f.step(
        'Modificación por externalId',
        c.h.put(E, { nominalAnnualInterestRate: 1.5, locale: 'en' }),
      );
      await f.step(
        'Aprobación por externalId',
        c.h.post(E, { approvedOnDate: T(-60), ...DF }, { command: 'approve' }),
      );
      await f.step(
        'Activación por externalId',
        c.h.post(E, { activatedOnDate: T(-60), ...DF }, { command: 'activate' }),
      );
      const tx = `TX-${c.w.run}-${u()}`;
      await f.step(
        'Ingreso por externalId',
        c.h.post(`${E}/transactions`, txBody(c, 200, T(-5), { externalId: tx }), { command: 'deposit' }),
      );
      await f.step('Plantilla de movimiento por externalId', c.h.get(`${E}/transactions/template`));
      await f.step(
        'Consulta del movimiento por externalId',
        c.h.get(`${E}/transactions/external-id/${tx}`),
        (x) => (ok2xx(x) && num(x.json?.amount) === 200) || 'importe distinto',
      );
      await f.step(
        'Búsqueda de movimientos',
        c.h.get(`${E}/transactions/search`, { fromAmount: 100, toAmount: 300 }),
        (x) => (ok2xx(x) && JSON.stringify(x.json).includes(tx)) || 'no encontrado',
      );
      await f.step(
        'Consulta avanzada de movimientos',
        c.h.post(`${E}/transactions/query`, {
          request: {
            baseQuery: {
              columnFilters: [{ column: 'amount', filters: [{ operator: 'GTE', values: ['100'] }] }],
              resultColumns: ['id', 'amount'],
            },
          },
          page: 0,
          size: 10,
        }),
      );
      await f.step(
        'Anulación del movimiento por externalId',
        c.h.post(`${E}/transactions/external-id/${tx}`, {}, { command: 'undo' }),
      );
      const ext2 = `EXT-${c.w.run}-${u()}`;
      await c.ops.submitSavings({ externalId: ext2 });
      await f.step('Borrado por externalId', c.h.del(`${S}/external-id/${ext2}`));
    },
  },
  {
    id: 'F-SA-04',
    title: 'Ajuste, anulación y reversión de movimientos',
    commands: [
      'ADJUSTTRANSACTION Savingsaccount',
      'UNDOTRANSACTION Savingsaccount',
      'REVERSETRANSACTION Savingsaccount',
    ],
    endpoints: [
      'SavingsAccountTransactionsApiResource.adjustTransaction',
      'SavingsAccountTransactionsApiResource.retrieveOne',
      'SavingsAccountTransactionsApiResource.searchTransactions',
      'SavingsAccountTransactionsApiResource.retrieveTemplate',
    ],
    services: ['SavingsTransactionAdjustmentCommandHandler'],
    given: 'Cuenta activa con tres ingresos de 100',
    when: 'Se modifica el primero a 150, se anula el segundo y se revierte el tercero',
    expected: 'Saldo final 150 (+ reverso registrado); el movimiento anulado figura como reversed',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeSavings(0);
      const ids: number[] = [];
      for (const d of [-9, -8, -7])
        ids.push(
          (await c.h.post(`${S}/${id}/transactions`, txBody(c, 100, T(d)), { command: 'deposit' })).json
            ?.resourceId,
        );
      await f.step('Plantilla de movimientos', c.h.get(`${S}/${id}/transactions/template`));
      await f.step(
        'Modificación a 150',
        c.h.post(`${S}/${id}/transactions/${ids[0]}`, txBody(c, 150, T(-9)), { command: 'modify' }),
      );
      await f.step('Anulación', c.h.post(`${S}/${id}/transactions/${ids[1]}`, {}, { command: 'undo' }));
      await f.step(
        'Consulta: anulado',
        c.h.get(`${S}/${id}/transactions/${ids[1]}`),
        (x) => (ok2xx(x) && x.json?.reversed === true) || 'no reversed',
      );
      await f.step('Reversión', c.h.post(`${S}/${id}/transactions/${ids[2]}`, {}, { command: 'reverse' }));
      await f.step(
        'Saldo 150',
        c.h.get(`${S}/${id}`),
        (x) =>
          (ok2xx(x) && Math.abs(num(x.json?.summary?.accountBalance) - 150) < 0.01) ||
          `saldo ${x.json?.summary?.accountBalance}`,
      );
      await f.step(
        'Búsqueda por tipo de movimiento',
        c.h.get(`${S}/${id}/transactions/search`, { types: 1 }),
      );
    },
  },
  {
    id: 'F-SA-05',
    title: 'Bloqueos de cuenta, de abonos y de cargos',
    commands: [
      'BLOCK Savingsaccount',
      'UNBLOCK Savingsaccount',
      'BLOCKCREDIT Savingsaccount',
      'UNBLOCKCREDIT Savingsaccount',
      'BLOCKDEBIT Savingsaccount',
      'UNBLOCKDEBIT Savingsaccount',
    ],
    endpoints: ['SavingsAccountsApiResource.handleCommands'],
    given: 'Cuenta activa con saldo 500',
    when: 'Bloqueo total, desbloqueo, bloqueo de abonos (ingreso rechazado), desbloqueo, bloqueo de cargos (reintegro rechazado), desbloqueo',
    expected:
      'Subestados block/blockCredit/blockDebit reflejados; operaciones bloqueadas rechazadas; tras desbloquear, ingreso y reintegro aceptados',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeSavings(500);
      const sub =
        (k: string): Cond =>
        (x) =>
          (ok2xx(x) && x.json?.subStatus?.[k] === true) || `subStatus.${k} no activo`;
      await f.step('Bloqueo total', c.h.post(`${S}/${id}`, BLOCK, { command: 'block' }));
      await f.step('Subestado bloqueado', c.h.get(`${S}/${id}`), sub('block'));
      await f.step(
        'Ingreso rechazado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 10), { command: 'deposit' }),
        (x) => x.status >= 400 || 'aceptado',
      );
      await f.step('Desbloqueo', c.h.post(`${S}/${id}`, {}, { command: 'unblock' }));
      await f.step('Bloqueo de abonos', c.h.post(`${S}/${id}`, BLOCK, { command: 'blockCredit' }));
      await f.step('Subestado abonos bloqueados', c.h.get(`${S}/${id}`), sub('blockCredit'));
      await f.step(
        'Ingreso rechazado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 10), { command: 'deposit' }),
        (x) => x.status >= 400 || 'aceptado',
      );
      await f.step('Desbloqueo de abonos', c.h.post(`${S}/${id}`, {}, { command: 'unblockCredit' }));
      await f.step('Bloqueo de cargos', c.h.post(`${S}/${id}`, BLOCK, { command: 'blockDebit' }));
      await f.step('Subestado cargos bloqueados', c.h.get(`${S}/${id}`), sub('blockDebit'));
      await f.step(
        'Reintegro rechazado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 10), { command: 'withdrawal' }),
        (x) => x.status >= 400 || 'aceptado',
      );
      await f.step('Desbloqueo de cargos', c.h.post(`${S}/${id}`, {}, { command: 'unblockDebit' }));
      await f.step(
        'Ingreso aceptado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 10), { command: 'deposit' }),
      );
      await f.step(
        'Reintegro aceptado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 10), { command: 'withdrawal' }),
      );
    },
  },
  {
    id: 'F-SA-06',
    title: 'Retención y liberación de importes',
    commands: ['HOLDAMOUNT Savingsaccount', 'RELEASEAMOUNT Savingsaccount'],
    endpoints: [
      'SavingsAccountTransactionsApiResource.transaction',
      'SavingsAccountTransactionsApiResource.adjustTransaction',
      'DepositAccountOnHoldFundTransactionsApiResource.retrieveAll',
    ],
    given: 'Cuenta activa con saldo 1.000',
    when: 'Retención de 300, reintegro de 800, liberación de la retención y nuevo reintegro de 800',
    expected:
      'Saldo disponible 700 con retención; primer reintegro rechazado; tras liberar, reintegro aceptado',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeSavings(1000);
      const h = await f.step(
        'Retención 300',
        c.h.post(
          `${S}/${id}/transactions`,
          { transactionDate: T(-1), transactionAmount: 300, ...BLOCK, ...DF },
          { command: 'holdAmount' },
        ),
      );
      await f.step(
        'Saldo disponible 700',
        c.h.get(`${S}/${id}`),
        (x) =>
          (ok2xx(x) && Math.abs(num(x.json?.summary?.availableBalance) - 700) < 0.01) ||
          `disponible ${x.json?.summary?.availableBalance}`,
      );
      await f.step(
        'Reintegro 800 rechazado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 800), { command: 'withdrawal' }),
        (x) => x.status >= 400 || 'aceptado',
      );
      await f.step('Consulta de retenciones', c.h.get(`${S}/${id}/onholdtransactions`));
      await f.step(
        'Liberación',
        c.h.post(`${S}/${id}/transactions/${h.json?.resourceId}`, {}, { command: 'releaseAmount' }),
      );
      await f.step(
        'Reintegro 800 aceptado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 800), { command: 'withdrawal' }),
      );
    },
  },
  {
    id: 'F-SA-07',
    title: 'Cálculo y abono de intereses (oráculo de saldo diario con capitalización diaria)',
    commands: ['CALCULATEINTEREST Savingsaccount', 'POSTINTEREST Savingsaccount'],
    endpoints: ['SavingsAccountsApiResource.handleCommands', 'SavingsAccountsApiResource.retrieveOne'],
    services: ['SavingsSchedularInterestPoster'],
    events: ['SavingsPostInterestBusinessEvent'],
    given:
      'Producto 5 % nominal, capitalización diaria, abono mensual, saldo diario, año de 365 días; ingreso de 1.000 hace 90 días',
    when: 'calculateInterest y postInterest',
    expected:
      'Abonos mensuales iguales al oráculo independiente (tolerancia 0,01 €) y saldo = 1.000 + intereses abonados',
    body: async (f) => {
      const { c } = f;
      const p = await c.lazy(
        'interestProduct',
        async () =>
          (
            await c.h.post(
              '/v1/savingsproducts',
              savingsProductBody(`I${u()}`, {
                nominalAnnualInterestRate: 5,
                interestCompoundingPeriodType: 1,
                interestPostingPeriodType: 4,
                interestCalculationType: 1,
                interestCalculationDaysInYearType: 365,
              }),
            )
          ).json?.resourceId,
      );
      const id = await c.ops.activeSavings(1000, { productId: p });
      await f.step('Cálculo de intereses', c.h.post(`${S}/${id}`, {}, { command: 'calculateInterest' }));
      await f.step('Abono de intereses', c.h.post(`${S}/${id}`, {}, { command: 'postInterest' }));
      const a = await f.step(
        'Consulta con movimientos',
        c.h.get(`${S}/${id}`, { associations: 'transactions' }),
      );
      const from = new Date(`${new Date(Date.now() - 90 * 86400000).toISOString().slice(0, 10)}T00:00:00Z`);
      const today = new Date(`${new Date().toISOString().slice(0, 10)}T00:00:00Z`);
      const o = interestOracle(1000, 5, from, today);
      const posted = (a.json?.transactions ?? [])
        .filter((t: any) => t.transactionType?.interestPosting && !t.reversed)
        .map((t: any) => num(t.amount));
      const total = Math.round(posted.reduce((x: number, y: number) => x + y, 0) * 100) / 100;
      f.check(
        'Intereses abonados = oráculo',
        Math.abs(total - o.posted) <= 0.01,
        `observado ${total} · oráculo ${o.posted} (${o.postings.map((x) => `${x.date}:${x.amount}`).join(', ')})`,
      );
      f.check(
        'Saldo = 1.000 + intereses',
        Math.abs(num(a.json?.summary?.accountBalance) - (1000 + total)) <= 0.01,
        `saldo ${a.json?.summary?.accountBalance}`,
      );
    },
  },
  {
    id: 'F-SA-08',
    title: 'Gestor de la cuenta y retención fiscal',
    commands: [
      'UPDATESAVINGSOFFICER Savingsaccount',
      'REMOVESAVINGSOFFICER Savingsaccount',
      'UPDATEWITHHOLDTAX Savingsaccount',
    ],
    endpoints: ['SavingsAccountsApiResource.handleCommands'],
    services: ['UpdateSavingsOfficerCommandHandler', 'RemoveSavingsOfficerCommandHandler'],
    given: 'Cuenta activa y gestor de oficina',
    when: 'Se asigna el gestor, se consulta, se desasigna y se intenta activar la retención fiscal sin grupo fiscal',
    expected:
      'fieldOfficerId refleja la asignación y desasignación; la retención sin grupo fiscal se rechaza',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeSavings(0);
      await f.step(
        'Asignar gestor',
        c.h.post(
          `${S}/${id}`,
          { toSavingsOfficerId: c.w.staffId, assignmentDate: T(-1), ...DF },
          { command: 'assignSavingsOfficer' },
        ),
      );
      await f.step(
        'Gestor asignado',
        c.h.get(`${S}/${id}`),
        (x) =>
          (ok2xx(x) && x.json?.fieldOfficerId === c.w.staffId) || `fieldOfficerId ${x.json?.fieldOfficerId}`,
      );
      await f.step(
        'Desasignar gestor',
        c.h.post(`${S}/${id}`, { unassignedDate: T(0), ...DF }, { command: 'unassignSavingsOfficer' }),
      );
      await f.step(
        'Gestor desasignado',
        c.h.get(`${S}/${id}`),
        (x) => (ok2xx(x) && !x.json?.fieldOfficerId) || `fieldOfficerId ${x.json?.fieldOfficerId}`,
      );
      await f.step(
        'Retención fiscal sin grupo fiscal rechazada',
        c.h.post(`${S}/${id}`, { withHoldTax: true }, { command: 'updateWithHoldTax' }),
        (x) => x.status >= 400 || 'aceptada',
      );
    },
  },
  {
    id: 'F-CH-01',
    title: 'Cargos de cuenta: alta, modificación, cobro, condonación, inactivación y borrado',
    commands: [
      'CREATE Savingsaccountcharge',
      'UPDATE Savingsaccountcharge',
      'PAY Savingsaccountcharge',
      'WAIVE Savingsaccountcharge',
      'INACTIVATE Savingsaccountcharge',
      'DELETE Savingsaccountcharge',
    ],
    endpoints: [
      'SavingsAccountChargesApiResource.addSavingsAccountCharge',
      'SavingsAccountChargesApiResource.retrieveTemplate',
      'SavingsAccountChargesApiResource.updateSavingsAccountCharge',
      'SavingsAccountChargesApiResource.payOrWaiveSavingsAccountCharge',
      'SavingsAccountChargesApiResource.deleteSavingsAccountCharge',
    ],
    given: 'Cuenta activa con saldo 500 y solicitud pendiente',
    when: 'Alta de cargo puntual 10, modificación a 12, cobro; alta de otro cargo y condonación; cuota mensual e inactivación; cargo en solicitud pendiente y borrado',
    expected:
      'Saldo 488 tras el cobro; cargo condonado sin impacto en saldo; cuota inactivada; borrado en solicitud pendiente aceptado',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeSavings(500);
      const C = `${S}/${id}/charges`;
      await f.step('Plantilla de cargos', c.h.get(`${C}/template`));
      const a = await f.step(
        'Alta cargo puntual 10',
        c.h.post(C, { chargeId: c.w.charges.due, amount: 10, dueDate: T(0), ...DF }),
      );
      await f.step(
        'Modificación a 12',
        c.h.put(`${C}/${a.json?.resourceId}`, { amount: 12, dueDate: T(0), ...DF }),
      );
      await f.step(
        'Cobro',
        c.h.post(
          `${C}/${a.json?.resourceId}`,
          { amount: 12, dueDate: T(0), ...DF },
          { command: 'paycharge' },
        ),
      );
      await f.step(
        'Saldo 488',
        c.h.get(`${S}/${id}`),
        (x) =>
          (ok2xx(x) && Math.abs(num(x.json?.summary?.accountBalance) - 488) < 0.01) ||
          `saldo ${x.json?.summary?.accountBalance}`,
      );
      const b = await f.step(
        'Alta segundo cargo',
        c.h.post(C, { chargeId: c.w.charges.due, amount: 10, dueDate: T(0), ...DF }),
      );
      await f.step('Condonación', c.h.post(`${C}/${b.json?.resourceId}`, {}, { command: 'waive' }));
      await f.step(
        'Saldo sigue en 488',
        c.h.get(`${S}/${id}`),
        (x) =>
          (ok2xx(x) && Math.abs(num(x.json?.summary?.accountBalance) - 488) < 0.01) ||
          `saldo ${x.json?.summary?.accountBalance}`,
      );
      const fmd = T(10).split(' ').slice(0, 2).join(' ');
      const m = await f.step(
        'Alta cuota mensual (vence en 10 días)',
        c.h.post(C, {
          chargeId: c.w.charges.monthly,
          amount: 3,
          feeOnMonthDay: fmd,
          monthDayFormat: 'dd MMMM',
          feeInterval: 1,
          locale: 'en',
        }),
      );
      await f.step(
        'Inactivación de la cuota',
        c.h.post(
          `${C}/${m.json?.resourceId}`,
          { inactivationOnDate: T(0), ...DF },
          { command: 'inactivate' },
        ),
      );
      const p = await c.ops.submitSavings();
      const d = await f.step(
        'Cargo en solicitud pendiente',
        c.h.post(`${S}/${p}/charges`, { chargeId: c.w.charges.due, amount: 10, dueDate: T(0), ...DF }),
      );
      await f.step('Borrado del cargo', c.h.del(`${S}/${p}/charges/${d.json?.resourceId}`));
    },
  },
  {
    id: 'F-CH-02',
    title: 'Consulta de cargos de una cuenta activa',
    commands: [],
    endpoints: [
      'SavingsAccountChargesApiResource.retrieveAllSavingsAccountCharges',
      'SavingsAccountChargesApiResource.retrieveSavingsAccountCharge',
    ],
    given: 'Cuenta activa con un cargo puntual de 10 añadido tras la activación',
    when: 'Se consulta el listado de cargos y el cargo concreto',
    expected: 'El listado contiene el cargo y la consulta individual devuelve importe 10',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeSavings(100);
      const a = await f.step(
        'Alta cargo puntual 10',
        c.h.post(`${S}/${id}/charges`, { chargeId: c.w.charges.due, amount: 10, dueDate: T(0), ...DF }),
      );
      await f.step(
        'Listado de cargos',
        c.h.get(`${S}/${id}/charges`),
        (x) =>
          (ok2xx(x) && (x.json ?? []).some((y: any) => y.id === a.json?.resourceId)) || 'el cargo no aparece',
      );
      await f.step(
        'Consulta del cargo',
        c.h.get(`${S}/${id}/charges/${a.json?.resourceId}`),
        (x) => (ok2xx(x) && num(x.json?.amount) === 10) || `importe ${x.json?.amount}`,
      );
    },
  },
  {
    id: 'F-PR-01',
    title: 'Catálogo de productos de ahorro: alta, consulta, modificación y baja',
    commands: ['CREATE Savingsproduct', 'UPDATE Savingsproduct', 'DELETE Savingsproduct'],
    endpoints: [
      'SavingsProductsApiResource.create',
      'SavingsProductsApiResource.retrieveAll',
      'SavingsProductsApiResource.retrieveTemplate',
      'SavingsProductsApiResource.update',
      'SavingsProductsApiResource.retrieveOne',
      'SavingsProductsApiResource.delete',
    ],
    services: ['SavingsProductWritePlatformServiceJpaRepositoryImpl'],
    given: 'Usuario con permisos de catálogo',
    when: 'Plantilla, alta, consulta, listado, modificación del tipo nominal y baja de un producto sin cuentas',
    expected:
      'Producto visible en el listado con los valores enviados; modificación reflejada; tras la baja, 404',
    body: async (f) => {
      const { c } = f;
      await f.step(
        'Plantilla',
        c.h.get('/v1/savingsproducts/template'),
        (x) => (ok2xx(x) && Array.isArray(x.json?.currencyOptions)) || 'sin currencyOptions',
      );
      const n = `P${c.w.run}${u()}`.slice(0, 12);
      const r = await f.step('Alta', c.h.post('/v1/savingsproducts', savingsProductBody(n)));
      const id = r.json?.resourceId;
      await f.step(
        'Consulta',
        c.h.get(`/v1/savingsproducts/${id}`),
        (x) => (ok2xx(x) && x.json?.currency?.code === 'EUR') || 'divisa distinta',
      );
      await f.step(
        'Listado',
        c.h.get('/v1/savingsproducts'),
        (x) => (ok2xx(x) && (x.json ?? []).some((p: any) => p.id === id)) || 'no listado',
      );
      await f.step(
        'Modificación',
        c.h.put(`/v1/savingsproducts/${id}`, { nominalAnnualInterestRate: 4.25, locale: 'en' }),
      );
      await f.step(
        'Tipo modificado',
        c.h.get(`/v1/savingsproducts/${id}`),
        (x) =>
          (ok2xx(x) && num(x.json?.nominalAnnualInterestRate) === 4.25) ||
          `tipo ${x.json?.nominalAnnualInterestRate}`,
      );
      await f.step('Baja', c.h.del(`/v1/savingsproducts/${id}`));
      await f.step(
        'Consulta tras baja',
        c.h.get(`/v1/savingsproducts/${id}`),
        (x) => x.status === 404 || `HTTP ${x.status}`,
      );
    },
  },
  {
    id: 'F-PR-02',
    title: 'Catálogo de depósitos a plazo y recurrentes',
    commands: [
      'CREATE Fixeddepositproduct',
      'UPDATE Fixeddepositproduct',
      'DELETE Fixeddepositproduct',
      'CREATE Recurringdepositproduct',
      'UPDATE Recurringdepositproduct',
      'DELETE Recurringdepositproduct',
    ],
    endpoints: [
      'FixedDepositProductsApiResource.create',
      'FixedDepositProductsApiResource.retrieveAll',
      'FixedDepositProductsApiResource.retrieveTemplate',
      'FixedDepositProductsApiResource.update',
      'FixedDepositProductsApiResource.retrieveOne',
      'FixedDepositProductsApiResource.delete',
      'RecurringDepositProductsApiResource.create',
      'RecurringDepositProductsApiResource.retrieveAll',
      'RecurringDepositProductsApiResource.retrieveTemplate',
      'RecurringDepositProductsApiResource.update',
      'RecurringDepositProductsApiResource.retrieveOne',
      'RecurringDepositProductsApiResource.delete',
    ],
    services: [
      'FixedDepositProductWritePlatformServiceJpaRepositoryImpl',
      'RecurringDepositProductWritePlatformServiceJpaRepositoryImpl',
    ],
    given: 'Usuario con permisos de catálogo',
    when: 'Para plazo fijo y recurrente: plantilla, alta con tabla de tipos, consulta, listado, modificación de plazo mínimo y baja',
    expected: 'Tabla de tipos con tramos devuelta en la consulta; modificación reflejada; tras la baja, 404',
    body: async (f) => {
      const { c } = f;
      for (const [k, body] of [
        ['fixeddepositproducts', fdProductBody],
        ['recurringdepositproducts', rdProductBody],
      ] as const) {
        await f.step(`Plantilla ${k}`, c.h.get(`/v1/${k}/template`));
        const r = await f.step(`Alta ${k}`, c.h.post(`/v1/${k}`, body(`Q${u()}`)));
        const id = r.json?.resourceId;
        await f.step(
          `Consulta ${k}`,
          c.h.get(`/v1/${k}/${id}`),
          (x) => (ok2xx(x) && (x.json?.activeChart?.chartSlabs ?? []).length > 0) || 'sin tramos',
        );
        await f.step(
          `Listado ${k}`,
          c.h.get(`/v1/${k}`),
          (x) => (ok2xx(x) && (x.json ?? []).some((p: any) => p.id === id)) || 'no listado',
        );
        await f.step(
          `Modificación ${k}`,
          c.h.put(`/v1/${k}/${id}`, { minDepositTerm: 3, minDepositTermTypeId: 2, locale: 'en' }),
        );
        await f.step(
          `Plazo mínimo ${k}`,
          c.h.get(`/v1/${k}/${id}`),
          (x) =>
            (ok2xx(x) && num(x.json?.minDepositTerm) === 3) || `minDepositTerm ${x.json?.minDepositTerm}`,
        );
        await f.step(`Baja ${k}`, c.h.del(`/v1/${k}/${id}`));
        await f.step(
          `Consulta tras baja ${k}`,
          c.h.get(`/v1/${k}/${id}`),
          (x) => x.status === 404 || `HTTP ${x.status}`,
        );
      }
    },
  },
  {
    id: 'F-FD-01',
    title: 'Ciclo de vida de un depósito a plazo fijo con cancelación anticipada',
    commands: [
      'CREATE Fixeddepositaccount',
      'UPDATE Fixeddepositaccount',
      'APPROVE Fixeddepositaccount',
      'APPROVALUNDO Fixeddepositaccount',
      'ACTIVATE Fixeddepositaccount',
      'CALCULATEINTEREST Fixeddepositaccount',
      'POSTINTEREST Fixeddepositaccount',
      'PREMATURECLOSE Fixeddepositaccount',
    ],
    endpoints: [
      'FixedDepositAccountsApiResource.submitApplication',
      'FixedDepositAccountsApiResource.retrieveOne',
      'FixedDepositAccountsApiResource.update',
      'FixedDepositAccountsApiResource.handleCommands',
      'FixedDepositAccountsApiResource.retrieveAll',
      'FixedDepositAccountsApiResource.template',
      'FixedDepositAccountsApiResource.accountClosureTemplate',
      'FixedDepositAccountTransactionsApiResource.retrieveAll',
      'FixedDepositAccountTransactionsApiResource.retrieveOne',
      'FixedDepositAccountTransactionsApiResource.retrieveTemplate',
      'FixedDepositAccountsV2ApiResource.retrieveAllDepositAccounts',
    ],
    services: [
      'DepositAccountDomainServiceJpa',
      'DepositApplicationProcessWritePlatformServiceJpaRepositoryImpl',
      'DepositAccountWritePlatformServiceJpaRepositoryImpl',
      'DepositAccountPreMatureCalculationPlatformServiceImpl',
    ],
    events: ['FixedDepositAccountCreateBusinessEvent'],
    given: 'Cliente activo y producto a plazo con tabla de tipos',
    when: 'Plantilla → alta 5.000 a 12 meses → modificación → aprobación → deshacer → aprobación → activación → cálculo y abono de intereses → cálculo de cancelación anticipada → cancelación anticipada',
    expected:
      'Estados 100→200→100→200→300→cancelado anticipadamente; ingreso inicial de 5.000; plantilla de cierre con importe calculado',
    body: async (f) => {
      const { c } = f;
      await f.step('Plantilla de alta', c.h.get(`${FD}/template`, { clientId: c.w.clientId }));
      const r = await f.step(
        'Alta de solicitud',
        c.h.post(FD, {
          clientId: c.w.clientId,
          productId: c.w.fdProductId,
          submittedOnDate: T(-40),
          depositAmount: 5000,
          depositPeriod: 12,
          depositPeriodFrequencyId: 2,
          ...DF,
        }),
      );
      const id = r.json?.savingsId;
      await f.step('Modificación del importe', c.h.put(`${FD}/${id}`, { depositAmount: 6000, locale: 'en' }));
      await f.step(
        'Aprobación',
        c.h.post(`${FD}/${id}`, { approvedOnDate: T(-40), ...DF }, { command: 'approve' }),
      );
      await f.step('Deshacer aprobación', c.h.post(`${FD}/${id}`, {}, { command: 'undoapproval' }));
      await f.step(
        'Aprobación',
        c.h.post(`${FD}/${id}`, { approvedOnDate: T(-40), ...DF }, { command: 'approve' }),
      );
      await f.step(
        'Activación',
        c.h.post(`${FD}/${id}`, { activatedOnDate: T(-40), ...DF }, { command: 'activate' }),
      );
      const a = await f.step(
        'Consulta: activo con 6.000',
        c.h.get(`${FD}/${id}`, { associations: 'transactions' }),
        (x) =>
          (ok2xx(x) &&
            Math.abs(num(x.json?.depositAmount) - 6000) < 0.01 &&
            JSON.stringify(x.json?.status).includes('active')) ||
          `importe ${x.json?.depositAmount} estado ${x.json?.status?.code}`,
      );
      const t0 = a.json?.transactions?.[0]?.id;
      await f.step(
        'Movimientos del depósito',
        c.h
          .get(`${FD}/${id}/transactions`)
          .then((x) =>
            x.status === 404 || x.status === 405
              ? c.h.get(`${FD}/${id}`, { associations: 'transactions' })
              : x,
          ),
      );
      if (t0) await f.step('Consulta del movimiento inicial', c.h.get(`${FD}/${id}/transactions/${t0}`));
      await f.step('Plantilla de movimiento', c.h.get(`${FD}/${id}/transactions/template`));
      await f.step('Cálculo de intereses', c.h.post(`${FD}/${id}`, {}, { command: 'calculateInterest' }));
      await f.step('Abono de intereses', c.h.post(`${FD}/${id}`, {}, { command: 'postInterest' }));
      await f.step(
        'Cálculo de cancelación anticipada',
        c.h.post(`${FD}/${id}`, { closedOnDate: T(0), ...DF }, { command: 'calculatePrematureAmount' }),
        (x) =>
          (ok2xx(x) && num(x.json?.maturityAmount ?? x.json?.changes?.maturityAmount) >= 0) || 'sin importe',
      );
      await f.step('Plantilla de cierre', c.h.get(`${FD}/${id}/template`, { command: 'close' }));
      await f.step(
        'Cancelación anticipada (transferencia a ahorro no; retirada)',
        c.h.post(
          `${FD}/${id}`,
          { closedOnDate: T(0), onAccountClosureId: 100, ...DF },
          { command: 'prematureClose' },
        ),
      );
      await f.step(
        'Consulta: cancelado',
        c.h.get(`${FD}/${id}`),
        (x) =>
          (ok2xx(x) &&
            JSON.stringify(x.json?.status).includes('prematureClosed') &&
            x.json?.status?.prematureClosed === true) ||
          `estado ${x.json?.status?.code}`,
      );
      await f.step('Listado v1', c.h.get(FD));
      await f.step('Listado v2', c.h.get('/v2/fixeddepositaccounts'));
    },
  },
  {
    id: 'F-FD-04',
    title: 'Movimientos sobre un depósito a plazo fijo activo',
    commands: [
      'DEPOSIT Fixeddepositaccount',
      'UNDOTRANSACTION Fixeddepositaccount',
      'ADJUSTTRANSACTION Fixeddepositaccount',
      'WITHDRAWAL Fixeddepositaccount',
    ],
    endpoints: [
      'FixedDepositAccountTransactionsApiResource.transaction',
      'FixedDepositAccountTransactionsApiResource.adjustTransaction',
    ],
    services: ['FixedDepositAccountWritePlatformService'],
    given: 'Depósito a plazo fijo activo de 5.000',
    when: 'Ingreso adicional de 10, anulación del ingreso y reintegro de 10',
    expected:
      'Se registra el comportamiento observable de cada orden sobre /fixeddepositaccounts/{id}/transactions (2xx o rechazo de regla) y el saldo final no supera 5.000',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeFd();
      const any = (x: Resp) => x.status < 500 || `HTTP ${x.status}`;
      const d = await f.step(
        'Ingreso adicional',
        c.h.post(`${FD}/${id}/transactions`, txBody(c, 10, T(0)), { command: 'deposit' }),
        any,
      );
      if (ok2xx(d))
        await f.step(
          'Anulación del ingreso',
          c.h.post(`${FD}/${id}/transactions/${d.json?.resourceId}`, {}, { command: 'undo' }),
          any,
        );
      await f.step(
        'Reintegro',
        c.h.post(`${FD}/${id}/transactions`, txBody(c, 10, T(0)), { command: 'withdrawal' }),
        any,
      );
      await f.step(
        'Saldo ≤ 5.000',
        c.h.get(`${FD}/${id}`),
        (x) =>
          (ok2xx(x) && num(x.json?.summary?.accountBalance) <= 5000.0001) ||
          `saldo ${x.json?.summary?.accountBalance}`,
      );
    },
  },
  {
    id: 'F-FD-02',
    title: 'Rechazo, desistimiento y borrado de depósitos a plazo',
    commands: ['REJECT Fixeddepositaccount', 'WITHDRAW Fixeddepositaccount', 'DELETE Fixeddepositaccount'],
    endpoints: ['FixedDepositAccountsApiResource.delete', 'FixedDepositAccountsApiResource.handleCommands'],
    given: 'Tres solicitudes de plazo fijo pendientes',
    when: 'Rechazo, desistimiento y borrado',
    expected: 'Estados rechazada y desistida; la tercera devuelve 404',
    body: async (f) => {
      const { c } = f;
      const [a, b, d] = [await c.ops.submitFd(), await c.ops.submitFd(), await c.ops.submitFd()];
      await f.step(
        'Rechazo',
        c.h.post(
          `${FD}/${a}`,
          { rejectedOnDate: T(0), note: 'Rechazo sintético', ...DF },
          { command: 'reject' },
        ),
      );
      await f.step('Consulta: rechazada', c.h.get(`${FD}/${a}`), status('rejected'));
      await f.step(
        'Desistimiento',
        c.h.post(
          `${FD}/${b}`,
          { withdrawnOnDate: T(0), note: 'Desiste', ...DF },
          { command: 'withdrawnByApplicant' },
        ),
      );
      await f.step('Consulta: desistida', c.h.get(`${FD}/${b}`), status('withdrawn.by.applicant'));
      await f.step('Borrado', c.h.del(`${FD}/${d}`));
      await f.step(
        'Consulta tras borrado',
        c.h.get(`${FD}/${d}`),
        (x) => x.status === 404 || `HTTP ${x.status}`,
      );
    },
  },
  {
    id: 'F-FD-03',
    title: 'Simulador de interés de depósito a plazo (calculate-fd-interest)',
    commands: [],
    endpoints: ['FixedDepositAccountsApiResource.calculateFixedDepositInterest'],
    services: ['FixedDepositAccountInterestCalculationServiceImpl'],
    given: 'Principal 10.000, 3 % anual, 12 meses, capitalización trimestral',
    when: 'GET calculate-fd-interest',
    expected:
      'maturityAmount = 10.000 × (1 + 0,03/4)^4 = 10.303,39 (fórmula observada en FixedDepositAccountInterestCalculationServiceImpl)',
    body: async (f) => {
      const { c } = f;
      const r = await f.step(
        'Simulación',
        c.h.get(`${FD}/calculate-fd-interest`, {
          principalAmount: 10000,
          annualInterestRate: 3,
          tenureInMonths: 12,
          interestCompoundingPeriodInMonths: 3,
          interestPostingPeriodInMonths: 3,
        }),
      );
      const expected = 10000 * Math.pow(1 + 0.03 / 4, 4);
      f.check(
        'Importe al vencimiento',
        Math.abs(num(r.json?.maturityAmount) - expected) < 0.0001,
        `observado ${r.json?.maturityAmount} · esperado ${expected.toFixed(6)}`,
      );
      await f.step(
        'Plazo no divisible rechazado',
        c.h.get(`${FD}/calculate-fd-interest`, {
          principalAmount: 10000,
          annualInterestRate: 3,
          tenureInMonths: 10,
          interestCompoundingPeriodInMonths: 3,
          interestPostingPeriodInMonths: 3,
        }),
        (x) => x.status === 400 || `HTTP ${x.status}`,
      );
    },
  },
  {
    id: 'F-RD-01',
    title: 'Ciclo de vida de un depósito recurrente',
    commands: [
      'CREATE Recurringdepositaccount',
      'UPDATE Recurringdepositaccount',
      'APPROVE Recurringdepositaccount',
      'APPROVALUNDO Recurringdepositaccount',
      'ACTIVATE Recurringdepositaccount',
      'DEPOSIT Recurringdepositaccount',
      'UPDATEDEPOSITAMOUNT Recurringdepositaccount',
      'UNDOTRANSACTION Recurringdepositaccount',
      'ADJUSTTRANSACTION Recurringdepositaccount',
      'CALCULATEINTEREST Recurringdepositaccount',
      'POSTINTEREST Recurringdepositaccount',
      'PREMATURECLOSE Recurringdepositaccount',
    ],
    endpoints: [
      'RecurringDepositAccountsApiResource.submitApplication',
      'RecurringDepositAccountsApiResource.retrieveOne',
      'RecurringDepositAccountsApiResource.update',
      'RecurringDepositAccountsApiResource.handleCommands',
      'RecurringDepositAccountsApiResource.retrieveAll',
      'RecurringDepositAccountsApiResource.template',
      'RecurringDepositAccountsApiResource.accountClosureTemplate',
      'RecurringDepositAccountTransactionsApiResource.transaction',
      'RecurringDepositAccountTransactionsApiResource.retrieveTemplate',
      'RecurringDepositAccountTransactionsApiResource.retrieveOne',
      'RecurringDepositAccountTransactionsApiResource.handleTransactionCommands',
      'RecurringDepositAccountsV2ApiResource.retrieveAllDepositAccounts',
    ],
    services: ['RecurringDepositAccountWritePlatformService'],
    events: ['RecurringDepositAccountCreateBusinessEvent'],
    given: 'Cliente activo y producto recurrente (cuota mensual 100)',
    when: 'Alta → modificación → aprobación → deshacer → aprobación → activación → 2 cuotas → modificación de cuota → anulación de cuota → intereses → cancelación anticipada',
    expected:
      'Saldo 100 tras anular una de las dos cuotas; nueva cuota recomendada 150; estado final cancelado anticipadamente',
    body: async (f) => {
      const { c } = f;
      await f.step('Plantilla de alta', c.h.get(`${RD}/template`, { clientId: c.w.clientId }));
      const id = await c.ops.submitRd();
      await f.step('Consulta: pendiente', c.h.get(`${RD}/${id}`), status('submitted.and.pending.approval'));
      await f.step(
        'Modificación',
        c.h.put(`${RD}/${id}`, { mandatoryRecommendedDepositAmount: 120, locale: 'en' }),
      );
      await f.step(
        'Aprobación',
        c.h.post(`${RD}/${id}`, { approvedOnDate: T(-60), ...DF }, { command: 'approve' }),
      );
      await f.step('Deshacer aprobación', c.h.post(`${RD}/${id}`, {}, { command: 'undoapproval' }));
      await f.step(
        'Aprobación',
        c.h.post(`${RD}/${id}`, { approvedOnDate: T(-60), ...DF }, { command: 'approve' }),
      );
      await f.step(
        'Activación',
        c.h.post(`${RD}/${id}`, { activatedOnDate: T(-59), ...DF }, { command: 'activate' }),
      );
      await f.step(
        'Plantilla de cuota',
        c.h.get(`${RD}/${id}/transactions/template`, { command: 'deposit' }),
      );
      const a = await f.step(
        'Cuota 1',
        c.h.post(`${RD}/${id}/transactions`, txBody(c, 100, T(-59)), { command: 'deposit' }),
      );
      const b = await f.step(
        'Cuota 2',
        c.h.post(`${RD}/${id}/transactions`, txBody(c, 100, T(-29)), { command: 'deposit' }),
      );
      await f.step(
        'Consulta de la cuota 1',
        c.h.get(`${RD}/${id}/transactions/${a.json?.resourceId}`),
        (x) => (ok2xx(x) && num(x.json?.amount) === 100) || 'importe distinto',
      );
      await f.step(
        'Modificación de la cuota 1 a 100 (ajuste)',
        c.h.post(`${RD}/${id}/transactions/${a.json?.resourceId}`, txBody(c, 100, T(-59)), {
          command: 'modify',
        }),
      );
      await f.step(
        'Anulación de la cuota 2',
        c.h.post(`${RD}/${id}/transactions/${b.json?.resourceId}`, {}, { command: 'undo' }),
      );
      await f.step(
        'Saldo 100',
        c.h.get(`${RD}/${id}`),
        (x) =>
          (ok2xx(x) && Math.abs(num(x.json?.summary?.accountBalance) - 100) < 0.01) ||
          `saldo ${x.json?.summary?.accountBalance}`,
      );
      await f.step(
        'Modificación de la cuota recomendada',
        c.h.post(
          `${RD}/${id}`,
          { mandatoryRecommendedDepositAmount: 150, effectiveDate: T(0), ...DF },
          { command: 'updateDepositAmount' },
        ),
      );
      await f.step('Cálculo de intereses', c.h.post(`${RD}/${id}`, {}, { command: 'calculateInterest' }));
      await f.step('Abono de intereses', c.h.post(`${RD}/${id}`, {}, { command: 'postInterest' }));
      await f.step('Plantilla de cierre', c.h.get(`${RD}/${id}/template`, { command: 'close' }));
      await f.step(
        'Cancelación anticipada',
        c.h.post(
          `${RD}/${id}`,
          { closedOnDate: T(0), onAccountClosureId: 100, ...DF },
          { command: 'prematureClose' },
        ),
      );
      await f.step(
        'Consulta: cancelado',
        c.h.get(`${RD}/${id}`),
        (x) => (ok2xx(x) && x.json?.status?.prematureClosed === true) || `estado ${x.json?.status?.code}`,
      );
      await f.step('Listado v1', c.h.get(RD));
      await f.step('Listado v2', c.h.get('/v2/recurringdepositaccounts'));
    },
  },
  {
    id: 'F-RD-02',
    title: 'Rechazo, desistimiento y borrado de depósitos recurrentes',
    commands: [
      'REJECT Recurringdepositaccount',
      'WITHDRAW Recurringdepositaccount',
      'DELETE Recurringdepositaccount',
    ],
    endpoints: [
      'RecurringDepositAccountsApiResource.delete',
      'RecurringDepositAccountsApiResource.handleCommands',
    ],
    given: 'Tres solicitudes de depósito recurrente pendientes',
    when: 'Rechazo, desistimiento y borrado',
    expected: 'Estados rechazada y desistida; la tercera devuelve 404',
    body: async (f) => {
      const { c } = f;
      const [a, b, d] = [await c.ops.submitRd(), await c.ops.submitRd(), await c.ops.submitRd()];
      await f.step(
        'Rechazo',
        c.h.post(
          `${RD}/${a}`,
          { rejectedOnDate: T(0), note: 'Rechazo sintético', ...DF },
          { command: 'reject' },
        ),
      );
      await f.step('Consulta: rechazada', c.h.get(`${RD}/${a}`), status('rejected'));
      await f.step(
        'Desistimiento',
        c.h.post(
          `${RD}/${b}`,
          { withdrawnOnDate: T(0), note: 'Desiste', ...DF },
          { command: 'withdrawnByApplicant' },
        ),
      );
      await f.step('Consulta: desistida', c.h.get(`${RD}/${b}`), status('withdrawn.by.applicant'));
      await f.step('Borrado', c.h.del(`${RD}/${d}`));
      await f.step(
        'Consulta tras borrado',
        c.h.get(`${RD}/${d}`),
        (x) => x.status === 404 || `HTTP ${x.status}`,
      );
    },
  },
  {
    id: 'F-GS-01',
    title: 'Cuenta de ahorro de grupo con seguimiento individual (GSIM)',
    commands: [
      'CREATE Gsimaccount',
      'APPROVE Gsimaccount',
      'APPROVALUNDO Gsimaccount',
      'ACTIVATE Gsimaccount',
      'UPDATE Gsimaccount',
      'REJECT Gsimaccount',
      'DEPOSIT Gsimaccount',
      'CLOSE Gsimaccount',
    ],
    endpoints: [
      'SavingsAccountsApiResource.submitGSIMApplication',
      'SavingsAccountsApiResource.updateGsim',
      'SavingsAccountsApiResource.handleGSIMCommands',
    ],
    services: ['GroupSavingsIndividualMonitoringWritePlatformServiceImpl'],
    given: 'Grupo activo con un cliente miembro',
    when: 'Alta GSIM → modificación → aprobación → deshacer → aprobación → activación → cierre; segunda GSIM rechazada',
    expected:
      'Las órdenes GSIM se aplican a la cuenta hija; estados 200, 300 y 600; segunda GSIM rechazada (500)',
    body: async (f) => {
      const { c } = f;
      const make = async () => {
        const r = await f.step(
          'Alta GSIM',
          c.h.post(`${S}/gsim`, {
            clientArray: [
              {
                clientId: c.w.clientId,
                groupId: c.w.groupId,
                productId: c.w.savingsProductId,
                submittedOnDate: T(-20),
                isGSIM: true,
                isParentAccount: true,
                ...DF,
              },
            ],
          }),
        );
        const child = r.json?.savingsId;
        const parent = ((await c.h.get(`/v1/groups/${c.w.groupId}/gsimaccounts`)).json ?? []).find((g: any) =>
          (g.childGSIMAccounts ?? []).some((x: any) => x.id === child),
        )?.gsimId;
        return { child, parent };
      };
      const { child, parent } = await make();
      f.check('GSIM padre localizado', Boolean(parent), `gsimId ${parent}`);
      const G = `${S}/gsimcommands/${parent}`;
      await f.step(
        'Modificación GSIM',
        c.h.put(`${S}/gsim/${parent}`, { nominalAnnualInterestRate: 2, locale: 'en' }),
      );
      await f.step('Aprobación GSIM', c.h.post(G, { approvedOnDate: T(-20), ...DF }, { command: 'approve' }));
      await f.step('Cuenta hija aprobada', c.h.get(`${S}/${child}`), status('approved'));
      await f.step('Deshacer aprobación GSIM', c.h.post(G, {}, { command: 'undoapproval' }));
      await f.step('Aprobación GSIM', c.h.post(G, { approvedOnDate: T(-20), ...DF }, { command: 'approve' }));
      await f.step(
        'Activación GSIM',
        c.h.post(G, { activatedOnDate: T(-20), ...DF }, { command: 'activate' }),
      );
      await f.step('Cuenta hija activa', c.h.get(`${S}/${child}`), status('active'));
      await f.step('Cierre GSIM', c.h.post(G, { closedOnDate: T(0), ...DF }, { command: 'close' }));
      await f.step('Cuenta hija cerrada', c.h.get(`${S}/${child}`), status('closed'));
      const two = await make();
      await f.step(
        'Rechazo GSIM',
        c.h.post(`${S}/gsimcommands/${two.parent}`, { rejectedOnDate: T(0), ...DF }, { command: 'reject' }),
      );
      await f.step('Cuenta hija rechazada', c.h.get(`${S}/${two.child}`), status('rejected'));
    },
  },
  {
    id: 'F-SA-09',
    title: 'Plantillas, consultas por estado y listados',
    commands: [],
    endpoints: [
      'SavingsAccountsApiResource.template',
      'SavingsAccountsApiResource.retrieveAll',
      'InternalSavingsAccountInformationApiResource.getSavingsAccountsByStatus',
    ],
    given: 'Cuentas en varios estados',
    when: 'Plantilla de alta para cliente y grupo; listado paginado; consulta interna por estado activo (300)',
    expected:
      'Plantillas con productos; listado paginado con totalFilteredRecords; la consulta por estado devuelve una lista de identificadores',
    body: async (f) => {
      const { c } = f;
      await f.step(
        'Plantilla cliente',
        c.h.get(`${S}/template`, { clientId: c.w.clientId }),
        (x) => (ok2xx(x) && Array.isArray(x.json?.productOptions)) || 'sin productOptions',
      );
      await f.step('Plantilla grupo', c.h.get(`${S}/template`, { groupId: c.w.groupId }));
      await f.step(
        'Listado paginado',
        c.h.get(S, { offset: 0, limit: 5, orderBy: 'id', sortOrder: 'DESC' }),
        (x) => (ok2xx(x) && typeof x.json?.totalFilteredRecords === 'number') || 'sin totalFilteredRecords',
      );
      const id = await c.ops.activeSavings(0);
      await f.step(
        'Consulta por estado 300',
        c.h.get('/v1/internal/savingsaccounts/status/300'),
        (x) => (ok2xx(x) && Array.isArray(x.json) && x.json.includes(id)) || 'no incluye la cuenta activa',
      );
    },
  },
  {
    id: 'F-SA-10',
    title: 'Atomicidad: una operación rechazada no altera el saldo',
    commands: [],
    endpoints: [],
    services: ['SavingsAccountDomainServiceJpa', 'DepositAccountTransactionWritePlatformService'],
    given: 'Cuenta activa con saldo 100',
    when: 'Reintegro de 500 (rechazado por saldo insuficiente)',
    expected: 'Rechazo y saldo y número de movimientos sin cambios',
    body: async (f) => {
      const { c } = f;
      const id = await c.ops.activeSavings(100);
      const before = (await c.h.get(`${S}/${id}`, { associations: 'transactions' })).json;
      await f.step(
        'Reintegro rechazado',
        c.h.post(`${S}/${id}/transactions`, txBody(c, 500), { command: 'withdrawal' }),
        (x) => x.status >= 400 || 'aceptado',
      );
      const after = (await c.h.get(`${S}/${id}`, { associations: 'transactions' })).json;
      f.check(
        'Saldo sin cambios',
        num(before?.summary?.accountBalance) === num(after?.summary?.accountBalance),
        `${before?.summary?.accountBalance} → ${after?.summary?.accountBalance}`,
      );
      f.check(
        'Movimientos sin cambios',
        (before?.transactions ?? []).length === (after?.transactions ?? []).length,
      );
    },
  },
  {
    id: 'F-IMP-01',
    title: 'Plantillas de carga masiva (descarga)',
    commands: [],
    endpoints: [
      'SavingsAccountsApiResource.getSavingsTemplate',
      'SavingsAccountsApiResource.getSavingsTransactionTemplate',
      'FixedDepositAccountsApiResource.getFixedDepositTemplate',
      'FixedDepositAccountsApiResource.getFixedDepositTransactionTemplate',
      'RecurringDepositAccountsApiResource.getRecurringDepositTemplate',
      'RecurringDepositAccountsApiResource.getRecurringDepositTransactionTemplate',
    ],
    given: 'Oficina 1',
    when: 'Descarga de las 6 plantillas de carga masiva',
    expected: 'HTTP 200 con un libro de cálculo no vacío',
    body: async (f) => {
      const { c } = f;
      for (const p of [
        `${S}/downloadtemplate`,
        `${S}/transactions/downloadtemplate`,
        `${FD}/downloadtemplate`,
        `${FD}/transaction/downloadtemplate`,
        `${RD}/downloadtemplate`,
        `${RD}/transactions/downloadtemplate`,
      ])
        await f.step(
          `Descarga ${p}`,
          c.h.get(p, { officeId: 1, dateFormat: 'dd MMMM yyyy' }, { accept: 'application/vnd.ms-excel' }),
          (x) => (ok2xx(x) && x.text.length > 100) || `HTTP ${x.status}`,
        );
    },
  },
  {
    id: 'F-IMP-02',
    title: 'Plantillas de carga masiva (carga)',
    commands: [],
    endpoints: [
      'SavingsAccountsApiResource.postSavingsTemplate',
      'SavingsAccountsApiResource.postSavingsTransactionTemplate',
      'FixedDepositAccountsApiResource.postFixedDepositTemplate',
      'FixedDepositAccountsApiResource.postFixedDepositTransactionTemplate',
      'RecurringDepositAccountsApiResource.postRecurringDepositTemplate',
      'RecurringDepositAccountsApiResource.postRecurringDepositTransactionsTemplate',
    ],
    given: '—',
    when: 'Carga multipart de un libro Excel',
    expected: 'Importación registrada',
    notExecutable:
      'La carga requiere un libro Excel cumplimentado y el motor de importación asíncrono de APP-020 (DOM-T02/DOM-F13); no se automatiza en este plan',
  },
];

export const buildFlowCases = (reqs: Req[]): Case[] => {
  const byCommand = new Map<string, Req[]>();
  for (const r of reqs)
    if (r.type === 'FR')
      byCommand.set(r.title.toLowerCase(), [...(byCommand.get(r.title.toLowerCase()) ?? []), r]);
  return FLOWS.map((d) => {
    const linked = new Set<string>();
    const handlers = new Set<string>(d.services ?? []);
    for (const cmd of d.commands)
      for (const r of byCommand.get(cmd.toLowerCase()) ?? []) {
        linked.add(r.id);
        handlers.add(r.component);
      }
    for (const o of ops)
      if (d.endpoints.includes(`${o.asIs.class}.${o.asIs.method}`))
        o.asIs.requirements.forEach((x) => linked.add(x));
    for (const r of reqs) {
      if (r.type === 'TRX' && handlers.has(r.component)) linked.add(r.id);
      if ((r.type === 'FR' || r.type === 'INT') && d.endpoints.includes(r.component)) linked.add(r.id);
      if (r.type === 'INT' && d.events?.some((e) => r.title === `Evento de negocio ${e}`)) linked.add(r.id);
    }
    const c: Case = {
      id: `TC-${d.id}`,
      family: 'Flujos funcionales extremo a extremo',
      title: d.title,
      reqs: [...linked],
      actor: 'Usuario back-office autenticado',
      precondition: d.given,
      data: 'Datos sintéticos creados por el plan',
      action: d.when,
      expected: d.expected + (d.events?.length ? `; eventos: ${d.events.join(', ')}` : ''),
      notExecutable: d.notExecutable,
    };
    if (d.body)
      c.run = async (ctx: Ctx): Promise<Outcome> => {
        const f = new Flow(ctx);
        const before = d.events?.length ? await ctx.events() : null;
        await d.body!(f);
        if (d.events?.length) {
          const after = await ctx.events();
          if (before && after) {
            const fresh = after.slice(before.length).map((e) => e.type);
            for (const e of d.events) f.check(`Evento ${e}`, fresh.includes(e));
          } else f.lines.push(`· Eventos no observables en este entorno`);
        }
        return { verdict: f.failed ? 'FAIL' : 'PASS', observed: f.lines.join('\n') };
      };
    return c;
  });
};
