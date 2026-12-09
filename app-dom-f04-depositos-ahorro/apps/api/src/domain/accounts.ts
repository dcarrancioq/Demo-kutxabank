/**
 * Ciclo de vida común de cuentas de ahorro y depósito (SavingsAccount, FixedDepositAccount, RecurringDepositAccount):
 * alta, modificación, aprobación, deshacer aprobación, rechazo, desistimiento, activación, cierre y borrado.
 */
import { AccountStatus, ChargeTime, addPeriod, chartRate, iso, daysInMonth, today } from '@f04/shared';
import type { ExtCharge, SavingsAccount } from '@prisma/client';
import type { Tx } from '../db';
import { businessValidation, dataIntegrity, domainRule, notFound, validationErrors } from '../errors';
import { emit } from '../events';
import {
  KIND_RESOURCE,
  KIND_TYPE,
  accountNo,
  date,
  fail,
  has,
  int,
  loadClient,
  loadGroup,
  loadProduct,
  loadStaff,
  monthDay,
  notFuture,
  num,
  str,
  type Body,
  type Kind,
} from './common';
import {
  ACCOUNT_FIELDS,
  ACCOUNT_RECURRING_FIELDS,
  ACCOUNT_TERM_FIELDS,
  SAVINGS_ACCOUNT_FIELDS,
  assign,
  inherit,
} from './fields';
import {
  annualDueDate,
  applyActivationCharges,
  deposit,
  generateRecurringSchedule,
  insertTx,
  maturityFor,
  postInterest,
  recompute,
  withdraw,
} from './ledger';

export const transition = (kind: Kind, action: string, code: string, message: string, param = 'id') =>
  businessValidation(`validation.msg.${KIND_RESOURCE[kind]}.${action}.${code}`, message, param);
const isSavings = (k: Kind) => k === 'savings';

export const accountFields = (kind: Kind) => (isSavings(kind) ? SAVINGS_ACCOUNT_FIELDS : ACCOUNT_FIELDS);

/** Cargos de cuenta: SavingsAccount.addCharge y SavingsAccountChargeAssembler. */
export async function createAccountCharge(db: Tx, a: SavingsAccount, def: ExtCharge, b: Body) {
  const res = 'savingsaccountcharge';
  if (a.status_enum === AccountStatus.CLOSED)
    throw fail(
      res,
      'id',
      'transaction.invalid.account.is.closed',
      'Charge cannot be added to a closed account',
    );
  if (def.charge_time_enum === ChargeTime.ACTIVATION && a.status_enum === AccountStatus.ACTIVE)
    throw fail(
      res,
      'chargeTimeType',
      'not.valid.account.status.cannot.add.activation.time.charge',
      'Activation time charge cannot be added to an active account',
    );
  if (
    def.charge_time_enum === ChargeTime.ANNUAL_FEE &&
    (await db.savingsAccountCharge.count({
      where: { savings_account_id: a.id, charge_time_enum: ChargeTime.ANNUAL_FEE, is_active: true },
    }))
  )
    throw fail(
      res,
      'chargeTimeType',
      'multiple.annual.fee.per.account.not.supported',
      'Multiple annual fee per account is not supported',
    );
  const pct = def.charge_calculation_enum === 2;
  const amount = num(b, 'amount') ?? def.amount ?? 0;
  let due: string | null = null;
  let fee = { month: def.fee_on_month, day: def.fee_on_day };
  const md = monthDay(b, 'feeOnMonthDay');
  if (md) fee = { month: md.month, day: md.day };
  const from = a.activatedon_date ?? a.submittedon_date ?? today();
  if (def.charge_time_enum === ChargeTime.SPECIFIED_DUE_DATE) {
    due = date(b, 'dueDate', res);
    if (!due)
      throw validationErrors([
        {
          parameterName: 'dueDate',
          userMessageGlobalisationCode: `validation.msg.${res}.dueDate.cannot.be.blank`,
          defaultUserMessage: 'The parameter `dueDate` is mandatory.',
        },
      ]);
    if (a.status_enum === AccountStatus.ACTIVE && a.activatedon_date && due < a.activatedon_date)
      throw fail(
        res,
        'dueDate',
        'before.activationDate',
        'Charge due date cannot be before the account activation date',
      );
  }
  if (def.charge_time_enum === ChargeTime.ANNUAL_FEE && fee.month && fee.day)
    due = annualDueDate(fee.month, fee.day, from);
  if (def.charge_time_enum === ChargeTime.MONTHLY_FEE && fee.day) {
    // SavingsAccountCharge.getNextDueDateFrom(activationDate): mes de cobro en el año de activación y avance por intervalos.
    const y = Number(from.slice(0, 4));
    const m = fee.month ?? Number(from.slice(5, 7));
    const step = int(b, 'feeInterval') ?? def.fee_interval ?? 1;
    due = iso(y, m, Math.min(fee.day, daysInMonth(y, m)));
    for (let g = 0; due < from && g < 1000; g++) due = addPeriod(due, step, 2);
  }
  const interval = int(b, 'feeInterval') ?? def.fee_interval;
  return db.savingsAccountCharge.create({
    data: {
      savings_account_id: a.id,
      charge_id: def.id,
      is_penalty: def.is_penalty,
      charge_time_enum: def.charge_time_enum,
      charge_due_date: due,
      fee_on_month: fee.month,
      fee_on_day: fee.day,
      fee_interval: interval,
      charge_calculation_enum: def.charge_calculation_enum,
      calculation_percentage: pct ? amount : null,
      calculation_on_amount: null,
      amount: pct ? 0 : amount,
      amount_paid_derived: 0,
      amount_waived_derived: 0,
      amount_writtenoff_derived: 0,
      amount_outstanding_derived: pct ? 0 : amount,
      is_paid_derived: false,
      waived: false,
      is_active: true,
      created_on_utc: new Date(),
      last_modified_on_utc: new Date(),
    },
  });
}

export async function loadChargeDef(db: Tx, id: number | null) {
  const def = id && id > 0 ? await db.extCharge.findUnique({ where: { id } }) : null;
  if (!def) throw notFound('error.msg.charge.id.invalid', `Charge with identifier ${id} does not exist`);
  return def;
}

async function copyChart(db: Tx, accountId: number, productId: number) {
  const link = await db.depositProductInterestRateChart.findFirst({
    where: { deposit_product_id: productId },
  });
  if (!link) return [];
  const chart = await db.extInterestRateChart.findUnique({ where: { id: link.interest_rate_chart_id } });
  const slabs = await db.extInterestRateSlab.findMany({
    where: { interest_rate_chart_id: link.interest_rate_chart_id },
  });
  await db.savingsAccountInterestRateSlab.deleteMany({
    where: {
      savings_account_interest_rate_chart_id: {
        in: (
          await db.savingsAccountInterestRateChart.findMany({ where: { savings_account_id: accountId } })
        ).map((c) => c.id),
      },
    },
  });
  await db.savingsAccountInterestRateChart.deleteMany({ where: { savings_account_id: accountId } });
  if (!chart) return [];
  const ac = await db.savingsAccountInterestRateChart.create({
    data: {
      savings_account_id: accountId,
      name: chart.name,
      description: chart.description,
      from_date: chart.from_date,
      end_date: chart.end_date,
      is_primary_grouping_by_amount: chart.is_primary_grouping_by_amount,
    },
  });
  for (const s of slabs)
    await db.savingsAccountInterestRateSlab.create({
      data: {
        savings_account_interest_rate_chart_id: ac.id,
        description: s.description,
        period_type_enum: s.period_type_enum,
        from_period: s.from_period,
        to_period: s.to_period,
        amount_range_from: s.amount_range_from,
        amount_range_to: s.amount_range_to,
        annual_interest_rate: s.annual_interest_rate,
        currency_code: s.currency_code,
      },
    });
  return slabs;
}

const toMonths = (v: number, type: number | null) =>
  type === 3 ? v * 12 : type === 1 ? v / 4.345 : type === 0 ? v / 30 : v;

/** Tipo aplicable y reglas de plazo del depósito (FixedDepositAccount/RecurringDepositAccount.validateDomainRules). */
export async function refreshDepositTerms(db: Tx, kind: Kind, accountId: number) {
  const a = (await db.savingsAccount.findUnique({ where: { id: accountId } }))!;
  const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: accountId } });
  if (!t) return;
  const res = KIND_RESOURCE[kind];
  const period = toMonths(t.deposit_period ?? 0, t.deposit_period_frequency_enum ?? 2);
  if (t.min_deposit_term && period < toMonths(t.min_deposit_term, t.min_deposit_term_type_enum) - 1e-9)
    throw fail(
      res,
      'depositPeriod',
      'deposit.period.not.between.min.and.max.deposit.term',
      'Deposit period is not between min and max deposit term',
    );
  if (t.max_deposit_term && period > toMonths(t.max_deposit_term, t.max_deposit_term_type_enum) + 1e-9)
    throw fail(
      res,
      'depositPeriod',
      'deposit.period.not.between.min.and.max.deposit.term',
      'Deposit period is not between min and max deposit term',
    );
  if (
    t.in_multiples_of_deposit_term &&
    t.min_deposit_term &&
    (period - toMonths(t.min_deposit_term, t.min_deposit_term_type_enum)) %
      toMonths(t.in_multiples_of_deposit_term, t.in_multiples_of_deposit_term_type_enum) !==
      0
  )
    throw fail(
      res,
      'depositPeriod',
      'not.multiple.of.inMultiplesOfDepositTerm',
      'Deposit period is not a multiple of in multiples of deposit term',
    );
  const slabs = await db.savingsAccountInterestRateSlab.findMany({
    where: {
      savings_account_interest_rate_chart_id: {
        in: (
          await db.savingsAccountInterestRateChart.findMany({ where: { savings_account_id: accountId } })
        ).map((c) => c.id),
      },
    },
  });
  const principal =
    kind === 'fixed'
      ? (t.deposit_amount ?? 0)
      : ((await db.depositAccountRecurringDetail.findFirst({ where: { savings_account_id: accountId } }))
          ?.mandatory_recommended_deposit_amount ?? 0);
  let rate = a.nominal_annual_interest_rate;
  if (!t.is_rate_chart_overridden && slabs.length)
    rate =
      chartRate(
        slabs.map((s) => ({
          periodType: s.period_type_enum,
          fromPeriod: s.from_period,
          toPeriod: s.to_period,
          amountRangeFrom: s.amount_range_from,
          amountRangeTo: s.amount_range_to,
          annualInterestRate: s.annual_interest_rate ?? 0,
        })),
        period,
        principal,
      ) ?? rate;
  if (rate === null || rate === undefined)
    throw fail(
      res,
      'nominalAnnualInterestRate',
      'interest.chart.or.nominal.interest.rate.required',
      'Interest chart or nominal interest rate is required',
    );
  await db.savingsAccount.update({ where: { id: accountId }, data: { nominal_annual_interest_rate: rate } });
  const start = a.activatedon_date ?? a.approvedon_date ?? a.submittedon_date ?? today();
  if (kind === 'fixed') {
    const m = maturityFor(
      { ...a, nominal_annual_interest_rate: rate },
      principal,
      start,
      t.deposit_period ?? 0,
      t.deposit_period_frequency_enum ?? 2,
    );
    await db.depositAccountTermAndPreclosure.update({
      where: { id: t.id },
      data: { maturity_amount: m.maturityAmount, maturity_date: m.maturityDate },
    });
  } else {
    const maturityDate = addPeriod(start, t.deposit_period ?? 0, t.deposit_period_frequency_enum ?? 2);
    await db.depositAccountTermAndPreclosure.update({
      where: { id: t.id },
      data: { maturity_date: maturityDate },
    });
  }
}

/** Alta de solicitud (submitApplication) para los tres tipos de cuenta. */
export async function submitAccount(
  db: Tx,
  kind: Kind,
  b: Body,
  userId: number | null,
  extra: { gsimId?: number } = {},
) {
  const res = KIND_RESOURCE[kind];
  const product = await loadProduct(db, int(b, 'productId') ?? 0, kind);
  const clientId = int(b, 'clientId');
  const groupId = int(b, 'groupId');
  if (!clientId && !groupId)
    throw validationErrors([
      {
        parameterName: 'clientId',
        userMessageGlobalisationCode: `validation.msg.${res}.clientId.cannot.be.blank`,
        defaultUserMessage: 'The parameter `clientId` is mandatory.',
      },
    ]);
  const client = clientId ? await loadClient(db, clientId) : null;
  const group = groupId ? await loadGroup(db, groupId) : null;
  if (client && client.status_enum !== 300)
    throw domainRule(
      'error.msg.client.not.active.exception',
      `Client with identifier ${client.id} is not active`,
    );
  if (group && group.status_enum !== 300)
    throw domainRule(
      'error.msg.group.not.active.exception',
      `Group with identifier ${group.id} is not active`,
    );
  const submitted = date(b, 'submittedOnDate', res)!;
  notFuture(submitted, res, 'submittedOnDate');
  if (client?.activation_date && submitted < client.activation_date)
    throw fail(
      res,
      'submittedOnDate',
      'cannot.be.before.client.activation.date',
      'Submitted on date cannot be before the client activation date',
    );
  if (has(b, 'fieldOfficerId') && b.fieldOfficerId !== null) await loadStaff(db, int(b, 'fieldOfficerId')!);
  const externalId = str(b, 'externalId');
  if (externalId && (await db.savingsAccount.findFirst({ where: { external_id: externalId } })))
    throw dataIntegrity(
      'error.msg.savingsaccount.duplicate.externalId',
      `Savings account with externalId ${externalId} already exists`,
      'externalId',
    );
  const fields = accountFields(kind);
  const data = {
    ...inherit(product as unknown as Record<string, unknown>, fields),
    ...assign(b, fields).data,
  };
  const a = await db.savingsAccount.create({
    data: {
      ...(data as object),
      account_no: str(b, 'accountNo') ?? `TMP-${Date.now()}-${Math.random()}`,
      client_id: clientId,
      group_id: groupId,
      gsim_id: extra.gsimId ?? null,
      product_id: product.id,
      status_enum: AccountStatus.SUBMITTED,
      sub_status_enum: 0,
      account_type_enum: client && group ? 3 : group ? 2 : 1,
      deposit_type_enum: KIND_TYPE[kind],
      submittedon_date: submitted,
      submittedon_userid: userId,
      currency_code: product.currency_code,
      currency_digits: product.currency_digits,
      currency_multiplesof: product.currency_multiplesof,
      total_deposits_derived: 0,
      total_withdrawals_derived: 0,
      account_balance_derived: 0,
      version: 1,
      created_by: userId,
      created_on_utc: new Date(),
      last_modified_on_utc: new Date(),
    } as never,
  });
  if (!has(b, 'accountNo'))
    await db.savingsAccount.update({ where: { id: a.id }, data: { account_no: accountNo(a.id) } });
  // Cargos: los indicados en la solicitud o, si no se indican, los del producto.
  const bodyCharges = Array.isArray(b.charges) ? (b.charges as Body[]) : null;
  const list =
    bodyCharges ??
    (await db.savingsProductCharge.findMany({ where: { savings_product_id: product.id } })).map((c) => ({
      chargeId: c.charge_id,
    }));
  for (const c of list)
    await createAccountCharge(db, a, await loadChargeDef(db, int(c, 'chargeId')), {
      ...c,
      dateFormat: b.dateFormat,
      locale: b.locale,
      monthDayFormat: b.monthDayFormat,
    });
  if (!isSavings(kind)) {
    const pt = await db.depositProductTermAndPreclosure.findFirst({
      where: { savings_product_id: product.id },
    });
    const inheritTerm = pt
      ? { ...inherit(pt as unknown as Record<string, unknown>, ACCOUNT_TERM_FIELDS) }
      : {};
    delete (inheritTerm as Record<string, unknown>).deposit_amount;
    const term = assign(b, ACCOUNT_TERM_FIELDS).data;
    await db.depositAccountTermAndPreclosure.create({
      data: {
        pre_closure_penal_applicable: false,
        ...inheritTerm,
        ...term,
        is_rate_chart_overridden: false,
        expected_firstdepositon_date: date(b, 'expectedFirstDepositOnDate', res),
        savings_account_id: a.id,
      } as never,
    });
    if (kind === 'recurring') {
      const pr = await db.depositProductRecurringDetail.findFirst({
        where: { savings_product_id: product.id },
      });
      const rec = {
        is_mandatory: pr?.is_mandatory ?? false,
        allow_withdrawal: pr?.allow_withdrawal ?? false,
        adjust_advance_towards_future_payments: pr?.adjust_advance_towards_future_payments ?? false,
        ...assign(b, ACCOUNT_RECURRING_FIELDS).data,
      };
      await db.depositAccountRecurringDetail.create({
        data: {
          ...rec,
          total_overdue_amount: 0,
          no_of_overdue_installments: 0,
          savings_account_id: a.id,
        } as never,
      });
      await db.extCalendar.create({
        data: {
          savings_account_id: a.id,
          start_date: date(b, 'expectedFirstDepositOnDate', res) ?? submitted,
          frequency_type: int(b, 'recurringFrequencyType') ?? 2,
          repeat_every: int(b, 'recurringFrequency') ?? 1,
        },
      });
    }
    await copyChart(db, a.id, product.id);
    await refreshDepositTerms(db, kind, a.id);
  }
  if (kind === 'savings') await emit(db, 'SavingsCreateBusinessEvent', a.id);
  if (kind === 'fixed') await emit(db, 'FixedDepositAccountCreateBusinessEvent', a.id);
  if (kind === 'recurring') await emit(db, 'RecurringDepositAccountCreateBusinessEvent', a.id);
  return (await db.savingsAccount.findUnique({ where: { id: a.id } }))!;
}

/** Modificación de solicitud: solo en estado pendiente de aprobación (SavingsAccount.modifyApplication). */
export async function modifyAccount(db: Tx, kind: Kind, a: SavingsAccount, b: Body) {
  if (a.status_enum !== AccountStatus.SUBMITTED)
    throw transition(
      kind,
      'modify',
      'not.in.submittedandpendingapproval.state',
      'Application can only be modified when in submitted and pending approval state',
    );
  const res = KIND_RESOURCE[kind];
  const changes: Record<string, unknown> = {};
  const fields = accountFields(kind);
  const main = assign(b, fields, a as unknown as Record<string, unknown>);
  const extra: Record<string, unknown> = {};
  if (has(b, 'submittedOnDate')) {
    const d = date(b, 'submittedOnDate', res)!;
    notFuture(d, res, 'submittedOnDate');
    extra.submittedon_date = d;
    changes.submittedOnDate = b.submittedOnDate;
  }
  if (has(b, 'fieldOfficerId') && b.fieldOfficerId !== null) await loadStaff(db, int(b, 'fieldOfficerId')!);
  if (has(b, 'productId') && int(b, 'productId') !== a.product_id) {
    const p = await loadProduct(db, int(b, 'productId')!, kind);
    extra.product_id = p.id;
    changes.productId = p.id;
  }
  await db.savingsAccount.update({ where: { id: a.id }, data: { ...main.data, ...extra } as never });
  Object.assign(changes, main.changes);
  if (!isSavings(kind)) {
    const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
    const term = assign(b, ACCOUNT_TERM_FIELDS, (t ?? {}) as Record<string, unknown>);
    if (has(b, 'expectedFirstDepositOnDate'))
      term.data.expected_firstdepositon_date = date(b, 'expectedFirstDepositOnDate', res);
    if (t) await db.depositAccountTermAndPreclosure.update({ where: { id: t.id }, data: term.data as never });
    Object.assign(changes, term.changes);
    if (kind === 'recurring') {
      const r = await db.depositAccountRecurringDetail.findFirst({ where: { savings_account_id: a.id } });
      const rec = assign(b, ACCOUNT_RECURRING_FIELDS, (r ?? {}) as Record<string, unknown>);
      if (r) await db.depositAccountRecurringDetail.update({ where: { id: r.id }, data: rec.data as never });
      Object.assign(changes, rec.changes);
      if (has(b, 'recurringFrequency') || has(b, 'recurringFrequencyType'))
        await db.extCalendar.updateMany({
          where: { savings_account_id: a.id },
          data: {
            ...(has(b, 'recurringFrequency') ? { repeat_every: int(b, 'recurringFrequency')! } : {}),
            ...(has(b, 'recurringFrequencyType')
              ? { frequency_type: int(b, 'recurringFrequencyType')! }
              : {}),
          },
        });
    }
    if (extra.product_id) await copyChart(db, a.id, extra.product_id as number);
    await refreshDepositTerms(db, kind, a.id);
  }
  return changes;
}

export async function approve(db: Tx, kind: Kind, a: SavingsAccount, b: Body, userId: number | null) {
  if (a.status_enum !== AccountStatus.SUBMITTED)
    throw transition(
      kind,
      'approval',
      'not.in.submittedandpendingapproval.state',
      'Approval is only allowed in submitted and pending approval state',
    );
  const res = `${KIND_RESOURCE[kind]}.approval`;
  const d = date(b, 'approvedOnDate', res)!;
  notFuture(d, res, 'approvedOnDate');
  if (a.submittedon_date && d < a.submittedon_date)
    throw fail(
      res,
      'approvedOnDate',
      'cannot.be.before.submittal.date',
      'Approval date cannot be before the submittal date',
    );
  await db.savingsAccount.update({
    where: { id: a.id },
    data: { status_enum: AccountStatus.APPROVED, approvedon_date: d, approvedon_userid: userId },
  });
  if (!isSavings(kind)) await refreshDepositTerms(db, kind, a.id);
  if (isSavings(kind)) await emit(db, 'SavingsApproveBusinessEvent', a.id);
  return {
    status: AccountStatus.APPROVED,
    approvedOnDate: b.approvedOnDate,
    locale: b.locale,
    dateFormat: b.dateFormat,
  };
}

export async function undoApproval(db: Tx, kind: Kind, a: SavingsAccount) {
  if (a.status_enum !== AccountStatus.APPROVED)
    throw transition(
      kind,
      'undo.approval',
      'not.in.approved.state',
      'Undo approval is only allowed in approved state',
    );
  await db.savingsAccount.update({
    where: { id: a.id },
    data: { status_enum: AccountStatus.SUBMITTED, approvedon_date: null, approvedon_userid: null },
  });
  return { status: AccountStatus.SUBMITTED, approvedOnDate: null };
}

async function terminal(
  db: Tx,
  kind: Kind,
  a: SavingsAccount,
  b: Body,
  userId: number | null,
  action: 'reject' | 'withdrawnByApplicant',
) {
  if (a.status_enum !== AccountStatus.SUBMITTED)
    throw transition(
      kind,
      action,
      'not.in.submittedandpendingapproval.state',
      `${action} is only allowed in submitted and pending approval state`,
    );
  const param = action === 'reject' ? 'rejectedOnDate' : 'withdrawnOnDate';
  const res = `${KIND_RESOURCE[kind]}.${action}`;
  const d = date(b, param, res)!;
  notFuture(d, res, param);
  if (a.submittedon_date && d < a.submittedon_date)
    throw fail(res, param, 'cannot.be.before.submittal.date', `${param} cannot be before the submittal date`);
  const status = action === 'reject' ? AccountStatus.REJECTED : AccountStatus.WITHDRAWN;
  await db.savingsAccount.update({
    where: { id: a.id },
    data:
      action === 'reject'
        ? { status_enum: status, rejectedon_date: d, rejectedon_userid: userId, closedon_date: d }
        : { status_enum: status, withdrawnon_date: d, withdrawnon_userid: userId, closedon_date: d },
  });
  if (action === 'reject' && isSavings(kind)) await emit(db, 'SavingsRejectBusinessEvent', a.id);
  return { status, [param]: b[param], locale: b.locale, dateFormat: b.dateFormat };
}
export const reject = (db: Tx, kind: Kind, a: SavingsAccount, b: Body, userId: number | null) =>
  terminal(db, kind, a, b, userId, 'reject');
export const withdrawnByApplicant = (db: Tx, kind: Kind, a: SavingsAccount, b: Body, userId: number | null) =>
  terminal(db, kind, a, b, userId, 'withdrawnByApplicant');

export async function activate(db: Tx, kind: Kind, a: SavingsAccount, b: Body, userId: number | null) {
  if (a.status_enum !== AccountStatus.APPROVED)
    throw transition(
      kind,
      'activate',
      'not.in.approved.state',
      'Activation is only allowed in approved state',
    );
  const res = `${KIND_RESOURCE[kind]}.activate`;
  const d = date(b, 'activatedOnDate', res)!;
  notFuture(d, res, 'activatedOnDate');
  if (a.approvedon_date && d < a.approvedon_date)
    throw fail(
      res,
      'activatedOnDate',
      'cannot.be.before.approval.date',
      'Activation date cannot be before the approval date',
    );
  const client = a.client_id ? await db.extClient.findUnique({ where: { id: a.client_id } }) : null;
  if (client?.activation_date && d < client.activation_date)
    throw fail(
      res,
      'activatedOnDate',
      'cannot.be.before.client.activation.date',
      'Activation date cannot be before the client activation date',
    );
  if (kind === 'recurring') {
    const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
    if (t?.expected_firstdepositon_date && d > t.expected_firstdepositon_date)
      throw businessValidation(
        'validation.msg.recurringdepositaccount.cannot.be.before.expected.first.deposit.date',
        'Activation date cannot be after the expected first deposit date',
        'activatedOnDate',
      );
  }
  const lockedUntil = a.lockin_period_frequency
    ? addPeriod(d, a.lockin_period_frequency, a.lockin_period_frequency_enum ?? 0)
    : null;
  await db.savingsAccount.update({
    where: { id: a.id },
    data: {
      status_enum: AccountStatus.ACTIVE,
      activatedon_date: d,
      activatedon_userid: userId,
      start_interest_calculation_date: d,
      lockedin_until_date_derived: lockedUntil,
    },
  });
  const fresh = (await db.savingsAccount.findUnique({ where: { id: a.id } }))!;
  // SavingsAccountWritePlatformServiceJpaRepositoryImpl.processPostActiveActions: depósito de apertura y luego cargos de activación.
  if (kind === 'savings' && (fresh.min_required_opening_balance ?? 0) > 0)
    await deposit(db, fresh, { date: d, amount: fresh.min_required_opening_balance!, userId });
  if (kind === 'fixed') {
    const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
    await deposit(db, fresh, { date: d, amount: t?.deposit_amount ?? 0, userId });
  }
  await applyActivationCharges(db, (await db.savingsAccount.findUnique({ where: { id: a.id } }))!, d, userId);
  if (kind === 'fixed') await refreshDepositTerms(db, kind, a.id);
  if (kind === 'recurring') {
    await refreshDepositTerms(db, kind, a.id);
    await generateRecurringSchedule(db, a.id);
  }
  if (isSavings(kind)) await emit(db, 'SavingsActivateBusinessEvent', a.id);
  return {
    status: AccountStatus.ACTIVE,
    activatedOnDate: b.activatedOnDate,
    locale: b.locale,
    dateFormat: b.dateFormat,
  };
}

/** Cierre de cuenta de ahorro (SavingsAccount.close): abona intereses a la fecha, retira el saldo si se pide y exige saldo cero. */
export async function closeSavings(
  db: Tx,
  a: SavingsAccount,
  b: Body,
  userId: number | null,
  paymentDetailId: number | null,
) {
  if (a.status_enum !== AccountStatus.ACTIVE)
    throw transition('savings', 'close', 'not.in.active.state', 'Account is not active');
  const res = 'savingsaccount.close';
  const d = date(b, 'closedOnDate', res)!;
  notFuture(d, res, 'closedOnDate');
  if (a.activatedon_date && d < a.activatedon_date)
    throw fail(
      res,
      'closedOnDate',
      'must.be.after.activation.date',
      'Closing date must be after the activation date',
    );
  if (a.lockedin_until_date_derived && d < a.lockedin_until_date_derived)
    throw fail(
      res,
      'closedOnDate',
      'cannot.be.before.lockin.date',
      'Account cannot be closed during the lock-in period',
    );
  const last = await db.savingsAccountTransaction.findFirst({
    where: { savings_account_id: a.id, is_reversed: false },
    orderBy: { transaction_date: 'desc' },
  });
  if (last?.transaction_date && d < last.transaction_date)
    throw fail(
      res,
      'closedOnDate',
      'must.be.after.last.transaction.date',
      'Closing date must be after the last transaction date',
    );
  await postInterest(db, a.id, d, true, userId);
  const cur = (await db.savingsAccount.findUnique({ where: { id: a.id } }))!;
  if (b.withdrawBalance === true || b.withdrawBalance === 'true') {
    const bal = cur.account_balance_derived ?? 0;
    if (bal > 0)
      await withdraw(db, cur, { date: d, amount: bal, userId, paymentDetailId }, { applyFees: false });
  }
  const { balance } = await recompute(db, a.id);
  if (Math.abs(balance) > 0.000001)
    throw transition(
      'savings',
      'close',
      'results.in.balance.not.zero',
      'Closing the account results in balance not zero',
    );
  await db.savingsAccount.update({
    where: { id: a.id },
    data: {
      status_enum: AccountStatus.CLOSED,
      closedon_date: d,
      closedon_userid: userId,
      sub_status_enum: 0,
    },
  });
  await emit(db, 'SavingsCloseBusinessEvent', a.id);
  return {
    status: AccountStatus.CLOSED,
    closedOnDate: b.closedOnDate,
    locale: b.locale,
    dateFormat: b.dateFormat,
  };
}

export async function deleteAccount(db: Tx, kind: Kind, a: SavingsAccount) {
  if (
    a.status_enum !== AccountStatus.SUBMITTED &&
    a.status_enum !== AccountStatus.WITHDRAWN &&
    a.status_enum !== AccountStatus.REJECTED
  )
    throw transition(
      kind,
      'delete',
      'not.in.submittedandpendingapproval.state',
      'Only applications in submitted and pending approval state can be deleted',
    );
  if (a.status_enum !== AccountStatus.SUBMITTED)
    throw transition(
      kind,
      'delete',
      'not.in.submittedandpendingapproval.state',
      'Only applications in submitted and pending approval state can be deleted',
    );
  const charges = await db.savingsAccountCharge.findMany({ where: { savings_account_id: a.id } });
  await db.savingsAccountChargePaidBy.deleteMany({
    where: { savings_account_charge_id: { in: charges.map((c) => c.id) } },
  });
  await db.savingsAccountCharge.deleteMany({ where: { savings_account_id: a.id } });
  await db.savingsAccountTransaction.deleteMany({ where: { savings_account_id: a.id } });
  const charts = await db.savingsAccountInterestRateChart.findMany({ where: { savings_account_id: a.id } });
  await db.savingsAccountInterestRateSlab.deleteMany({
    where: { savings_account_interest_rate_chart_id: { in: charts.map((c) => c.id) } },
  });
  await db.savingsAccountInterestRateChart.deleteMany({ where: { savings_account_id: a.id } });
  await db.depositAccountTermAndPreclosure.deleteMany({ where: { savings_account_id: a.id } });
  await db.depositAccountRecurringDetail.deleteMany({ where: { savings_account_id: a.id } });
  await db.mandatorySavingsSchedule.deleteMany({ where: { savings_account_id: a.id } });
  await db.savingsOfficerAssignmentHistory.deleteMany({ where: { account_id: a.id } });
  await db.extCalendar.deleteMany({ where: { savings_account_id: a.id } });
  await db.extNote.deleteMany({ where: { savings_account_id: a.id } });
  await db.savingsAccount.delete({ where: { id: a.id } });
}

/** Asignación y desasignación de gestor (m_savings_officer_assignment_history). */
export async function assignOfficer(db: Tx, a: SavingsAccount, b: Body) {
  const res = 'savingsaccount';
  const staff = await loadStaff(db, int(b, 'toSavingsOfficerId') ?? 0);
  const d = date(b, 'assignmentDate', res)!;
  notFuture(d, res, 'assignmentDate');
  if (a.submittedon_date && d < a.submittedon_date)
    throw fail(
      res,
      'assignmentDate',
      'cannot.be.before.savings.submitted.date',
      'Assignment date cannot be before the submitted date',
    );
  if (a.field_officer_id === staff.id)
    throw fail(res, 'toSavingsOfficerId', 'already.assigned', 'Savings officer is already assigned');
  await db.savingsOfficerAssignmentHistory.updateMany({
    where: { account_id: a.id, end_date: null },
    data: { end_date: d },
  });
  await db.savingsOfficerAssignmentHistory.create({
    data: {
      account_id: a.id,
      savings_officer_id: staff.id,
      start_date: d,
      created_date: new Date(),
      created_on_utc: new Date(),
      last_modified_on_utc: new Date(),
    },
  });
  await db.savingsAccount.update({ where: { id: a.id }, data: { field_officer_id: staff.id } });
  return { toSavingsOfficerId: staff.id, assignmentDate: b.assignmentDate };
}
export async function unassignOfficer(db: Tx, a: SavingsAccount, b: Body) {
  if (!a.field_officer_id)
    throw domainRule(
      'error.msg.savings.account.not.assigned.to.savings.officer',
      `Savings account ${a.id} is not assigned to a savings officer`,
    );
  const d = date(b, 'unassignedDate', 'savingsaccount')!;
  notFuture(d, 'savingsaccount', 'unassignedDate');
  const h = await db.savingsOfficerAssignmentHistory.findFirst({
    where: { account_id: a.id, end_date: null },
  });
  if (h?.start_date && d < h.start_date)
    throw businessValidation(
      'error.msg.savings.savingsofficer.unassign.date.before.assignment.date',
      'Unassign date cannot be before the assignment date',
      'unassignedDate',
    );
  await db.savingsOfficerAssignmentHistory.updateMany({
    where: { account_id: a.id, end_date: null },
    data: { end_date: d },
  });
  await db.savingsAccount.update({ where: { id: a.id }, data: { field_officer_id: null } });
  return { unassignedDate: b.unassignedDate };
}

export { insertTx };
