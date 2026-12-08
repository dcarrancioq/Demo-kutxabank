/**
 * Depósitos a plazo fijo y recurrentes: FixedDepositAccountsApiResource y RecurringDepositAccountsApiResource
 * (solicitud, ciclo de vida, cálculo y abono de intereses, cancelación anticipada, cierre al vencimiento y simulador).
 */
import { AccountStatus, TxType, asArray, chartRate, onClosure, today } from '@f04/shared';
import type { FastifyInstance, FastifyRequest } from 'fastify';
import type { SavingsAccount } from '@prisma/client';
import { prisma, type Tx } from '../db';
import { businessValidation, unsupportedQuery, validationErrors } from '../errors';
import { body, command, op, pathId, query, route } from '../registry';
import { validate, type ValidateOptions } from '../validation';
import {
  KIND_PATH,
  KIND_RESOURCE,
  currencyOptions,
  date,
  fail,
  int,
  loadAccount,
  loadClient,
  loadGroup,
  loadProduct,
  num,
  round2,
  userId,
  type Body,
  type Kind,
} from '../domain/common';
import {
  activate,
  approve,
  deleteAccount,
  modifyAccount,
  refreshDepositTerms,
  reject,
  submitAccount,
  transition,
  undoApproval,
  withdrawnByApplicant,
} from '../domain/accounts';
import {
  allocateRecurringDeposits,
  calculateInterest,
  deposit,
  interestConfig,
  interestStart,
  movements,
  postInterest,
  recompute,
  withdraw,
} from '../domain/ledger';
import { depositMaturity, fdSimulatedMaturity } from '@f04/shared';
import { paymentDetail } from '../domain/payment';
import { accountJson, chargeDefJson, productJson } from '../domain/serialize';

const DV = 'DepositAccountDataValidator';
const DT = 'DepositAccountTransactionDataValidator';
const TR = 'SavingsAccountApplicationTransitionApiJsonValidator';
type DepKind = Exclude<Kind, 'savings'>;

const label = (k: DepKind) => (k === 'fixed' ? 'FixedDeposit' : 'RecurringDeposit');
export const depositSubmit = (k: DepKind): ValidateOptions => ({
  resource: KIND_RESOURCE[k],
  validators: [
    `${DV}.validateDepositDetailsForSubmit`,
    `${DV}.validateDepositTermDeatilForSubmit`,
    `${DV}.validatePreClosureDetailForSubmit`,
    `${DV}.validateRateChartOverride`,
    `${DV}.validateWithHoldTax`,
    ...(k === 'recurring' ? [`${DV}.validateRecurringDetailForSubmit`] : []),
  ],
  supported: `${DV}.validate${label(k)}ForSubmit`,
  required: [
    'productId',
    'submittedOnDate',
    'depositPeriod',
    'depositPeriodFrequencyId',
    ...(k === 'fixed'
      ? ['depositAmount']
      : ['mandatoryRecommendedDepositAmount', 'recurringFrequency', 'recurringFrequencyType']),
  ],
  nested: {
    charges: {
      resource: `${KIND_RESOURCE[k]}.charges`,
      validators: [`${DV}.validateSavingsCharges`],
      supported: null,
    },
  },
});
export const depositUpdate = (k: DepKind): ValidateOptions => ({
  resource: KIND_RESOURCE[k],
  validators: [
    `${DV}.validateDepositDetailsForUpdate`,
    `${DV}.validateDepositTermDeatilForUpdate`,
    `${DV}.validateRateChartOverride`,
    `${DV}.validateWithHoldTax`,
    ...(k === 'recurring' ? [`${DV}.validateRecurringDetailForUpdate`] : []),
  ],
  supported: `${DV}.validate${label(k)}ForUpdate`,
  nested: {
    charges: {
      resource: `${KIND_RESOURCE[k]}.charges`,
      validators: [`${DV}.validateSavingsCharges`],
      supported: null,
    },
  },
});

const monthsBetween = (from: string, to: string) => {
  const [y1, m1, d1] = from.split('-').map(Number);
  const [y2, m2, d2] = to.split('-').map(Number);
  return (y2 - y1) * 12 + (m2 - m1) - (d2 < d1 ? 1 : 0);
};

/** Tipo aplicable en cancelación anticipada (FixedDepositAccount.getEffectiveInterestRateAsFraction con isPreMatureClosure). */
async function prematureRate(db: Tx, a: SavingsAccount, closedOn: string) {
  const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
  let rate = a.nominal_annual_interest_rate ?? 0;
  if (!t?.is_rate_chart_overridden) {
    const charts = await db.savingsAccountInterestRateChart.findMany({ where: { savings_account_id: a.id } });
    const slabs = await db.savingsAccountInterestRateSlab.findMany({
      where: { savings_account_interest_rate_chart_id: { in: charts.map((c) => c.id) } },
    });
    const until =
      t?.pre_closure_penal_applicable && t.pre_closure_penal_interest_on_enum === 2
        ? closedOn
        : (t?.maturity_date ?? closedOn);
    if (slabs.length)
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
          monthsBetween(interestStart(a), until),
          t?.deposit_amount ?? a.account_balance_derived ?? 0,
        ) ?? rate;
  }
  if (t?.pre_closure_penal_applicable) rate = Math.max(0, rate - (t.pre_closure_penal_interest ?? 0));
  return rate;
}

function closingDates(
  kind: DepKind,
  action: 'prematureClose' | 'close',
  a: SavingsAccount,
  d: string,
  maturity: string | null,
  lastTx: string | null,
) {
  const res = `${KIND_RESOURCE[kind]}.${action}`;
  if (a.activatedon_date && d < a.activatedon_date)
    throw fail(
      res,
      'closedOnDate',
      'must.be.after.activation.date',
      'Closing date must be after the activation date',
    );
  if (action === 'prematureClose') {
    if (a.lockedin_until_date_derived && d < a.lockedin_until_date_derived)
      throw fail(
        res,
        'closedOnDate',
        'must.be.after.lockin.period',
        'Closing date must be after the lock-in period',
      );
    if (maturity && d > maturity)
      throw fail(
        res,
        'closedOnDate',
        'must.be.before.maturity.date',
        'Closing date must be before the maturity date',
      );
  } else if (maturity && d < maturity)
    throw fail(
      res,
      'closedOnDate',
      'must.be.after.account.maturity.date',
      'Closing date must be after the maturity date',
    );
  if (d > today())
    throw fail(res, 'closedOnDate', 'cannot.be.a.future.date', 'Closing date cannot be a future date');
  if (lastTx && d < lastTx)
    throw fail(
      res,
      'closedOnDate',
      'must.be.after.last.transaction.date',
      'Closing date must be after the last transaction date',
    );
}

/** Destino del saldo al cerrar (DepositAccountOnClosureType): retirada, traspaso a ahorro o reinversión. */
async function settle(
  db: Tx,
  kind: DepKind,
  a: SavingsAccount,
  b: Body,
  d: string,
  uid: number | null,
  action: 'prematureClose' | 'close',
) {
  const closure = int(b, 'onAccountClosureId')!;
  if (action === 'prematureClose' && (closure === 300 || closure === 400))
    throw businessValidation(
      `validation.msg.${KIND_RESOURCE[kind]}.onAccountClosureId.reinvest.not.allowed`,
      'Re-Invest is not supported for account pre mature close',
      'onAccountClosureId',
    );
  const cur = (await db.savingsAccount.findUnique({ where: { id: a.id } }))!;
  const balance = cur.account_balance_derived ?? 0;
  const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
  const pd = await paymentDetail(db, b);
  let target: number | null = null;
  if (closure === 200) {
    const to = await loadAccount(db, int(b, 'toSavingsAccountId') ?? 0, 'savings');
    if (balance > 0) {
      await withdraw(
        db,
        cur,
        { date: d, amount: balance, userId: uid, paymentDetailId: pd },
        { applyFees: false, event: false, allowMatured: action === 'close' },
      );
      await deposit(db, to, { date: d, amount: balance, userId: uid });
    }
    target = to.id;
  } else if (closure === 300 || closure === 400) {
    const principal = closure === 300 ? balance : Math.min(balance, t?.deposit_amount ?? balance);
    if (balance > 0)
      await withdraw(
        db,
        cur,
        { date: d, amount: balance, userId: uid, paymentDetailId: pd },
        { applyFees: false, event: false, allowMatured: action === 'close' },
      );
    const re = await submitAccount(
      db,
      kind,
      {
        clientId: a.client_id,
        groupId: a.group_id,
        productId: a.product_id,
        submittedOnDate: asArray(d),
        depositAmount: principal,
        depositPeriod: t?.deposit_period,
        depositPeriodFrequencyId: t?.deposit_period_frequency_enum,
        locale: 'en',
      },
      uid,
    );
    await approve(db, kind, re, { approvedOnDate: asArray(d) }, uid);
    await activate(
      db,
      kind,
      (await db.savingsAccount.findUnique({ where: { id: re.id } }))!,
      { activatedOnDate: asArray(d) },
      uid,
    );
    target = re.id;
    if (closure === 400 && balance - principal > 0) {
      // El interés no reinvertido se retira (sin cuenta destino de ahorro).
    }
  } else if (balance > 0)
    await withdraw(
      db,
      cur,
      { date: d, amount: balance, userId: uid, paymentDetailId: pd },
      { applyFees: false, event: false, allowMatured: action === 'close' },
    );
  if (t)
    await db.depositAccountTermAndPreclosure.update({
      where: { id: t.id },
      data: {
        on_account_closure_enum: closure,
        transfer_to_savings_account_id: closure === 200 ? target : t.transfer_to_savings_account_id,
      } as never,
    });
  return target;
}

async function lastTxDate(db: Tx, id: number) {
  return (
    (
      await db.savingsAccountTransaction.findFirst({
        where: { savings_account_id: id, is_reversed: false },
        orderBy: { transaction_date: 'desc' },
      })
    )?.transaction_date ?? null
  );
}

type Cmd = {
  permission: string;
  validation?: ValidateOptions;
  run: (db: Tx, a: SavingsAccount, b: Body, req: FastifyRequest) => Promise<Record<string, unknown>>;
};
const commands = (kind: DepKind): Record<string, Cmd> => {
  const R = KIND_RESOURCE[kind];
  const U = R.toUpperCase();
  const active = (a: SavingsAccount) => {
    if (a.status_enum !== AccountStatus.ACTIVE)
      throw businessValidation(
        `validation.msg.${R}.transaction.account.is.not.active`,
        'Account is not active',
        'accountStatus',
      );
  };
  const c: Record<string, Cmd> = {
    approve: {
      permission: `APPROVE_${U}`,
      validation: {
        resource: `${R}.approval`,
        validators: [`${TR}.validateApproval`],
        required: ['approvedOnDate'],
      },
      run: (db, a, b, req) => approve(db, kind, a, b, userId(req)),
    },
    undoapproval: {
      permission: `APPROVALUNDO_${U}`,
      validation: { resource: `${R}.undo.approval`, validators: [`${TR}.validateForUndo`] },
      run: (db, a) => undoApproval(db, kind, a),
    },
    reject: {
      permission: `REJECT_${U}`,
      validation: {
        resource: `${R}.reject`,
        validators: [`${TR}.validateRejection`],
        required: ['rejectedOnDate'],
      },
      run: (db, a, b, req) => reject(db, kind, a, b, userId(req)),
    },
    withdrawnbyapplicant: {
      permission: `WITHDRAW_${U}`,
      validation: {
        resource: `${R}.withdrawnByApplicant`,
        validators: [`${TR}.validateApplicantWithdrawal`],
        required: ['withdrawnOnDate'],
      },
      run: (db, a, b, req) => withdrawnByApplicant(db, kind, a, b, userId(req)),
    },
    activate: {
      permission: `ACTIVATE_${U}`,
      validation: {
        resource: `${R}.activate`,
        validators: [`${DT}.validateActivation`],
        required: ['activatedOnDate'],
      },
      run: (db, a, b, req) => activate(db, kind, a, b, userId(req)),
    },
    calculateinterest: {
      permission: `CALCULATEINTEREST_${U}`,
      validation: { resource: R, validators: [], supported: null },
      run: async (db, a) => (active(a), { totalInterestEarned: await calculateInterest(db, a.id) }),
    },
    postinterest: {
      permission: `POSTINTEREST_${U}`,
      validation: { resource: R, validators: [], supported: null },
      run: async (db, a, _b, req) => (
        active(a),
        { postings: (await postInterest(db, a.id, today(), false, userId(req), false)).created }
      ),
    },
    calculateprematureamount: {
      permission: `READ_${U}`,
      validation: {
        resource: R,
        validators: [`${DT}.validatePreMatureAmountCalculation`],
        required: ['closedOnDate'],
      },
      run: async (db, a, b) => {
        active(a);
        const d = date(b, 'closedOnDate', R)!;
        const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
        closingDates(kind, 'prematureClose', a, d, t?.maturity_date ?? null, await lastTxDate(db, a.id));
        const txs = await db.savingsAccountTransaction.findMany({ where: { savings_account_id: a.id } });
        const m = depositMaturity(
          movements(txs),
          { ...interestConfig(a), nominalAnnualInterestRate: await prematureRate(db, a, d) },
          interestStart(a),
          d,
        );
        return {
          maturityAmount: m.maturityAmount,
          principal: m.principal,
          interest: m.interest,
          closedOnDate: b.closedOnDate,
        };
      },
    },
    prematureclose: {
      permission: `PREMATURECLOSE_${U}`,
      validation: {
        resource: R,
        validators: [`${DT}.validateClosing`],
        required: ['closedOnDate', 'onAccountClosureId'],
      },
      run: async (db, a, b, req) => {
        if (a.status_enum !== AccountStatus.ACTIVE)
          throw transition(kind, 'prematureClose', 'not.in.active.state', 'Account is not active');
        const d = date(b, 'closedOnDate', R)!;
        const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
        closingDates(kind, 'prematureClose', a, d, t?.maturity_date ?? null, await lastTxDate(db, a.id));
        await db.savingsAccount.update({
          where: { id: a.id },
          data: { nominal_annual_interest_rate: await prematureRate(db, a, d) },
        });
        await postInterest(db, a.id, d, true, userId(req), false);
        const target = await settle(db, kind, a, b, d, userId(req), 'prematureClose');
        const { balance } = await recompute(db, a.id);
        await db.savingsAccount.update({
          where: { id: a.id },
          data: {
            status_enum: AccountStatus.PREMATURE_CLOSED,
            closedon_date: d,
            closedon_userid: userId(req),
          },
        });
        if (t)
          await db.depositAccountTermAndPreclosure.update({
            where: { id: t.id },
            data: { maturity_amount: null },
          });
        return {
          status: AccountStatus.PREMATURE_CLOSED,
          closedOnDate: b.closedOnDate,
          balance: round2(balance),
          ...(target ? { transferToAccountId: target } : {}),
        };
      },
    },
    close: {
      permission: `CLOSE_${U}`,
      validation: {
        resource: R,
        validators: [`${DT}.validateClosing`],
        required: ['closedOnDate', 'onAccountClosureId'],
      },
      run: async (db, a, b, req) => {
        const d = date(b, 'closedOnDate', R)!;
        const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
        // FixedDepositAccount.close exige estado vencido; RecurringDepositAccount.close solo si la cuenta tiene fecha de vencimiento.
        if (a.status_enum !== AccountStatus.MATURED && (kind === 'fixed' || t?.maturity_date))
          throw transition(kind, 'close', 'not.in.matured.state', 'Account is not matured');
        closingDates(kind, 'close', a, d, t?.maturity_date ?? null, await lastTxDate(db, a.id));
        await postInterest(db, a.id, t?.maturity_date ?? d, true, userId(req), false);
        const target = await settle(db, kind, a, b, d, userId(req), 'close');
        await db.savingsAccount.update({
          where: { id: a.id },
          data: { status_enum: AccountStatus.CLOSED, closedon_date: d, closedon_userid: userId(req) },
        });
        return {
          status: AccountStatus.CLOSED,
          closedOnDate: b.closedOnDate,
          ...(target ? { reinvestedDepositAccountId: target } : {}),
        };
      },
    },
  };
  if (kind === 'recurring')
    c.updatedepositamount = {
      permission: `UPDATEDEPOSITAMOUNT_${U}`,
      validation: {
        resource: R,
        validators: [`${DT}.validateDepositAmountUpdate`],
        required: ['mandatoryRecommendedDepositAmount', 'effectiveDate'],
      },
      run: async (db, a, b) => {
        active(a);
        const amount = num(b, 'mandatoryRecommendedDepositAmount')!;
        const eff = date(b, 'effectiveDate', R)!;
        await db.depositAccountRecurringDetail.updateMany({
          where: { savings_account_id: a.id },
          data: { mandatory_recommended_deposit_amount: amount },
        });
        await db.mandatorySavingsSchedule.updateMany({
          where: { savings_account_id: a.id, duedate: { gte: eff }, completed_derived: false },
          data: { deposit_amount: amount },
        });
        await allocateRecurringDeposits(db, a.id);
        return { mandatoryRecommendedDepositAmount: amount, effectiveDate: b.effectiveDate };
      },
    };
  return c;
};

/** Simulador GET /fixeddepositaccounts/calculate-fd-interest (FixedDepositAccountInterestCalculationServiceImpl). */
function simulate(q: Record<string, string | undefined>) {
  const R = 'fixeddepositaccount';
  const errs: { parameterName: string; userMessageGlobalisationCode: string; defaultUserMessage: string }[] =
    [];
  const e = (p: string, code: string, msg: string) =>
    errs.push({
      parameterName: p,
      userMessageGlobalisationCode: `validation.msg.${R}.${p}.${code}`,
      defaultUserMessage: msg,
    });
  const n = (k: string) => (q[k] === undefined || q[k] === '' ? null : Number(q[k]));
  const principal = n('principalAmount');
  const rate = n('annualInterestRate');
  const tenure = n('tenureInMonths');
  const posting = n('interestPostingPeriodInMonths');
  const comp = n('interestCompoundingPeriodInMonths');
  if (principal === null)
    e('principalAmount', 'cannot.be.blank', 'The parameter `principalAmount` is mandatory.');
  else if (!(principal > 0))
    e('principalAmount', 'not.greater.than.zero', 'The parameter `principalAmount` must be greater than 0.');
  if (rate === null)
    e('annualInterestRate', 'cannot.be.blank', 'The parameter `annualInterestRate` is mandatory.');
  else if (rate < 0)
    e(
      'annualInterestRate',
      'is.less.than.min',
      'The parameter `annualInterestRate` must be greater than or equal to 0.',
    );
  if (tenure === null) e('tenureInMonths', 'cannot.be.blank', 'The parameter `tenureInMonths` is mandatory.');
  else if (!(tenure > 0))
    e('tenureInMonths', 'not.greater.than.zero', 'The parameter `tenureInMonths` must be greater than 0.');
  if (posting === null)
    e(
      'interestPostingPeriodInMonths',
      'cannot.be.blank',
      'The parameter `interestPostingPeriodInMonths` is mandatory.',
    );
  else if (!(posting > 0))
    e(
      'interestPostingPeriodInMonths',
      'not.greater.than.zero',
      'The parameter `interestPostingPeriodInMonths` must be greater than 0.',
    );
  if (comp === null)
    e(
      'interestCompoundingPeriodInMonths',
      'cannot.be.blank',
      'The parameter `interestCompoundingPeriodInMonths` is mandatory.',
    );
  else if (![1, 2, 3, 4, 6, 12].includes(comp))
    e(
      'interestCompoundingPeriodInMonths',
      'parameter.value.error',
      'interestCompoundingPeriodInMonths can only be one {1, 2, 3, 4, 6, 12}',
    );
  else if (tenure && tenure % comp !== 0)
    e(
      'interestCompoundingPeriodInMonths',
      'parameter.relational.validation',
      'tenureInMonths must be perfectly divisible by interestCompoundingPeriodInMonths',
    );
  if (errs.length) throw validationErrors(errs);
  return { maturityAmount: fdSimulatedMaturity(principal!, rate!, tenure!, comp!) };
}

function register(app: FastifyInstance, kind: DepKind) {
  const B = `/v1/${KIND_PATH[kind]}`;
  const R = KIND_RESOURCE[kind];
  const U = R.toUpperCase();
  const TAG = kind === 'fixed' ? 'Depósitos a plazo fijo' : 'Depósitos recurrentes';
  const CMDS = commands(kind);
  const byId = (req: FastifyRequest) => (db: Tx) => loadAccount(db, pathId(req, 'accountId'), kind);
  const list = async (req: FastifyRequest, paged: boolean) => {
    const q = query(req);
    const where = { deposit_type_enum: kind === 'fixed' ? 200 : 300 };
    const sort: 'asc' | 'desc' = (q.sortOrder ?? 'ASC').toUpperCase() === 'DESC' ? 'desc' : 'asc';
    const rows = await prisma.savingsAccount.findMany({
      where,
      orderBy: { id: sort },
      skip: Number(q.offset ?? 0) || 0,
      take: q.limit ? Number(q.limit) : undefined,
    });
    const items = await Promise.all(rows.map((a) => accountJson(prisma, a)));
    return paged || q.paged === 'true'
      ? { totalFilteredRecords: await prisma.savingsAccount.count({ where }), pageItems: items }
      : items;
  };
  const listQ = {
    paged: { description: 'paged' },
    offset: { description: 'offset' },
    limit: { description: 'limit' },
    orderBy: { description: 'orderBy' },
    sortOrder: { description: 'sortOrder' },
  };

  route(app, op('GET', B, { tag: TAG, permission: `READ_${U}`, response: 'list', query: listQ }), (req) =>
    list(req, false),
  );
  route(
    app,
    op('GET', `/v2/${KIND_PATH[kind]}`, {
      tag: TAG,
      permission: `READ_${U}`,
      response: 'list',
      query: listQ,
    }),
    (req) => list(req, true),
  );
  route(app, op('POST', B, { tag: TAG, permission: `CREATE_${U}`, response: 'command' }), async (req) => {
    const b = body(req);
    validate(b, depositSubmit(kind));
    return prisma.$transaction(async (db) => {
      const a = await submitAccount(db, kind, b, userId(req));
      return { officeId: 1, clientId: a.client_id, groupId: a.group_id, savingsId: a.id, resourceId: a.id };
    });
  });
  route(
    app,
    op('GET', `${B}/template`, {
      tag: TAG,
      permission: `READ_${U}`,
      query: {
        clientId: { description: 'clientId' },
        groupId: { description: 'groupId' },
        productId: { description: 'productId' },
      },
    }),
    async (req) => {
      const q = query(req);
      const client = q.clientId ? await loadClient(prisma, Number(q.clientId)) : null;
      const group = q.groupId ? await loadGroup(prisma, Number(q.groupId)) : null;
      const products = await prisma.savingsProduct.findMany({
        where: { deposit_type_enum: kind === 'fixed' ? 200 : 300 },
      });
      const out: Record<string, unknown> = {
        clientId: client?.id ?? null,
        clientName: client?.display_name ?? null,
        groupId: group?.id ?? null,
        groupName: group?.name ?? null,
        productOptions: products.map((p) => ({ id: p.id, name: p.name })),
        chargeOptions: (
          await prisma.extCharge.findMany({ where: { charge_applies_to_enum: 2, is_active: true } })
        ).map(chargeDefJson),
        currencyOptions: currencyOptions(),
        savingsAccounts: client
          ? (
              await prisma.savingsAccount.findMany({
                where: { client_id: client.id, deposit_type_enum: 100, status_enum: AccountStatus.ACTIVE },
              })
            ).map((s) => ({ id: s.id, accountNo: s.account_no }))
          : [],
      };
      if (q.productId)
        out.product = await productJson(prisma, await loadProduct(prisma, Number(q.productId), kind));
      return out;
    },
  );
  if (kind === 'fixed')
    route(
      app,
      op('GET', `${B}/calculate-fd-interest`, {
        tag: TAG,
        permission: `READ_${U}`,
        query: Object.fromEntries(
          [
            'principalAmount',
            'annualInterestRate',
            'tenureInMonths',
            'interestCompoundingPeriodInMonths',
            'interestPostingPeriodInMonths',
          ].map((k) => [k, { description: k }]),
        ),
      }),
      async (req) => simulate(query(req)),
    );

  route(
    app,
    op('GET', `${B}/{accountId}`, {
      tag: TAG,
      permission: `READ_${U}`,
      query: {
        associations: { description: 'all | transactions | charges' },
        chargeStatus: { description: 'all | active | inactive' },
      },
    }),
    async (req) => {
      const q = query(req);
      if (q.chargeStatus && !['all', 'active', 'inactive'].includes(q.chargeStatus))
        throw unsupportedQuery('status', q.chargeStatus);
      return accountJson(prisma, await byId(req)(prisma), (q.associations ?? '').split(',').filter(Boolean));
    },
  );
  route(
    app,
    op('PUT', `${B}/{accountId}`, { tag: TAG, permission: `UPDATE_${U}`, response: 'command' }),
    async (req) => {
      const b = body(req);
      validate(b, depositUpdate(kind));
      return prisma.$transaction(async (db) => {
        const a = await byId(req)(db);
        const changes = await modifyAccount(db, kind, a, b);
        await refreshDepositTerms(db, kind, a.id);
        return { officeId: 1, clientId: a.client_id, savingsId: a.id, resourceId: a.id, changes };
      });
    },
  );
  route(
    app,
    op('POST', `${B}/{accountId}`, {
      tag: TAG,
      permission: (req) => CMDS[command(req).toLowerCase()]?.permission ?? `UPDATE_${U}`,
      response: 'command',
      query: { command: { description: 'Orden', enum: Object.keys(CMDS) } },
    }),
    async (req) => {
      const def = CMDS[command(req).toLowerCase()];
      if (!def) throw unsupportedQuery('command', command(req));
      const b = body(req);
      if (def.validation) validate(b, def.validation);
      return prisma.$transaction(async (db) => {
        const a = await byId(req)(db);
        const changes = await def.run(db, a, b, req);
        return {
          officeId: 1,
          clientId: a.client_id,
          savingsId: a.id,
          resourceId: a.id,
          changes,
          ...(changes.maturityAmount !== undefined ? { maturityAmount: changes.maturityAmount } : {}),
        };
      });
    },
  );
  route(
    app,
    op('DELETE', `${B}/{accountId}`, { tag: TAG, permission: `DELETE_${U}`, response: 'command' }),
    async (req) =>
      prisma.$transaction(async (db) => {
        const a = await byId(req)(db);
        await deleteAccount(db, kind, a);
        return { officeId: 1, clientId: a.client_id, savingsId: a.id, resourceId: a.id };
      }),
  );
  route(
    app,
    op('GET', `${B}/{accountId}/template`, {
      tag: TAG,
      permission: `READ_${U}`,
      query: { command: { description: 'close' } },
    }),
    async (req) => {
      if (command(req).toLowerCase() !== 'close') throw unsupportedQuery('command', command(req));
      const a = await byId(req)(prisma);
      const out = await accountJson(prisma, a);
      const txs = await prisma.savingsAccountTransaction.findMany({ where: { savings_account_id: a.id } });
      const t = await prisma.depositAccountTermAndPreclosure.findFirst({
        where: { savings_account_id: a.id },
      });
      const d = t?.maturity_date && t.maturity_date < today() ? t.maturity_date : today();
      const m =
        a.status_enum === AccountStatus.ACTIVE
          ? depositMaturity(
              movements(txs),
              { ...interestConfig(a), nominalAnnualInterestRate: await prematureRate(prisma, a, d) },
              interestStart(a),
              d,
            )
          : null;
      return {
        ...out,
        maturityAmount: m?.maturityAmount ?? out.maturityAmount ?? null,
        onAccountClosureOptions: onClosure.options(),
        paymentTypeOptions: (await prisma.extPaymentType.findMany()).map((p) => ({ id: p.id, name: p.name })),
        savingsAccounts: a.client_id
          ? (
              await prisma.savingsAccount.findMany({
                where: { client_id: a.client_id, deposit_type_enum: 100, status_enum: AccountStatus.ACTIVE },
              })
            ).map((s) => ({ id: s.id, accountNo: s.account_no }))
          : [],
      };
    },
  );
}

export function registerDepositAccounts(app: FastifyInstance) {
  register(app, 'fixed');
  register(app, 'recurring');
}

export { TxType };
