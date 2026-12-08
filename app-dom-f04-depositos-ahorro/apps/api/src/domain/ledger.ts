/**
 * Libro de movimientos de la cuenta: alta y anulación de movimientos, saldos derivados, retenciones, cargos e
 * intereses. Reproduce las reglas observadas en SavingsAccount, SavingsAccountDomainServiceJpa y SavingsAccountCharge.
 */
import {
  AccountStatus,
  ChargeTime,
  SubStatus,
  TxType,
  addDays,
  addPeriod,
  depositMaturity,
  daysInMonth,
  iso,
  postingPeriods,
  today,
  txSign,
  type InterestConfig,
  type Movement,
} from '@f04/shared';
import type { SavingsAccount, SavingsAccountTransaction, SavingsAccountCharge } from '@prisma/client';
import type { Tx } from '../db';
import { ApiFailure, businessValidation, domainRule } from '../errors';
import { emit } from '../events';
import { fail, round2 } from './common';

const TX = 'savingsaccount.transaction';
const BALANCE_TYPES = new Set<number>([
  TxType.DEPOSIT,
  TxType.WITHDRAWAL,
  TxType.INTEREST_POSTING,
  TxType.WITHDRAWAL_FEE,
  TxType.ANNUAL_FEE,
  TxType.PAY_CHARGE,
  TxType.WITHHOLD_TAX,
]);
export const affectsBalance = (
  t: Pick<SavingsAccountTransaction, 'is_reversed' | 'is_reversal' | 'transaction_type_enum'>,
) => !t.is_reversed && !t.is_reversal && BALANCE_TYPES.has(t.transaction_type_enum ?? 0);
const order = (a: SavingsAccountTransaction, b: SavingsAccountTransaction) =>
  (a.transaction_date ?? '').localeCompare(b.transaction_date ?? '') || a.id - b.id;

export const interestConfig = (a: SavingsAccount): InterestConfig => ({
  nominalAnnualInterestRate: a.nominal_annual_interest_rate ?? 0,
  compoundingType: a.interest_compounding_period_enum ?? 1,
  postingType: a.interest_posting_period_enum ?? 4,
  calculationType: a.interest_calculation_type_enum ?? 1,
  daysInYear: a.interest_calculation_days_in_year_type_enum ?? 365,
  minBalanceForInterestCalculation: a.min_balance_for_interest_calculation,
  digits: a.currency_digits ?? 2,
});

export const movements = (txs: SavingsAccountTransaction[], includeInterest = false): Movement[] =>
  txs
    .filter(
      (t) => affectsBalance(t) && (includeInterest || t.transaction_type_enum !== TxType.INTEREST_POSTING),
    )
    .map((t) => ({ date: t.transaction_date!, amount: txSign(t.transaction_type_enum!) * (t.amount ?? 0) }));

/** Recalcula saldos acumulados y totales derivados (columnas *_derived de m_savings_account y m_savings_account_transaction). */
export async function recompute(db: Tx, accountId: number) {
  const a = (await db.savingsAccount.findUnique({ where: { id: accountId } }))!;
  const txs = (
    await db.savingsAccountTransaction.findMany({ where: { savings_account_id: accountId } })
  ).sort(order);
  let balance = 0;
  let cumulative = 0;
  const totals = { deposits: 0, withdrawals: 0, interest: 0, fees: 0, annual: 0, wfees: 0, tax: 0, hold: 0 };
  let minBalance = 0;
  for (const t of txs) {
    const amt = t.amount ?? 0;
    if (affectsBalance(t)) {
      balance = round2(balance + txSign(t.transaction_type_enum!) * amt, 6);
      cumulative = round2(cumulative + amt, 6);
      minBalance = Math.min(minBalance, balance);
      const k = t.transaction_type_enum;
      if (k === TxType.DEPOSIT) totals.deposits += amt;
      if (k === TxType.WITHDRAWAL) totals.withdrawals += amt;
      if (k === TxType.INTEREST_POSTING) totals.interest += amt;
      if (k === TxType.PAY_CHARGE) totals.fees += amt;
      if (k === TxType.ANNUAL_FEE) totals.annual += amt;
      if (k === TxType.WITHDRAWAL_FEE) totals.wfees += amt;
      if (k === TxType.WITHHOLD_TAX) totals.tax += amt;
    }
    if (!t.is_reversed && t.transaction_type_enum === TxType.AMOUNT_HOLD && !t.release_id_of_hold_amount)
      totals.hold += amt;
    if (t.running_balance_derived !== balance || t.cumulative_balance_derived !== cumulative)
      await db.savingsAccountTransaction.update({
        where: { id: t.id },
        data: { running_balance_derived: balance, cumulative_balance_derived: cumulative },
      });
  }
  const onHoldFunds = (
    await db.depositAccountOnHoldTransaction.findMany({
      where: { savings_account_id: accountId, is_reversed: false },
    })
  ).reduce((s, h) => s + (h.transaction_type_enum === 1 ? 1 : -1) * (h.amount ?? 0), 0);
  await db.savingsAccount.update({
    where: { id: accountId },
    data: {
      account_balance_derived: round2(balance, 6),
      total_deposits_derived: round2(totals.deposits, 6),
      total_withdrawals_derived: round2(totals.withdrawals, 6),
      total_interest_posted_derived: round2(totals.interest, 6),
      total_fees_charge_derived: round2(totals.fees, 6),
      total_annual_fees_derived: round2(totals.annual, 6),
      total_withdrawal_fees_derived: round2(totals.wfees, 6),
      total_withhold_tax_derived: round2(totals.tax, 6),
      total_savings_amount_on_hold: round2(totals.hold, 6),
      on_hold_funds_derived: round2(onHoldFunds, 6),
      last_modified_on_utc: new Date(),
    },
  });
  return { balance, minBalance, account: a };
}

export const availableBalance = (a: SavingsAccount) =>
  round2(
    (a.account_balance_derived ?? 0) - (a.total_savings_amount_on_hold ?? 0) - (a.on_hold_funds_derived ?? 0),
  );

export type NewTx = {
  type: number;
  date: string;
  amount: number;
  userId: number | null;
  externalId?: string | null;
  paymentDetailId?: number | null;
  reasonForBlock?: string | null;
  isManual?: boolean;
  isReversal?: boolean;
  originalTransactionId?: number | null;
};

export async function insertTx(db: Tx, a: SavingsAccount, t: NewTx) {
  return db.savingsAccountTransaction.create({
    data: {
      savings_account_id: a.id,
      office_id: 1,
      transaction_type_enum: t.type,
      transaction_date: t.date,
      submitted_on_date: today(),
      amount: round2(t.amount, a.currency_digits ?? 2),
      is_reversed: false,
      is_reversal: t.isReversal ?? false,
      original_transaction_id: t.originalTransactionId ?? null,
      is_manual: t.isManual ?? false,
      is_lien_transaction: false,
      is_force_transaction: false,
      is_loan_disbursement: false,
      payment_detail_id: t.paymentDetailId ?? null,
      reason_for_block: t.reasonForBlock ?? null,
      external_id: t.externalId ?? null,
      appuser_id: t.userId,
      created_date: new Date(),
      created_on_utc: new Date(),
      last_modified_on_utc: new Date(),
      transaction_time: new Date(),
    },
  });
}

const insufficient = (amount: number, balance: number) =>
  new ApiFailure(
    403,
    'validation.msg.domain.rule.violation',
    'Request was understood but caused a domain rule violation.',
    [
      {
        parameterName: 'id',
        userMessageGlobalisationCode: 'error.msg.savingsaccount.transaction.insufficient.account.balance',
        defaultUserMessage: `Insufficient account balance (saldo ${balance}, importe ${amount}).`,
      },
    ],
    'Errors contain reason for domain rule violation.',
  );

export function assertCanTransact(
  a: SavingsAccount,
  date: string,
  direction: 'credit' | 'debit',
  allowMatured = false,
) {
  if (a.status_enum !== AccountStatus.ACTIVE && !(allowMatured && a.status_enum === AccountStatus.MATURED))
    throw businessValidation(
      `validation.msg.${TX}.account.is.not.active`,
      'Transaction is not allowed. Account is not active.',
      'accountStatus',
    );
  if (a.sub_status_enum === SubStatus.BLOCK)
    throw domainRule(
      'error.msg.saving.account.blocked.transaction.not.allowed',
      `Any transaction to Savings account ${a.id} is not allowed, since the account is blocked`,
    );
  if (direction === 'credit' && a.sub_status_enum === SubStatus.BLOCK_CREDIT)
    throw domainRule(
      'error.msg.savings.account.credit.transaction.not.allowed',
      `Any Credit transaction to Savings account ${a.id} is not allowed, since the account is blocked`,
    );
  if (direction === 'debit' && a.sub_status_enum === SubStatus.BLOCK_DEBIT)
    throw domainRule(
      'error.msg.savings.account.debit.transaction.not.allowed',
      `Any debit transaction from Savings account ${a.id} is not allowed, since the account is blocked`,
    );
  if (date > today())
    throw fail(
      TX,
      'transactionDate',
      'cannot.be.a.future.date',
      'The transaction date cannot be in the future.',
    );
  if (a.activatedon_date && date < a.activatedon_date)
    throw fail(
      TX,
      'transactionDate',
      'cannot.be.before.activation.date',
      'The transaction date cannot be before the activation date.',
    );
}

/** Saldo tras el movimiento: no puede quedar negativo (sin descubierto), por debajo del mínimo exigido ni invadir importes retenidos. */
/** Comprueba sin escribir si el cargo cabe en el saldo disponible (mismas reglas que assertBalance). */
export function hasFunds(a: SavingsAccount, amount: number) {
  const floor = a.allow_overdraft ? -(a.overdraft_limit ?? 0) : 0;
  const after = (a.account_balance_derived ?? 0) - amount;
  if (a.enforce_min_required_balance && after < (a.min_required_balance ?? 0) - 1e-9) return false;
  return after - (a.total_savings_amount_on_hold ?? 0) - (a.on_hold_funds_derived ?? 0) >= floor - 1e-9;
}

export async function assertBalance(db: Tx, accountId: number, amount: number) {
  const { balance, minBalance } = await recompute(db, accountId);
  const a = (await db.savingsAccount.findUnique({ where: { id: accountId } }))!;
  const floor = a.allow_overdraft ? -(a.overdraft_limit ?? 0) : 0;
  if (minBalance < floor - 1e-9) throw insufficient(amount, balance);
  if (a.enforce_min_required_balance && balance < (a.min_required_balance ?? 0) - 1e-9)
    throw insufficient(amount, balance);
  if (balance - (a.total_savings_amount_on_hold ?? 0) - (a.on_hold_funds_derived ?? 0) < floor - 1e-9)
    throw insufficient(amount, balance);
}

export async function deposit(db: Tx, a: SavingsAccount, t: Omit<NewTx, 'type'>, event = true) {
  assertCanTransact(a, t.date, 'credit');
  const row = await insertTx(db, a, { ...t, type: TxType.DEPOSIT });
  await db.savingsAccount.update({ where: { id: a.id }, data: { last_interest_calculation_date: null } });
  await recompute(db, a.id);
  if (a.deposit_type_enum === 300) await allocateRecurringDeposits(db, a.id);
  if (event) await emit(db, 'SavingsDepositBusinessEvent', a.id, { transactionId: row.id, amount: t.amount });
  return row;
}

export async function withdraw(
  db: Tx,
  a: SavingsAccount,
  t: Omit<NewTx, 'type'>,
  opts: { applyFees?: boolean; event?: boolean; forceLimit?: number | null; allowMatured?: boolean } = {},
) {
  assertCanTransact(a, t.date, 'debit', opts.allowMatured);
  const row = await insertTx(db, a, { ...t, type: TxType.WITHDRAWAL });
  if (opts.applyFees !== false) {
    const fees = await db.savingsAccountCharge.findMany({
      where: {
        savings_account_id: a.id,
        charge_time_enum: ChargeTime.WITHDRAWAL_FEE,
        is_active: true,
        waived: false,
      },
    });
    for (const f of fees) {
      const fee =
        f.charge_calculation_enum === 2
          ? round2((t.amount * (f.calculation_percentage ?? 0)) / 100)
          : (f.amount ?? 0);
      if (fee <= 0) continue;
      const ft = await insertTx(db, a, {
        type: TxType.WITHDRAWAL_FEE,
        date: t.date,
        amount: fee,
        userId: t.userId,
      });
      await db.savingsAccountChargePaidBy.create({
        data: { savings_account_transaction_id: ft.id, savings_account_charge_id: f.id, amount: fee },
      });
      await db.savingsAccountCharge.update({
        where: { id: f.id },
        data: { amount_paid_derived: round2((f.amount_paid_derived ?? 0) + fee) },
      });
    }
  }
  if (opts.forceLimit !== undefined && opts.forceLimit !== null) {
    const { balance } = await recompute(db, a.id);
    if (balance < -opts.forceLimit - 1e-9) throw insufficient(t.amount, balance);
  } else await assertBalance(db, a.id, t.amount);
  if (opts.event !== false)
    await emit(
      db,
      opts.forceLimit !== undefined
        ? 'SavingsAccountForceWithdrawalBusinessEvent'
        : 'SavingsWithdrawalBusinessEvent',
      a.id,
      { transactionId: row.id, amount: t.amount },
    );
  return row;
}

/** Anula un movimiento (undo) o lo revierte creando el movimiento de reverso (reverse). */
export async function undoTx(
  db: Tx,
  a: SavingsAccount,
  t: SavingsAccountTransaction,
  mode: 'undo' | 'reverse',
  userId: number | null,
) {
  if (t.is_reversed)
    throw businessValidation(
      `validation.msg.${TX}.transaction.update.not.allowed`,
      `Savings account transaction with identifier ${t.id} is already reversed`,
      'id',
    );
  if (t.transaction_type_enum === TxType.AMOUNT_HOLD || t.transaction_type_enum === TxType.AMOUNT_RELEASE)
    throw businessValidation(
      `validation.msg.${TX}.transaction.update.not.allowed`,
      'Hold/release transactions are reverted with releaseAmount',
      'id',
    );
  if (a.status_enum !== AccountStatus.ACTIVE)
    throw businessValidation(
      `validation.msg.${TX}.account.is.not.active`,
      'Transaction is not allowed. Account is not active.',
      'accountStatus',
    );
  await db.savingsAccountTransaction.update({
    where: { id: t.id },
    data: { is_reversed: true, last_modified_on_utc: new Date(), last_modified_by: userId },
  });
  for (const link of await db.savingsAccountChargePaidBy.findMany({
    where: { savings_account_transaction_id: t.id },
  })) {
    const ch = await db.savingsAccountCharge.findUnique({ where: { id: link.savings_account_charge_id! } });
    if (ch)
      await db.savingsAccountCharge.update({
        where: { id: ch.id },
        data: {
          amount_paid_derived: round2((ch.amount_paid_derived ?? 0) - (link.amount ?? 0)),
          amount_outstanding_derived: round2((ch.amount_outstanding_derived ?? 0) + (link.amount ?? 0)),
          is_paid_derived: false,
        },
      });
  }
  let reversal: SavingsAccountTransaction | null = null;
  if (mode === 'reverse')
    reversal = await insertTx(db, a, {
      type: t.transaction_type_enum!,
      date: today(),
      amount: t.amount ?? 0,
      userId,
      isReversal: true,
      originalTransactionId: t.id,
    });
  await assertBalance(db, a.id, t.amount ?? 0);
  if (a.deposit_type_enum === 300) await allocateRecurringDeposits(db, a.id);
  return reversal ?? t;
}

/** Retención de importe (holdAmount) y liberación (releaseAmount). */
export async function holdAmount(db: Tx, a: SavingsAccount, t: Omit<NewTx, 'type'>) {
  if (a.status_enum !== AccountStatus.ACTIVE)
    throw fail(TX, 'status', 'not.in.active.state', 'Account is not active');
  const row = await insertTx(db, a, { ...t, type: TxType.AMOUNT_HOLD });
  await recompute(db, a.id);
  return row;
}
export async function releaseAmount(
  db: Tx,
  a: SavingsAccount,
  hold: SavingsAccountTransaction,
  userId: number | null,
) {
  if (hold.transaction_type_enum !== TxType.AMOUNT_HOLD || hold.release_id_of_hold_amount || hold.is_reversed)
    throw businessValidation(
      'validation.msg.amount.is.not.on.hold',
      `Transaction ${hold.id} amount is not on hold`,
      'id',
    );
  const row = await insertTx(db, a, {
    type: TxType.AMOUNT_RELEASE,
    date: today(),
    amount: hold.amount ?? 0,
    userId,
  });
  await db.savingsAccountTransaction.update({
    where: { id: hold.id },
    data: { release_id_of_hold_amount: row.id },
  });
  await recompute(db, a.id);
  return row;
}

// ------------------------------------------------------------------------------------------------- intereses
export const interestStart = (a: SavingsAccount) =>
  a.start_interest_calculation_date ?? a.activatedon_date ?? today();

/** Abono de intereses: periodos completos hasta `upTo` (o el parcial si `asOn`); sustituye abonos previos que ya no cuadren. */
export async function postInterest(
  db: Tx,
  accountId: number,
  upTo = today(),
  asOn = false,
  userId: number | null = null,
  event = true,
) {
  const a = (await db.savingsAccount.findUnique({ where: { id: accountId } }))!;
  const txs = await db.savingsAccountTransaction.findMany({ where: { savings_account_id: accountId } });
  const periods = postingPeriods(movements(txs), interestConfig(a), interestStart(a), upTo, asOn).filter(
    (p) => p.interest > 0,
  );
  const existing = txs.filter(
    (t) => t.transaction_type_enum === TxType.INTEREST_POSTING && !t.is_reversed && !t.is_reversal,
  );
  const keep = new Set<number>();
  let created = 0;
  for (const p of periods) {
    const same = existing.find(
      (t) =>
        t.transaction_date === p.postingDate &&
        Math.abs((t.amount ?? 0) - p.interest) < 0.005 &&
        !keep.has(t.id),
    );
    if (same) {
      keep.add(same.id);
      continue;
    }
    keep.add(
      (
        await insertTx(db, a, {
          type: TxType.INTEREST_POSTING,
          date: p.postingDate,
          amount: p.interest,
          userId,
        })
      ).id,
    );
    created++;
  }
  for (const t of existing)
    if (!keep.has(t.id) && (t.transaction_date ?? '') <= upTo)
      await db.savingsAccountTransaction.update({ where: { id: t.id }, data: { is_reversed: true } });
  const last = periods.at(-1)?.postingDate ?? a.interest_posted_till_date;
  await db.savingsAccount.update({
    where: { id: accountId },
    data: { interest_posted_till_date: last ?? null },
  });
  await recompute(db, accountId);
  if (event && created > 0)
    await emit(db, 'SavingsPostInterestBusinessEvent', accountId, { postings: created });
  return { created, periods };
}

/** calculateInterest: interés devengado hasta hoy (abonado + pendiente del periodo en curso), sin crear movimientos. */
export async function calculateInterest(db: Tx, accountId: number) {
  const a = (await db.savingsAccount.findUnique({ where: { id: accountId } }))!;
  const txs = await db.savingsAccountTransaction.findMany({ where: { savings_account_id: accountId } });
  const periods = postingPeriods(movements(txs), interestConfig(a), interestStart(a), today(), true);
  const earned = round2(periods.reduce((s, p) => s + p.interest, 0));
  await db.savingsAccount.update({
    where: { id: accountId },
    data: { total_interest_earned_derived: earned, last_interest_calculation_date: today() },
  });
  return earned;
}

// --------------------------------------------------------------------------------------- depósitos a plazo
export function maturityFor(
  a: SavingsAccount,
  principal: number,
  start: string,
  periods: number,
  freq: number,
) {
  const maturityDate = addPeriod(start, periods, freq);
  const r = depositMaturity([{ date: start, amount: principal }], interestConfig(a), start, maturityDate);
  return { maturityDate, maturityAmount: r.maturityAmount, interest: r.interest };
}

/** Plan de cuotas del depósito recurrente (m_mandatory_savings_schedule). */
export async function generateRecurringSchedule(db: Tx, accountId: number) {
  const a = (await db.savingsAccount.findUnique({ where: { id: accountId } }))!;
  const term = await db.depositAccountTermAndPreclosure.findFirst({
    where: { savings_account_id: accountId },
  });
  const rec = await db.depositAccountRecurringDetail.findFirst({ where: { savings_account_id: accountId } });
  if (!term || !rec) return;
  await db.mandatorySavingsSchedule.deleteMany({ where: { savings_account_id: accountId } });
  const first = term.expected_firstdepositon_date ?? a.activatedon_date ?? today();
  const freq = (await recurringFrequency(db, accountId)) ?? { every: 1, type: 2 };
  const end = addPeriod(
    a.activatedon_date ?? first,
    term.deposit_period ?? 0,
    term.deposit_period_frequency_enum ?? 2,
  );
  let due = first;
  let n = 1;
  let from = a.activatedon_date ?? first;
  while (due < end && n <= 600) {
    await db.mandatorySavingsSchedule.create({
      data: {
        savings_account_id: accountId,
        fromdate: from,
        duedate: due,
        installment: n,
        deposit_amount: rec.mandatory_recommended_deposit_amount,
        deposit_amount_completed_derived: 0,
        completed_derived: false,
        created_date: new Date(),
        created_on_utc: new Date(),
        last_modified_on_utc: new Date(),
      },
    });
    from = addDays(due, 1);
    due = addPeriod(first, n * freq.every, freq.type);
    n++;
  }
  await allocateRecurringDeposits(db, accountId);
}

/** Frecuencia de cuotas: calendario del depósito recurrente (adaptador ext_calendar; en el AS-IS m_calendar). */
export async function recurringFrequency(db: Tx, accountId: number) {
  const c = await db.extCalendar.findUnique({ where: { savings_account_id: accountId } });
  return c ? { every: c.repeat_every, type: c.frequency_type } : null;
}

export async function allocateRecurringDeposits(db: Tx, accountId: number) {
  const txs = (
    await db.savingsAccountTransaction.findMany({
      where: {
        savings_account_id: accountId,
        transaction_type_enum: TxType.DEPOSIT,
        is_reversed: false,
        is_reversal: false,
      },
    })
  ).sort(order);
  let pool = txs.reduce((s, t) => s + (t.amount ?? 0), 0);
  const items = (
    await db.mandatorySavingsSchedule.findMany({ where: { savings_account_id: accountId } })
  ).sort((x, y) => (x.installment ?? 0) - (y.installment ?? 0));
  const t0 = today();
  let overdue = 0;
  let overdueCount = 0;
  for (const it of items) {
    const due = it.deposit_amount ?? 0;
    const paid = Math.min(due, Math.max(0, pool));
    pool -= paid;
    const completed = paid >= due - 1e-9;
    if (!completed && (it.duedate ?? '') < t0) {
      overdue += due - paid;
      overdueCount++;
    }
    await db.mandatorySavingsSchedule.update({
      where: { id: it.id },
      data: {
        deposit_amount_completed_derived: round2(paid),
        completed_derived: completed,
        obligations_met_on_date: completed ? (txs.at(-1)?.transaction_date ?? null) : null,
      },
    });
  }
  await db.depositAccountRecurringDetail.updateMany({
    where: { savings_account_id: accountId },
    data: { total_overdue_amount: round2(overdue), no_of_overdue_installments: overdueCount },
  });
}

// ----------------------------------------------------------------------------------------------- cargos
export const annualDueDate = (month: number, day: number, from: string) => {
  const y = Number(from.slice(0, 4));
  let d = iso(y, month, Math.min(day, daysInMonth(y, month)));
  if (d < from) d = iso(y + 1, month, Math.min(day, daysInMonth(y + 1, month)));
  return d;
};

export async function payCharge(
  db: Tx,
  a: SavingsAccount,
  ch: SavingsAccountCharge,
  amount: number,
  date: string,
  userId: number | null,
) {
  const type = ch.charge_time_enum === ChargeTime.ANNUAL_FEE ? TxType.ANNUAL_FEE : TxType.PAY_CHARGE;
  const t = await insertTx(db, a, { type, date, amount, userId });
  await db.savingsAccountChargePaidBy.create({
    data: { savings_account_transaction_id: t.id, savings_account_charge_id: ch.id, amount },
  });
  const paid = round2((ch.amount_paid_derived ?? 0) + amount);
  const outstanding = round2((ch.amount ?? 0) - paid - (ch.amount_waived_derived ?? 0));
  const recurring =
    ch.charge_time_enum === ChargeTime.ANNUAL_FEE ||
    ch.charge_time_enum === ChargeTime.MONTHLY_FEE ||
    ch.charge_time_enum === ChargeTime.WEEKLY_FEE;
  const settled = outstanding <= 0.000001;
  await db.savingsAccountCharge.update({
    where: { id: ch.id },
    data:
      recurring && settled
        ? {
            amount_paid_derived: 0,
            amount_outstanding_derived: ch.amount,
            is_paid_derived: false,
            charge_due_date: nextRecurringDue(ch),
          }
        : {
            amount_paid_derived: paid,
            amount_outstanding_derived: Math.max(0, outstanding),
            is_paid_derived: settled,
          },
  });
  await assertBalance(db, a.id, amount);
  return t;
}

export const nextRecurringDue = (ch: SavingsAccountCharge) => {
  const due = ch.charge_due_date ?? today();
  if (ch.charge_time_enum === ChargeTime.ANNUAL_FEE) return addPeriod(due, 1, 3);
  if (ch.charge_time_enum === ChargeTime.WEEKLY_FEE) return addPeriod(due, ch.fee_interval ?? 1, 1);
  return addPeriod(due, ch.fee_interval ?? 1, 2);
};

/** Cargos de activación: se cobran automáticamente al activar la cuenta. */
export async function applyActivationCharges(db: Tx, a: SavingsAccount, date: string, userId: number | null) {
  const list = await db.savingsAccountCharge.findMany({
    where: {
      savings_account_id: a.id,
      charge_time_enum: ChargeTime.ACTIVATION,
      is_active: true,
      waived: false,
      is_paid_derived: false,
    },
  });
  for (const ch of list)
    await payCharge(db, a, ch, ch.amount_outstanding_derived ?? ch.amount ?? 0, date, userId);
}
