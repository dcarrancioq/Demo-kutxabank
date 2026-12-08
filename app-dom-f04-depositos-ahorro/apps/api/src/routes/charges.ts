/** Cargos de cuenta: SavingsAccountChargesApiResource (alta, consulta, modificación, cobro, condonación, inactivación y borrado). */
import { AccountStatus, ChargeTime, TxType, addPeriod, today } from '@f04/shared';
import type { FastifyInstance, FastifyRequest } from 'fastify';
import type { SavingsAccount, SavingsAccountCharge } from '@prisma/client';
import { prisma, type Tx } from '../db';
import { businessValidation, notFound, unsupportedQuery } from '../errors';
import { body, command, op, pathId, query, route } from '../registry';
import { validate, type ValidateOptions } from '../validation';
import { date, int, loadAccount, num, round2, userId, type Body } from '../domain/common';
import { createAccountCharge, loadChargeDef } from '../domain/accounts';
import { insertTx, payCharge, recompute } from '../domain/ledger';
import { accountChargeJson, chargeDefJson } from '../domain/serialize';

const TAG = 'Cargos de cuenta';
const P = '/v1/savingsaccounts/{savingsAccountId}/charges';
const V = 'SavingsAccountChargeDataValidator';
const ADD: ValidateOptions = {
  resource: 'savingsaccountcharge',
  validators: [`${V}.validateAdd`],
  required: ['chargeId'],
};
const UPDATE: ValidateOptions = { resource: 'savingsaccountcharge', validators: [`${V}.validateUpdate`] };
const PAY: ValidateOptions = {
  resource: 'savingsaccountcharge',
  validators: [`${V}.validatePayCharge`],
  required: ['amount', 'dueDate'],
};
const INACTIVATE: ValidateOptions = { resource: 'savingsaccountcharge', validators: [], supported: null };

const sv = (code: string, message = code) =>
  businessValidation(`validation.msg.savingsaccount.${code}`, message, 'id');
const RECURRING: number[] = [ChargeTime.ANNUAL_FEE, ChargeTime.MONTHLY_FEE, ChargeTime.WEEKLY_FEE];

function assertActive(a: SavingsAccount) {
  if (a.status_enum === AccountStatus.CLOSED)
    throw sv('transaction.invalid.account.is.closed', 'Account is closed');
  if (a.status_enum !== AccountStatus.ACTIVE)
    throw sv('transaction.invalid.account.is.not.active', 'Account is not active');
}
function assertOpen(ch: SavingsAccountCharge) {
  if (ch.is_active === false) throw sv('charge.is.not.active', 'Charge is not active');
  if (ch.waived) throw sv('transaction.invalid.account.charge.is.already.waived', 'Charge is already waived');
  if (ch.is_paid_derived) throw sv('transaction.invalid.account.charge.is.paid', 'Charge is already paid');
}

/** SavingsAccount.payCharge: fechas, cargos automáticos, cuota anual y exceso sobre lo adeudado. */
async function pay(db: Tx, a: SavingsAccount, ch: SavingsAccountCharge, b: Body, uid: number | null) {
  assertActive(a);
  if (ch.is_active === false) throw sv('charge.is.not.active', 'Charge is not active');
  const d = date(b, 'dueDate', 'savingsaccountcharge')!;
  const amount = num(b, 'amount')!;
  if (a.activatedon_date && d < a.activatedon_date)
    throw businessValidation(
      'validation.msg.savingsaccount.transaction.before.activationDate',
      'Transaction date cannot be before the activation date',
      'dueAsOfDate',
    );
  if (d > today())
    throw businessValidation(
      'validation.msg.savingsaccount.transaction.is.futureDate',
      'Transaction date cannot be in the future',
      'dueAsOfDate',
    );
  if (ch.charge_time_enum === ChargeTime.ACTIVATION)
    throw sv(
      'transaction.not.valid.cannot.pay.activation.time.charge.is.automated',
      'Activation charges are collected automatically',
    );
  if (ch.charge_time_enum === ChargeTime.ANNUAL_FEE) {
    if (!ch.charge_due_date) throw sv('no.annualfee.settings', 'No annual fee settings');
    if (d < ch.charge_due_date)
      throw sv('transaction.before.dueDate', 'Transaction date cannot be before the due date');
  }
  if (ch.waived) throw sv('transaction.invalid.account.charge.is.already.waived', 'Charge is already waived');
  if (ch.is_paid_derived) throw sv('transaction.invalid.account.charge.is.paid', 'Charge is already paid');
  if ((ch.amount_outstanding_derived ?? 0) + 1e-9 < amount)
    throw sv(
      'transaction.invalid.charge.amount.paid.in.access',
      'Amount paid is greater than the outstanding amount',
    );
  return payCharge(db, a, ch, amount, d, uid);
}

/** SavingsAccount.waiveCharge: crea el movimiento de condonación (no altera el saldo). */
async function waive(db: Tx, a: SavingsAccount, ch: SavingsAccountCharge, uid: number | null) {
  assertActive(a);
  if (ch.is_active === false) throw sv('charge.is.not.active', 'Charge is not active');
  if (ch.charge_time_enum === ChargeTime.WITHDRAWAL_FEE)
    throw sv(
      'transaction.invalid.waiver.of.withdrawal.fee.not.supported',
      'Waiver of withdrawal fee is not supported',
    );
  assertOpen(ch);
  const amount = ch.amount_outstanding_derived ?? 0;
  const t = await insertTx(db, a, {
    type: TxType.WAIVE_CHARGES,
    date: ch.charge_due_date && ch.charge_due_date <= today() ? ch.charge_due_date : today(),
    amount,
    userId: uid,
  });
  await db.savingsAccountChargePaidBy.create({
    data: { savings_account_transaction_id: t.id, savings_account_charge_id: ch.id, amount },
  });
  await db.savingsAccountCharge.update({
    where: { id: ch.id },
    data: {
      waived: true,
      amount_waived_derived: round2((ch.amount_waived_derived ?? 0) + amount),
      amount_outstanding_derived: 0,
    },
  });
  await recompute(db, a.id);
  return t;
}

export function registerCharges(app: FastifyInstance) {
  const acct = (req: FastifyRequest) => (db: Tx) => loadAccount(db, pathId(req, 'savingsAccountId'), null);
  const charge = async (db: Tx, a: SavingsAccount, id: number) => {
    const ch =
      id > 0 ? await db.savingsAccountCharge.findFirst({ where: { id, savings_account_id: a.id } }) : null;
    if (!ch)
      throw notFound(
        'error.msg.savings.account.charge.id.invalid',
        `Savings account charge with identifier ${id} does not exist`,
      );
    return ch;
  };
  const json = async (db: Tx, a: SavingsAccount, ch: SavingsAccountCharge) =>
    accountChargeJson(
      ch,
      ch.charge_id ? await db.extCharge.findUnique({ where: { id: ch.charge_id } }) : null,
      a,
    );
  const res = (a: SavingsAccount, id: number, changes: Record<string, unknown> = {}) => ({
    officeId: 1,
    clientId: a.client_id,
    savingsId: a.id,
    resourceId: id,
    changes,
  });

  route(
    app,
    op('GET', P, {
      tag: TAG,
      permission: 'READ_SAVINGSACCOUNTCHARGE',
      response: 'list',
      query: { chargeStatus: { description: 'all | active | inactive' } },
    }),
    async (req) => {
      const q = query(req);
      const status = q.chargeStatus ?? 'all';
      if (!['all', 'active', 'inactive'].includes(status)) throw unsupportedQuery('chargeStatus', status);
      const a = await acct(req)(prisma);
      const rows = await prisma.savingsAccountCharge.findMany({
        where: { savings_account_id: a.id, ...(status === 'all' ? {} : { is_active: status === 'active' }) },
        orderBy: { id: 'asc' },
      });
      return Promise.all(rows.map((c) => json(prisma, a, c)));
    },
  );
  route(
    app,
    op('GET', `${P}/template`, { tag: TAG, permission: 'READ_SAVINGSACCOUNTCHARGE' }),
    async (req) => {
      const a = await acct(req)(prisma);
      const defs = await prisma.extCharge.findMany({
        where: { charge_applies_to_enum: 2, is_active: true, currency_code: a.currency_code ?? 'EUR' },
      });
      return { chargeOptions: defs.map(chargeDefJson) };
    },
  );
  route(
    app,
    op('POST', P, { tag: TAG, permission: 'CREATE_SAVINGSACCOUNTCHARGE', response: 'command' }),
    async (req) => {
      const b = body(req);
      validate(b, ADD);
      return prisma.$transaction(async (db) => {
        const a = await acct(req)(db);
        const def = await loadChargeDef(db, int(b, 'chargeId'));
        if (def.currency_code !== (a.currency_code ?? 'EUR'))
          throw sv(
            'transaction.invalid.account.currency.and.charge.currency.not.same',
            'Account and charge currency are not the same',
          );
        const ch = await createAccountCharge(db, a, def, b);
        return res(a, ch.id);
      });
    },
  );
  route(
    app,
    op('GET', `${P}/{savingsAccountChargeId}`, { tag: TAG, permission: 'READ_SAVINGSACCOUNTCHARGE' }),
    async (req) => {
      const a = await acct(req)(prisma);
      return json(prisma, a, await charge(prisma, a, pathId(req, 'savingsAccountChargeId')));
    },
  );
  route(
    app,
    op('PUT', `${P}/{savingsAccountChargeId}`, {
      tag: TAG,
      permission: 'UPDATE_SAVINGSACCOUNTCHARGE',
      response: 'command',
    }),
    async (req) => {
      const b = body(req);
      validate(b, UPDATE);
      return prisma.$transaction(async (db) => {
        const a = await acct(req)(db);
        const ch = await charge(db, a, pathId(req, 'savingsAccountChargeId'));
        if (a.status_enum === AccountStatus.CLOSED)
          throw sv('update.transaction.invalid.account.is.closed', 'Account is closed');
        assertOpen(ch);
        const changes: Record<string, unknown> = {};
        const data: Record<string, unknown> = {};
        if (b.amount !== undefined) {
          const v = num(b, 'amount')!;
          if (ch.charge_calculation_enum === 2) data.calculation_percentage = v;
          else
            Object.assign(data, {
              amount: v,
              amount_outstanding_derived: round2(
                v - (ch.amount_paid_derived ?? 0) - (ch.amount_waived_derived ?? 0),
              ),
            });
          changes.amount = v;
        }
        if (b.dueDate !== undefined) {
          data.charge_due_date = date(b, 'dueDate', 'savingsaccountcharge');
          changes.dueDate = b.dueDate;
        }
        if (b.feeInterval !== undefined) {
          data.fee_interval = int(b, 'feeInterval');
          changes.feeInterval = data.fee_interval;
        }
        await db.savingsAccountCharge.update({
          where: { id: ch.id },
          data: { ...data, last_modified_on_utc: new Date() },
        });
        return res(a, ch.id, changes);
      });
    },
  );
  /** SavingsAccountCharge.getNextDueDateFrom: siguiente vencimiento del cargo recurrente a partir de una fecha. */
  const nextDueFrom = (ch: SavingsAccountCharge, from: string) => {
    const step = (x: string) =>
      ch.charge_time_enum === ChargeTime.ANNUAL_FEE
        ? addPeriod(x, 1, 3)
        : ch.charge_time_enum === ChargeTime.WEEKLY_FEE
          ? addPeriod(x, ch.fee_interval ?? 1, 1)
          : addPeriod(x, ch.fee_interval ?? 1, 2);
    let n: string;
    if (ch.charge_time_enum === ChargeTime.ANNUAL_FEE || ch.charge_time_enum === ChargeTime.MONTHLY_FEE) {
      const y = Number(from.slice(0, 4));
      const m = ch.fee_on_month ?? Number(from.slice(5, 7));
      const dim = new Date(Date.UTC(y, m, 0)).getUTCDate();
      n = `${y}-${String(m).padStart(2, '0')}-${String(Math.min(ch.fee_on_day ?? 1, dim)).padStart(2, '0')}`;
    } else n = ch.charge_due_date ?? from;
    let guard = 0;
    while (n < from && guard++ < 2000) n = step(n);
    return n;
  };

  const CMD_PERM: Record<string, string> = {
    paycharge: 'PAY_SAVINGSACCOUNTCHARGE',
    waive: 'WAIVE_SAVINGSACCOUNTCHARGE',
    inactivate: 'INACTIVATE_SAVINGSACCOUNTCHARGE',
  };
  route(
    app,
    op('POST', `${P}/{savingsAccountChargeId}`, {
      tag: TAG,
      permission: (req) => CMD_PERM[command(req).toLowerCase()] ?? 'PAY_SAVINGSACCOUNTCHARGE',
      response: 'command',
      query: { command: { description: 'paycharge | waive | inactivate' } },
    }),
    async (req) => {
      const cmd = command(req).toLowerCase();
      if (!CMD_PERM[cmd]) throw unsupportedQuery('command', command(req));
      const b = body(req);
      if (cmd === 'paycharge') validate(b, PAY);
      if (cmd === 'inactivate') validate(b, INACTIVATE);
      return prisma.$transaction(async (db) => {
        const a = await acct(req)(db);
        const ch = await charge(db, a, pathId(req, 'savingsAccountChargeId'));
        if (cmd === 'paycharge') {
          await pay(db, a, ch, b, userId(req));
          return res(a, ch.id, { amount: b.amount });
        }
        if (cmd === 'waive') {
          await waive(db, a, ch, userId(req));
          return res(a, ch.id, { waived: true });
        }
        if (!RECURRING.includes(ch.charge_time_enum ?? -1))
          throw businessValidation(
            'validation.msg.savingsaccountcharge.charge.inactivation.allowed.only.for.recurring.charges',
            'Charge inactivation is allowed only for recurring charges',
            'id',
          );
        assertActive(a);
        const d = today();
        if (ch.charge_due_date && ch.charge_due_date < nextDueFrom(ch, d))
          throw businessValidation(
            'validation.msg.savingsaccountcharge.inactivation.of.charge.not.allowed.when.charge.is.due',
            'Inactivation is not allowed when the charge is due',
            'id',
          );
        await db.savingsAccountCharge.update({
          where: { id: ch.id },
          data: { is_active: false, inactivated_on_date: d },
        });
        return res(a, ch.id, { inactivationOnDate: b.inactivationOnDate });
      });
    },
  );
  route(
    app,
    op('DELETE', `${P}/{savingsAccountChargeId}`, {
      tag: TAG,
      permission: 'DELETE_SAVINGSACCOUNTCHARGE',
      response: 'command',
    }),
    async (req) =>
      prisma.$transaction(async (db) => {
        const a = await acct(req)(db);
        const ch = await charge(db, a, pathId(req, 'savingsAccountChargeId'));
        if (a.status_enum === AccountStatus.CLOSED)
          throw sv('delete.transaction.invalid.account.is.closed', 'Account is closed');
        if (a.status_enum === AccountStatus.ACTIVE || a.status_enum === AccountStatus.APPROVED)
          throw sv(
            'delete.transaction.invalid.account.is.active',
            'Charges cannot be deleted from an approved or active account',
          );
        await db.savingsAccountChargePaidBy.deleteMany({ where: { savings_account_charge_id: ch.id } });
        await db.savingsAccountCharge.delete({ where: { id: ch.id } });
        return res(a, ch.id);
      }),
  );
}
