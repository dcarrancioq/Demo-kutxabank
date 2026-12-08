/**
 * Casos de regla de negocio (BR/VAL de dominio/ERR): cada escenario provoca la condición observada en el
 * código AS-IS y espera el rechazo con el código de error correspondiente.
 */
import { brief, errorCodes, Resp } from './http.js';
import { DF, T } from './dates.js';
import { fdProductBody, rdProductBody, savingsProductBody } from './fixtures.js';
import type { Case, Ctx, Outcome, Req } from './types.js';
import { fail, pass } from './types.js';

type RuleDef = {
  id: string;
  title: string;
  /** Componentes AS-IS (Clase.método) cuyos requisitos verifica el escenario. */
  comp: RegExp;
  /** Fragmentos de código de error que identifican los requisitos vinculados. */
  codes: string[];
  given: string;
  when: string;
  expectCode: string;
  status?: number[];
  act: (c: Ctx) => Promise<Resp>;
};

const S = '/v1/savingsaccounts';
const FD = '/v1/fixeddepositaccounts';
const RD = '/v1/recurringdepositaccounts';
const cmd = (c: Ctx, path: string, command: string, body: Record<string, unknown>) =>
  c.h.post(path, { ...body, ...DF }, { command });
const tx = (
  c: Ctx,
  id: number,
  command: string,
  amount: number,
  date = T(-1),
  extra: Record<string, unknown> = {},
) =>
  c.h.post(
    `${S}/${id}/transactions`,
    {
      transactionDate: date,
      transactionAmount: amount,
      paymentTypeId: c.w.paymentTypeId,
      ...DF,
      locale: 'en',
      ...extra,
    },
    { command },
  );
const BLOCK = { reasonForBlock: 'Bloqueo sintético de prueba' };
const u = () => Math.random().toString(36).slice(2, 8);

const RULES: RuleDef[] = [
  {
    id: 'R-SA-01',
    title: 'Alta de cuenta con fecha futura',
    comp: /^SavingsAccount\.validateNewApplicationState$/,
    codes: ['cannot.be.a.future.date'],
    given: 'Cliente activo y producto de ahorro',
    when: 'Se solicita una cuenta con submittedOnDate = hoy + 5',
    expectCode: 'cannot.be.a.future.date',
    act: (c) =>
      c.h.post(S, { clientId: c.w.clientId, productId: c.w.savingsProductId, submittedOnDate: T(5), ...DF }),
  },
  {
    id: 'R-SA-02',
    title: 'Alta de cuenta anterior a la activación del cliente',
    comp: /^SavingsAccount\.validateNewApplicationState$/,
    codes: ['cannot.be.before.client.activation.date'],
    given: 'Cliente activado hace 120 días',
    when: 'Se solicita una cuenta con submittedOnDate = hoy − 200',
    expectCode: 'cannot.be.before.client.activation.date',
    act: (c) =>
      c.h.post(S, {
        clientId: c.w.clientId,
        productId: c.w.savingsProductId,
        submittedOnDate: T(-200),
        ...DF,
      }),
  },
  {
    id: 'R-SA-03',
    title: 'Alta de cuenta para un cliente no activo',
    comp: /(SavingsAccountAssembler|SavingsAccountWritePlatformServiceJpaRepositoryImpl|SavingsApplicationProcessWritePlatformServiceJpaRepositoryImpl)\.(assembleFrom|checkClientOrGroupActive)$/,
    codes: ['client.not.active'],
    given: 'Cliente en estado pendiente',
    when: 'Se solicita una cuenta de ahorro',
    expectCode: 'client.not.active',
    act: (c) =>
      c.h.post(S, {
        clientId: c.w.inactiveClientId,
        productId: c.w.savingsProductId,
        submittedOnDate: T(0),
        ...DF,
      }),
  },
  {
    id: 'R-DA-01',
    title: 'Alta de plazo fijo para un cliente no activo',
    comp: /(DepositAccountAssembler|DepositAccountWriteHelper|DepositApplicationProcessWritePlatformServiceJpaRepositoryImpl)\.(assembleFrom|checkClientOrGroupActive)$/,
    codes: ['client.not.active'],
    given: 'Cliente en estado pendiente',
    when: 'Se solicita un depósito a plazo fijo',
    expectCode: 'client.not.active',
    act: (c) =>
      c.h.post(FD, {
        clientId: c.w.inactiveClientId,
        productId: c.w.fdProductId,
        submittedOnDate: T(0),
        depositAmount: 5000,
        depositPeriod: 12,
        depositPeriodFrequencyId: 2,
        ...DF,
      }),
  },
  {
    id: 'R-SA-04',
    title: 'Aprobar una cuenta ya aprobada',
    comp: /^SavingsAccount\.(requirePendingApproval|approveApplication)$/,
    codes: ['not.in.submittedandpendingapproval.state'],
    given: 'Cuenta aprobada',
    when: 'Se vuelve a aprobar',
    expectCode: 'not.in.submittedandpendingapproval.state',
    act: async (c) => cmd(c, `${S}/${await c.ops.approvedSavings()}`, 'approve', { approvedOnDate: T(-1) }),
  },
  {
    id: 'R-SA-05',
    title: 'Deshacer la aprobación de una cuenta pendiente',
    comp: /^SavingsAccount\.undoApplicationApproval$/,
    codes: ['not.in.approved.state'],
    given: 'Cuenta pendiente de aprobación',
    when: 'Se ejecuta undoApproval',
    expectCode: 'not.in.approved.state',
    act: async (c) => c.h.post(`${S}/${await c.ops.submitSavings()}`, {}, { command: 'undoApproval' }),
  },
  {
    id: 'R-SA-06',
    title: 'Activar una cuenta no aprobada',
    comp: /^SavingsAccount\.activate$/,
    codes: ['not.in.approved.state'],
    given: 'Cuenta pendiente de aprobación',
    when: 'Se activa',
    expectCode: 'not.in.approved.state',
    act: async (c) => cmd(c, `${S}/${await c.ops.submitSavings()}`, 'activate', { activatedOnDate: T(-1) }),
  },
  {
    id: 'R-SA-07',
    title: 'Activar antes de la fecha de aprobación',
    comp: /^SavingsAccount\.activate$/,
    codes: ['cannot.be.before.approval.date'],
    given: 'Cuenta aprobada hace 90 días',
    when: 'Se activa con fecha hoy − 100',
    expectCode: 'cannot.be.before.approval.date',
    act: async (c) =>
      cmd(c, `${S}/${await c.ops.approvedSavings()}`, 'activate', { activatedOnDate: T(-100) }),
  },
  {
    id: 'R-SA-08',
    title: 'Activar con fecha futura',
    comp: /^SavingsAccount\.activate$/,
    codes: ['cannot.be.a.future.date'],
    given: 'Cuenta aprobada',
    when: 'Se activa con fecha hoy + 3',
    expectCode: 'cannot.be.a.future.date',
    act: async (c) => cmd(c, `${S}/${await c.ops.approvedSavings()}`, 'activate', { activatedOnDate: T(3) }),
  },
  {
    id: 'R-SA-09',
    title: 'Cerrar una cuenta que no está activa',
    comp: /^SavingsAccount\.close$/,
    codes: ['not.in.active.state'],
    given: 'Cuenta aprobada no activada',
    when: 'Se cierra',
    expectCode: 'not.in.active.state',
    act: async (c) => cmd(c, `${S}/${await c.ops.approvedSavings()}`, 'close', { closedOnDate: T(0) }),
  },
  {
    id: 'R-SA-10',
    title: 'Cerrar antes de la activación',
    comp: /^SavingsAccount\.close$/,
    codes: ['must.be.after.activation.date'],
    given: 'Cuenta activa desde hace 90 días, sin saldo',
    when: 'Se cierra con fecha hoy − 100',
    expectCode: 'must.be.after.activation.date',
    act: async (c) => cmd(c, `${S}/${await c.ops.activeSavings(0)}`, 'close', { closedOnDate: T(-100) }),
  },
  {
    id: 'R-SA-11',
    title: 'Cerrar con fecha futura',
    comp: /^SavingsAccount\.close$/,
    codes: ['cannot.be.a.future.date'],
    given: 'Cuenta activa sin saldo',
    when: 'Se cierra con fecha hoy + 3',
    expectCode: 'cannot.be.a.future.date',
    act: async (c) => cmd(c, `${S}/${await c.ops.activeSavings(0)}`, 'close', { closedOnDate: T(3) }),
  },
  {
    id: 'R-SA-12',
    title: 'Cerrar con saldo distinto de cero',
    comp: /^SavingsAccount\.close$/,
    codes: ['results.in.balance.not.zero'],
    given: 'Cuenta activa con saldo 1.000',
    when: 'Se cierra sin withdrawBalance',
    expectCode: 'results.in.balance.not.zero',
    act: async (c) => cmd(c, `${S}/${await c.ops.activeSavings(1000)}`, 'close', { closedOnDate: T(0) }),
  },
  {
    id: 'R-SA-13',
    title: 'Cerrar antes del último movimiento',
    comp: /^SavingsAccount\.close$/,
    codes: ['must.be.after.last.transaction.date'],
    given: 'Cuenta activa con un ingreso y un reintegro de ayer',
    when: 'Se cierra con fecha hoy − 2',
    expectCode: 'must.be.after.last.transaction.date',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      await tx(c, id, 'deposit', 50, T(-1));
      await tx(c, id, 'withdrawal', 50, T(-1));
      return cmd(c, `${S}/${id}`, 'close', { closedOnDate: T(-2) });
    },
  },
  {
    id: 'R-SA-14',
    title: 'Reintegro superior al saldo',
    comp: /^SavingsAccount\.(validateAccountBalanceDoesNotBecomeNegative|validateAccountBalanceDoesNotViolateOverdraft|withdraw|validateAccountBalanceConstraints)$|InsufficientAccountBalanceException/,
    codes: ['insufficient.account.balance'],
    given: 'Cuenta activa con saldo 1.000',
    when: 'Se retiran 5.000',
    expectCode: 'insufficient.account.balance',
    act: async (c) => tx(c, await c.ops.activeSavings(1000), 'withdrawal', 5000),
  },
  {
    id: 'R-SA-15',
    title: 'Ingreso en una cuenta no activa',
    comp: /^SavingsAccount\.(throwValidationForActiveStatus|deposit)$|SavingsAccountDomainServiceJpa\.handleDeposit/,
    codes: ['account.is.not.active'],
    given: 'Cuenta aprobada no activada',
    when: 'Se ingresan 100',
    expectCode: 'account.is.not.active',
    act: async (c) => tx(c, await c.ops.approvedSavings(), 'deposit', 100),
  },
  {
    id: 'R-SA-16',
    title: 'Ingreso anterior a la activación',
    comp: /^SavingsAccount\.(deposit|validateActivityNotBeforeActivationDate)/,
    codes: ['before.activation', 'cannot.be.before.activation.date'],
    given: 'Cuenta activa desde hace 90 días',
    when: 'Se ingresa con fecha hoy − 100',
    expectCode: 'activation',
    act: async (c) => tx(c, await c.ops.activeSavings(0), 'deposit', 100, T(-100)),
  },
  {
    id: 'R-SA-17',
    title: 'Ingreso con fecha futura',
    comp: /^SavingsAccount\.(deposit|validateActivityNotBeforeActivationDate)|SavingsAccountTransactionDataValidator\.validate$/,
    codes: ['future.date', 'futureDate', 'cannot.be.a.future.date'],
    given: 'Cuenta activa',
    when: 'Se ingresa con fecha hoy + 3',
    expectCode: 'future',
    act: async (c) => tx(c, await c.ops.activeSavings(0), 'deposit', 100, T(3)),
  },
  {
    id: 'R-SA-18',
    title: 'Desbloquear una cuenta no bloqueada',
    comp: /^SavingsAccount\.unblock$/,
    codes: ['not.in.blocked.state'],
    given: 'Cuenta activa sin bloqueo',
    when: 'Se ejecuta unblock',
    expectCode: 'not.in.blocked.state',
    act: async (c) => cmd(c, `${S}/${await c.ops.activeSavings(0)}`, 'unblock', {}),
  },
  {
    id: 'R-SA-19',
    title: 'Bloquear abonos dos veces',
    comp: /^SavingsAccount\.blockCredits$/,
    codes: ['currently.set'],
    given: 'Cuenta activa con abonos bloqueados',
    when: 'Se vuelve a ejecutar blockCredit',
    expectCode: 'currently.set',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      await c.h.post(`${S}/${id}`, BLOCK, { command: 'blockCredit' });
      return c.h.post(`${S}/${id}`, BLOCK, { command: 'blockCredit' });
    },
  },
  {
    id: 'R-SA-20',
    title: 'Desbloquear abonos no bloqueados',
    comp: /^SavingsAccount\.unblockCredits$/,
    codes: ['credits.are.not.blocked'],
    given: 'Cuenta activa sin bloqueo',
    when: 'Se ejecuta unblockCredit',
    expectCode: 'credits.are.not.blocked',
    act: async (c) => cmd(c, `${S}/${await c.ops.activeSavings(0)}`, 'unblockCredit', {}),
  },
  {
    id: 'R-SA-21',
    title: 'Bloquear cargos dos veces',
    comp: /^SavingsAccount\.blockDebits$/,
    codes: ['currently.set'],
    given: 'Cuenta activa con cargos bloqueados',
    when: 'Se vuelve a ejecutar blockDebit',
    expectCode: 'currently.set',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      await c.h.post(`${S}/${id}`, BLOCK, { command: 'blockDebit' });
      return c.h.post(`${S}/${id}`, BLOCK, { command: 'blockDebit' });
    },
  },
  {
    id: 'R-SA-22',
    title: 'Desbloquear cargos no bloqueados',
    comp: /^SavingsAccount\.unblockDebits$/,
    codes: ['debits.are.not.blocked'],
    given: 'Cuenta activa sin bloqueo',
    when: 'Se ejecuta unblockDebit',
    expectCode: 'debits.are.not.blocked',
    act: async (c) => cmd(c, `${S}/${await c.ops.activeSavings(0)}`, 'unblockDebit', {}),
  },
  {
    id: 'R-SA-23',
    title: 'Reintegro con cargos bloqueados',
    comp: /^SavingsAccount\.validateForDebitBlock$/,
    codes: ['debit.transaction.not.allowed'],
    given: 'Cuenta activa con saldo 1.000 y cargos bloqueados',
    when: 'Se retiran 10',
    expectCode: 'debit.transaction.not.allowed',
    act: async (c) => {
      const id = await c.ops.activeSavings(1000);
      await c.h.post(`${S}/${id}`, BLOCK, { command: 'blockDebit' });
      return tx(c, id, 'withdrawal', 10);
    },
  },
  {
    id: 'R-SA-24',
    title: 'Ingreso con abonos bloqueados',
    comp: /^SavingsAccount\.validateForCreditBlock$/,
    codes: ['credit.transaction.not.allowed'],
    given: 'Cuenta activa con abonos bloqueados',
    when: 'Se ingresan 10',
    expectCode: 'credit.transaction.not.allowed',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      await c.h.post(`${S}/${id}`, BLOCK, { command: 'blockCredit' });
      return tx(c, id, 'deposit', 10);
    },
  },
  {
    id: 'R-SA-25',
    title: 'Operar con la cuenta bloqueada',
    comp: /^SavingsAccount\.validateForAccountBlock$/,
    codes: ['blocked.transaction.not.allowed'],
    given: 'Cuenta activa bloqueada',
    when: 'Se ingresan 10',
    expectCode: 'blocked.transaction.not.allowed',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      await c.h.post(`${S}/${id}`, BLOCK, { command: 'block' });
      return tx(c, id, 'deposit', 10);
    },
  },
  {
    id: 'R-SA-26',
    title: 'Retención sin motivo',
    comp: /SavingsAccountWritePlatformServiceJpaRepositoryImpl\.validateReasonForHold/,
    codes: ['Reason For Block is Mandatory', 'reasonForBlock'],
    given: 'Cuenta activa con saldo',
    when: 'Se retiene un importe sin reasonForBlock',
    expectCode: 'reasonForBlock',
    act: async (c) =>
      c.h.post(
        `${S}/${await c.ops.activeSavings(500)}/transactions`,
        { transactionDate: T(-1), transactionAmount: 10, ...DF },
        { command: 'holdAmount' },
      ),
  },
  {
    id: 'R-SA-27',
    title: 'Liberar una retención inexistente',
    comp: /SavingsAccountWritePlatformServiceJpaRepositoryImpl\.releaseAmount/,
    codes: ['trasaction.id.invalid'],
    given: 'Cuenta activa',
    when: 'Se libera la transacción 999999',
    expectCode: 'trasaction.id.invalid',
    status: [400, 403, 404],
    act: async (c) =>
      c.h.post(`${S}/${await c.ops.activeSavings(0)}/transactions/999999`, {}, { command: 'releaseAmount' }),
  },
  {
    id: 'R-SA-28',
    title: 'Anular dos veces el mismo movimiento',
    comp: /^SavingsAccount\.(undoTransaction|undoSavingsTransaction)$/,
    codes: [
      'Savings account transaction with identifier',
      'already.reversed',
      'transaction.update.not.allowed',
    ],
    given: 'Cuenta activa con un ingreso anulado',
    when: 'Se vuelve a anular el ingreso',
    expectCode: '',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      const d = await tx(c, id, 'deposit', 25);
      await c.h.post(`${S}/${id}/transactions/${d.json?.resourceId}`, {}, { command: 'undo' });
      return c.h.post(`${S}/${id}/transactions/${d.json?.resourceId}`, {}, { command: 'undo' });
    },
  },
  {
    id: 'R-SA-29',
    title: 'Anular un movimiento inexistente',
    comp: /^SavingsAccount\.(undoTransaction|undoSavingsTransaction)$/,
    codes: ['trasaction.id.invalid'],
    given: 'Cuenta activa',
    when: 'Se anula la transacción 999999',
    expectCode: 'trasaction.id.invalid',
    status: [400, 403, 404],
    act: async (c) =>
      c.h.post(`${S}/${await c.ops.activeSavings(0)}/transactions/999999`, {}, { command: 'undo' }),
  },
  {
    id: 'R-CH-01',
    title: 'Cobrar dos veces el mismo cargo',
    comp: /^SavingsAccount\.payCharge$/,
    codes: ['transaction.invalid.account.charge.is.paid'],
    given: 'Cuenta activa con saldo y un cargo de 10 pagado',
    when: 'Se vuelve a pagar',
    expectCode: 'charge.is.paid',
    act: async (c) => {
      const id = await c.ops.activeSavings(500);
      const ch = await c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(-1),
        ...DF,
        locale: 'en',
      });
      const p = `${S}/${id}/charges/${ch.json?.resourceId}`;
      await c.h.post(p, { amount: 10, dueDate: T(-1), ...DF, locale: 'en' }, { command: 'paycharge' });
      return c.h.post(p, { amount: 10, dueDate: T(-1), ...DF, locale: 'en' }, { command: 'paycharge' });
    },
  },
  {
    id: 'R-CH-02',
    title: 'Pagar más importe del adeudado',
    comp: /^SavingsAccount\.payCharge$/,
    codes: ['transaction.invalid.charge.amount.paid.in.access'],
    given: 'Cuenta activa con un cargo de 10',
    when: 'Se pagan 999',
    expectCode: 'paid.in.access',
    act: async (c) => {
      const id = await c.ops.activeSavings(2000);
      const ch = await c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(-1),
        ...DF,
        locale: 'en',
      });
      return c.h.post(
        `${S}/${id}/charges/${ch.json?.resourceId}`,
        { amount: 999, dueDate: T(-1), ...DF, locale: 'en' },
        { command: 'paycharge' },
      );
    },
  },
  {
    id: 'R-CH-03',
    title: 'Pagar un cargo con fecha futura',
    comp: /^SavingsAccount\.payCharge$/,
    codes: ['transaction.is.futureDate'],
    given: 'Cuenta activa con un cargo de 10',
    when: 'Se paga con fecha hoy + 3',
    expectCode: 'futureDate',
    act: async (c) => {
      const id = await c.ops.activeSavings(500);
      const ch = await c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(-1),
        ...DF,
        locale: 'en',
      });
      return c.h.post(
        `${S}/${id}/charges/${ch.json?.resourceId}`,
        { amount: 10, dueDate: T(3), ...DF, locale: 'en' },
        { command: 'paycharge' },
      );
    },
  },
  {
    id: 'R-CH-04',
    title: 'Condonar un cargo ya pagado',
    comp: /^SavingsAccount\.waiveCharge$/,
    codes: ['transaction.invalid.account.charge.is.paid'],
    given: 'Cuenta activa con un cargo pagado',
    when: 'Se condona',
    expectCode: 'charge.is.paid',
    act: async (c) => {
      const id = await c.ops.activeSavings(500);
      const ch = await c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(-1),
        ...DF,
        locale: 'en',
      });
      const p = `${S}/${id}/charges/${ch.json?.resourceId}`;
      await c.h.post(p, { amount: 10, dueDate: T(-1), ...DF, locale: 'en' }, { command: 'paycharge' });
      return c.h.post(p, {}, { command: 'waive' });
    },
  },
  {
    id: 'R-CH-05',
    title: 'Condonar dos veces',
    comp: /^SavingsAccount\.waiveCharge$/,
    codes: ['transaction.invalid.account.charge.is.already.waived'],
    given: 'Cuenta activa con un cargo condonado',
    when: 'Se vuelve a condonar',
    expectCode: 'already.waived',
    act: async (c) => {
      const id = await c.ops.activeSavings(500);
      const ch = await c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(-1),
        ...DF,
        locale: 'en',
      });
      const p = `${S}/${id}/charges/${ch.json?.resourceId}`;
      await c.h.post(p, {}, { command: 'waive' });
      return c.h.post(p, {}, { command: 'waive' });
    },
  },
  {
    id: 'R-CH-06',
    title: 'Dos cuotas anuales en la misma cuenta',
    comp: /^SavingsAccount\.addCharge$/,
    codes: ['multiple.annual.fee.per.account.not.supported'],
    given: 'Cuenta activa con una cuota anual',
    when: 'Se añade otra cuota anual',
    expectCode: 'multiple.annual.fee.per.account.not.supported',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      const body = {
        chargeId: c.w.charges.annualFee,
        amount: 25,
        feeOnMonthDay: '01 December',
        monthDayFormat: 'dd MMMM',
        locale: 'en',
      };
      await c.h.post(`${S}/${id}/charges`, body);
      return c.h.post(`${S}/${id}/charges`, body);
    },
  },
  {
    id: 'R-CH-07',
    title: 'Cargo de apertura sobre cuenta activa',
    comp: /^SavingsAccount\.addCharge$/,
    codes: ['not.valid.account.status.cannot.add.activation.time.charge'],
    given: 'Cuenta activa',
    when: 'Se añade un cargo de activación',
    expectCode: 'activation.time.charge',
    act: async (c) =>
      c.h.post(`${S}/${await c.ops.activeSavings(0)}/charges`, {
        chargeId: c.w.charges.activation,
        amount: 5,
        locale: 'en',
      }),
  },
  {
    id: 'R-CH-08',
    title: 'Cargo sobre cuenta cerrada',
    comp: /^SavingsAccount\.addCharge$/,
    codes: ['transaction.invalid.account.is.closed'],
    given: 'Cuenta cerrada',
    when: 'Se añade un cargo puntual',
    expectCode: 'account.is.closed',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      await cmd(c, `${S}/${id}`, 'close', { closedOnDate: T(0) });
      return c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(0),
        ...DF,
        locale: 'en',
      });
    },
  },
  {
    id: 'R-CH-09',
    title: 'Borrar un cargo de una cuenta activa',
    comp: /^SavingsAccount\.removeCharge$/,
    codes: ['delete.transaction.invalid.account.is.active'],
    given: 'Cuenta activa con un cargo',
    when: 'Se borra el cargo',
    expectCode: 'account.is.active',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      const ch = await c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(0),
        ...DF,
        locale: 'en',
      });
      return c.h.del(`${S}/${id}/charges/${ch.json?.resourceId}`);
    },
  },
  {
    id: 'R-CH-10',
    title: 'Inactivar un cargo no recurrente',
    comp: /^SavingsAccount\.inactivateCharge$/,
    codes: ['charge.inactivation.allowed.only.for.recurring.charges'],
    given: 'Cuenta activa con un cargo puntual',
    when: 'Se inactiva el cargo',
    expectCode: 'only.for.recurring.charges',
    act: async (c) => {
      const id = await c.ops.activeSavings(0);
      const ch = await c.h.post(`${S}/${id}/charges`, {
        chargeId: c.w.charges.due,
        amount: 10,
        dueDate: T(0),
        ...DF,
        locale: 'en',
      });
      return c.h.post(
        `${S}/${id}/charges/${ch.json?.resourceId}`,
        { inactivationOnDate: T(0), ...DF },
        { command: 'inactivate' },
      );
    },
  },
  {
    id: 'R-FP-01',
    title: 'Producto a plazo con plazo máximo menor que el mínimo',
    comp: /^FixedDepositProduct\.validateDomainRules$/,
    codes: ['max.term.lessthan.min.term'],
    given: 'Catálogo de depósitos',
    when: 'Se crea un producto con minDepositTerm 60 y maxDepositTerm 6',
    expectCode: 'max.term.lessthan.min.term',
    act: (c) =>
      c.h.post('/v1/fixeddepositproducts', fdProductBody(u(), { minDepositTerm: 60, maxDepositTerm: 6 })),
  },
  {
    id: 'R-FP-02',
    title: 'Producto a plazo sin tabla de tipos ni tipo nominal',
    comp: /^FixedDepositProduct\.validateDomainRules$/,
    codes: ['interest.chart.or.nominal.interest.rate.required'],
    given: 'Catálogo de depósitos',
    when: 'Se crea un producto sin charts',
    expectCode: 'interest.chart.or.nominal.interest.rate.required',
    act: (c) => c.h.post('/v1/fixeddepositproducts', fdProductBody(u(), { charts: undefined })),
  },
  {
    id: 'R-RP-01',
    title: 'Producto recurrente con plazo máximo menor que el mínimo',
    comp: /^RecurringDepositProduct\.validateDomainRules$/,
    codes: ['max.term.lessthan.min.term'],
    given: 'Catálogo de depósitos',
    when: 'Se crea un producto recurrente con minDepositTerm 60 y maxDepositTerm 6',
    expectCode: 'max.term.lessthan.min.term',
    act: (c) =>
      c.h.post('/v1/recurringdepositproducts', rdProductBody(u(), { minDepositTerm: 60, maxDepositTerm: 6 })),
  },
  {
    id: 'R-RP-02',
    title: 'Producto recurrente sin tabla de tipos ni tipo nominal',
    comp: /^RecurringDepositProduct\.validateDomainRules$/,
    codes: ['interest.chart.or.nominal.interest.rate.required'],
    given: 'Catálogo de depósitos',
    when: 'Se crea un producto recurrente sin charts',
    expectCode: 'interest.chart.or.nominal.interest.rate.required',
    act: (c) => c.h.post('/v1/recurringdepositproducts', rdProductBody(u(), { charts: undefined })),
  },
  {
    id: 'R-SP-01',
    title: 'Producto de ahorro con nombre duplicado',
    comp: /SavingsProductWritePlatformServiceJpaRepositoryImpl\.handleDataIntegrityIssues/,
    codes: ['duplicate.name', 'name'],
    given: 'Producto de ahorro existente',
    when: 'Se crea otro con el mismo nombre',
    expectCode: 'duplicate',
    status: [400, 403],
    act: (c) => c.h.post('/v1/savingsproducts', savingsProductBody(c.w.run)),
  },
  {
    id: 'R-FA-01',
    title: 'Plazo fijo fuera del rango de plazos',
    comp: /^FixedDepositAccount\.validateDomainRules$/,
    codes: ['deposit.period.not.between.min.and.max.deposit.term'],
    given: 'Producto a plazo con plazos 6–60 meses',
    when: 'Se solicita un depósito a 100 meses',
    expectCode: 'deposit.period.not.between.min.and.max.deposit.term',
    act: (c) =>
      c.h.post(FD, {
        clientId: c.w.clientId,
        productId: c.w.fdProductId,
        submittedOnDate: T(0),
        depositAmount: 5000,
        depositPeriod: 100,
        depositPeriodFrequencyId: 2,
        ...DF,
      }),
  },
  {
    id: 'R-FA-02',
    title: 'Cerrar un plazo fijo no vencido',
    comp: /^FixedDepositAccount\.close$/,
    codes: ['not.in.matured.state'],
    given: 'Depósito a plazo activo no vencido',
    when: 'Se ejecuta close',
    expectCode: 'not.in.matured.state',
    act: async (c) =>
      cmd(c, `${FD}/${await c.ops.activeFd()}`, 'close', { closedOnDate: T(0), onAccountClosureId: 100 }),
  },
  {
    id: 'R-FA-03',
    title: 'Cancelación anticipada con fecha futura',
    comp: /^FixedDepositAccount\.prematureClosure$/,
    codes: ['cannot.be.a.future.date'],
    given: 'Depósito a plazo activo',
    when: 'Se cancela anticipadamente con fecha hoy + 3',
    expectCode: 'future',
    act: async (c) =>
      cmd(c, `${FD}/${await c.ops.activeFd()}`, 'prematureClose', {
        closedOnDate: T(3),
        onAccountClosureId: 100,
      }),
  },
  {
    id: 'R-FA-04',
    title: 'Cancelación anticipada anterior a la activación',
    comp: /^FixedDepositAccount\.prematureClosure$/,
    codes: ['must.be.after.activation.date'],
    given: 'Depósito a plazo activo desde hace 60 días',
    when: 'Se cancela con fecha hoy − 70',
    expectCode: 'activation',
    act: async (c) =>
      cmd(c, `${FD}/${await c.ops.activeFd()}`, 'prematureClose', {
        closedOnDate: T(-70),
        onAccountClosureId: 100,
      }),
  },
  {
    id: 'R-RA-01',
    title: 'Cerrar un depósito recurrente no vencido',
    comp: /^RecurringDepositAccount\.close$/,
    codes: ['not.in.matured.state'],
    given: 'Depósito recurrente activo',
    when: 'Se ejecuta close',
    expectCode: 'not.in.matured.state',
    act: async (c) =>
      cmd(c, `${RD}/${await c.ops.activeRd()}`, 'close', { closedOnDate: T(0), onAccountClosureId: 100 }),
  },
  {
    id: 'R-RA-02',
    title: 'Cancelación anticipada de recurrente con fecha futura',
    comp: /^RecurringDepositAccount\.prematureClosure$/,
    codes: ['cannot.be.a.future.date'],
    given: 'Depósito recurrente activo',
    when: 'Se cancela con fecha hoy + 3',
    expectCode: 'future',
    act: async (c) =>
      cmd(c, `${RD}/${await c.ops.activeRd()}`, 'prematureClose', {
        closedOnDate: T(3),
        onAccountClosureId: 100,
      }),
  },
  {
    id: 'R-RA-03',
    title: 'Activar un recurrente antes de su primer ingreso previsto',
    comp: /^RecurringDepositAccount\.activate$/,
    codes: ['cannot.be.before.expected.first.deposit.date'],
    given: 'Depósito recurrente aprobado con primer ingreso previsto hoy − 10',
    when: 'Se activa con fecha hoy − 60',
    expectCode: 'cannot.be.before.expected.first.deposit.date',
    act: async (c) => {
      const id = await c.ops.submitRd({ expectedFirstDepositOnDate: T(-10) });
      await c.ops.approve(id, T(-60), 'recurringdepositaccounts');
      return cmd(c, `${RD}/${id}`, 'activate', { activatedOnDate: T(-60) });
    },
  },
  {
    id: 'R-RA-04',
    title: 'Recurrente fuera del rango de plazos',
    comp: /^RecurringDepositAccount\.validateDomainRules$/,
    codes: ['deposit.period.not.between.min.and.max.deposit.term'],
    given: 'Producto recurrente con plazos 6–60 meses',
    when: 'Se solicita a 100 meses',
    expectCode: 'deposit.period.not.between.min.and.max.deposit.term',
    act: (c) =>
      c.h.post(RD, {
        clientId: c.w.clientId,
        productId: c.w.rdProductId,
        submittedOnDate: T(0),
        depositPeriod: 100,
        depositPeriodFrequencyId: 2,
        mandatoryRecommendedDepositAmount: 100,
        recurringFrequency: 1,
        recurringFrequencyType: 2,
        isCalendarInherited: false,
        expectedFirstDepositOnDate: T(1),
        ...DF,
      }),
  },
  {
    id: 'R-API-01',
    title: 'Comando no reconocido sobre una cuenta de ahorro',
    comp: /SavingsAccountsApiResource\.(handleCommands|handleCommand)/,
    codes: ['command'],
    given: 'Cuenta activa',
    when: 'Se envía command=foo',
    expectCode: 'unsupported',
    status: [400],
    act: async (c) => c.h.post(`${S}/${await c.ops.activeSavings(0)}`, {}, { command: 'foo' }),
  },
  {
    id: 'R-API-02',
    title: 'Comando no reconocido en movimientos',
    comp: /SavingsAccountTransactionsApiResource/,
    codes: ['command'],
    given: 'Cuenta activa',
    when: 'Se envía command=foo sobre transacciones',
    expectCode: 'unsupported',
    status: [400],
    act: async (c) =>
      c.h.post(
        `${S}/${await c.ops.activeSavings(0)}/transactions`,
        { transactionDate: T(0), transactionAmount: 1, ...DF, locale: 'en' },
        { command: 'foo' },
      ),
  },
  {
    id: 'R-API-03',
    title: 'Estado de cargos no reconocido',
    comp: /(FixedDepositAccountsApiResource|RecurringDepositAccountsApiResource|SavingsAccountsApiResource)\.retrieveOne/,
    codes: ['status'],
    given: 'Cuenta existente',
    when: 'Se consulta con chargeStatus=foo',
    expectCode: 'unsupported',
    status: [400],
    act: async (c) => c.h.get(`${S}/${await c.ops.activeSavings(0)}`, { chargeStatus: 'foo' }),
  },
  {
    id: 'R-API-04',
    title: 'Cuenta inexistente',
    comp: /SavingsAccountRepositoryWrapper\.findOneWithNotFoundDetection|SavingsAccountNotFoundException/,
    codes: ['saving.account.id.invalid', 'savingsaccount.id.invalid'],
    given: '—',
    when: 'Se consulta la cuenta 99999999',
    expectCode: 'id.invalid',
    status: [404],
    act: (c) => c.h.get(`${S}/99999999`),
  },
  {
    id: 'R-API-05',
    title: 'Producto inexistente',
    comp: /SavingsProductReadPlatformServiceImpl|SavingsProductNotFoundException|ClientSavingsReadServiceImpl\.validateSavingsProductExists/,
    codes: ['savingproduct.id.invalid', 'savingsproduct.id.invalid'],
    given: '—',
    when: 'Se consulta el producto 99999999',
    expectCode: 'id.invalid',
    status: [404],
    act: (c) => c.h.get('/v1/savingsproducts/99999999'),
  },
];

export const buildRuleCases = (reqs: Req[]): Case[] =>
  RULES.map((r) => {
    const linked = reqs.filter(
      (q) =>
        ['BR', 'VAL', 'ERR'].includes(q.type) &&
        r.comp.test(q.component) &&
        (r.codes.some((code) => (q.title + ' ' + q.description).includes(code)) ||
          (q.type === 'BR' && (q.title + q.description).includes('validation.msg.validation.errors.exist'))),
    );
    return {
      id: `TC-${r.id}`,
      family: 'Reglas de negocio y errores',
      title: r.title,
      reqs: linked.map((q) => q.id),
      actor: 'Usuario back-office autenticado',
      precondition: r.given,
      data: 'Datos sintéticos (cliente, producto y cuenta creados por el plan)',
      action: r.when,
      expected: `Rechazo HTTP ${(r.status ?? [400, 403]).join('/')}${r.expectCode ? ` con código que contiene «${r.expectCode}»` : ''}`,
      run: async (c: Ctx): Promise<Outcome> => {
        const res = await r.act(c);
        const codes = errorCodes(res);
        const okStatus = (r.status ?? [400, 403]).includes(res.status);
        const okCode =
          !r.expectCode ||
          codes.some((x) => x.toLowerCase().includes(r.expectCode.toLowerCase())) ||
          res.text.toLowerCase().includes(r.expectCode.toLowerCase());
        return okStatus && okCode ? pass(brief(res)) : fail(brief(res));
      },
    } satisfies Case;
  });
