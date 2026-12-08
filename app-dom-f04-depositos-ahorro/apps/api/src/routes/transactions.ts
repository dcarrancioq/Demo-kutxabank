/**
 * Movimientos: SavingsAccountTransactionsApiResource, FixedDepositAccountTransactionsApiResource y
 * RecurringDepositAccountTransactionsApiResource (ingresos, reintegros, retenciones, anulación, reversión, ajuste, búsquedas).
 */
import { AccountStatus, TxType, asArray, today } from '@f04/shared';
import type { FastifyInstance, FastifyRequest } from 'fastify';
import type { SavingsAccount, SavingsAccountTransaction } from '@prisma/client';
import { prisma, type Tx } from '../db';
import { ApiFailure, businessValidation, notFound, unsupportedQuery, validationErrors } from '../errors';
import { body, command, op, pathId, pathStr, query, route } from '../registry';
import { validate, type ValidateOptions } from '../validation';
import {
  KIND_PATH,
  KIND_RESOURCE,
  accountByExternalId,
  currencyData,
  date,
  loadAccount,
  num,
  str,
  userId,
  type Body,
  type Kind,
} from '../domain/common';
import { deposit, holdAmount, postInterest, releaseAmount, undoTx, withdraw } from '../domain/ledger';
import { paymentDetail } from '../domain/payment';
import { txJson } from '../domain/serialize';

const TAG = 'Movimientos';
const SAV = 'SavingsAccountTransactionDataValidator';
const DEP = 'DepositAccountTransactionDataValidator';

const txValidation = (kind: Kind): ValidateOptions => ({
  resource: KIND_RESOURCE[kind],
  validators:
    kind === 'savings' ? [`${SAV}.validate`, `${SAV}.validatePaymentTypeDetails`] : [`${DEP}.validate`],
  required: ['transactionDate', 'transactionAmount'],
});
const HOLD: ValidateOptions = {
  resource: 'savingsaccount',
  validators: [`${SAV}.validateHoldAndAssembleForm`],
  required: ['transactionDate', 'transactionAmount', 'reasonForBlock'],
};
const RELEASE: ValidateOptions = { resource: 'savingsaccount', validators: [`${SAV}.validateReleaseAmount`] };

/** DepositAccountTransactionNotAllowedException (AbstractPlatformServiceUnavailableException → HTTP 503). */
const notAllowed = (kind: Kind, action: string) =>
  new ApiFailure(
    503,
    'error.msg.platform.service.unavailable',
    'The server is currently unable to handle the request , please try after some time.',
    [
      {
        parameterName: 'id',
        userMessageGlobalisationCode: `error.msg.${KIND_RESOURCE[kind]}.account.trasaction.${action}.notallowed`,
        defaultUserMessage: `${action} transaction is not allowed on ${KIND_RESOURCE[kind]}`,
      },
    ],
  );

const result = (
  a: SavingsAccount,
  t: { id: number; external_id?: string | null },
  changes: Record<string, unknown> = {},
) => ({
  officeId: 1,
  clientId: a.client_id,
  groupId: a.group_id,
  savingsId: a.id,
  resourceId: t.id,
  resourceExternalId: t.external_id ?? undefined,
  changes,
});

const txArgs = async (db: Tx, kind: Kind, b: Body, req: FastifyRequest) => ({
  date: date(b, 'transactionDate', KIND_RESOURCE[kind])!,
  amount: num(b, 'transactionAmount')!,
  userId: userId(req),
  externalId: str(b, 'externalId'),
  paymentDetailId: await paymentDetail(db, b),
});

async function uniqueTxExternalId(db: Tx, ext: string | null) {
  if (ext && (await db.savingsAccountTransaction.findFirst({ where: { external_id: ext } })))
    throw new ApiFailure(
      403,
      'error.msg.savings.account.transaction.duplicate.externalId',
      `Transaction with externalId ${ext} already exists`,
      [
        {
          parameterName: 'externalId',
          userMessageGlobalisationCode: 'error.msg.savings.account.transaction.duplicate.externalId',
          defaultUserMessage: `Transaction with externalId ${ext} already exists`,
        },
      ],
    );
}

async function forceLimit(db: Tx) {
  const on = await db.extConfiguration.findUnique({
    where: { name: 'allow-force-withdrawal-on-savings-account' },
  });
  if (!on?.enabled) return 0;
  const lim = await db.extConfiguration.findUnique({
    where: { name: 'force-withdrawal-on-savings-account-limit' },
  });
  return lim?.enabled ? (lim.value ?? 0) : Number.MAX_SAFE_INTEGER;
}

/** Órdenes sobre /transactions (alta de movimiento). La comparación de la orden es sensible a mayúsculas, como en el AS-IS. */
async function createTx(req: FastifyRequest, kind: Kind, resolve: (db: Tx) => Promise<SavingsAccount>) {
  const cmd = (command(req) ?? '').trim();
  const b = body(req);
  const savingsCmds = [
    'deposit',
    'gsimDeposit',
    'withdrawal',
    'force-withdrawal',
    'postInterestAsOn',
    'holdAmount',
  ];
  const allowed = kind === 'savings' ? savingsCmds : ['deposit', 'withdrawal'];
  if (!allowed.includes(cmd)) throw unsupportedQuery('command', command(req));
  if (cmd === 'holdAmount') validate(b, HOLD);
  else if (cmd !== 'postInterestAsOn') validate(b, txValidation(kind));
  return prisma.$transaction(async (db) => {
    const a = await resolve(db);
    if (cmd === 'postInterestAsOn') {
      const d = date(b, 'transactionDate', 'savingsaccount') ?? today();
      const r = await postInterest(db, a.id, d, true, userId(req));
      return { ...result(a, { id: a.id }), changes: { postings: r.created } };
    }
    const t = await txArgs(db, kind, b, req);
    await uniqueTxExternalId(db, t.externalId);
    if (cmd === 'holdAmount')
      return result(a, await holdAmount(db, a, { ...t, reasonForBlock: str(b, 'reasonForBlock') }), {
        transactionAmount: t.amount,
      });
    if (cmd === 'deposit' || cmd === 'gsimDeposit') {
      if (kind === 'recurring' || kind === 'fixed') {
        if (a.status_enum !== AccountStatus.ACTIVE)
          throw businessValidation(
            `validation.msg.${KIND_RESOURCE[kind]}.account.is.not.active`,
            'Transaction is not allowed. Account is not active.',
            'accountStatus',
          );
      }
      return result(a, await deposit(db, a, t), {
        transactionAmount: t.amount,
        transactionDate: b.transactionDate,
      });
    }
    if (kind === 'fixed') throw notAllowed(kind, 'withdraw');
    if (kind === 'recurring') {
      const rd = await db.depositAccountRecurringDetail.findFirst({ where: { savings_account_id: a.id } });
      if (!rd?.allow_withdrawal) throw notAllowed(kind, 'withdraw');
    }
    const opts = cmd === 'force-withdrawal' ? { forceLimit: await forceLimit(db) } : {};
    return result(a, await withdraw(db, a, t, opts), {
      transactionAmount: t.amount,
      transactionDate: b.transactionDate,
    });
  });
}

/** Órdenes sobre /transactions/{id}: undo, reverse, modify (ajuste) y releaseAmount. */
async function adjustTx(
  req: FastifyRequest,
  kind: Kind,
  resolve: (db: Tx) => Promise<{ a: SavingsAccount; t: SavingsAccountTransaction }>,
) {
  const cmd = (command(req) ?? '').trim();
  const allowed = kind === 'savings' ? ['undo', 'reverse', 'modify', 'releaseAmount'] : ['undo', 'modify'];
  if (!allowed.includes(cmd)) throw unsupportedQuery('command', command(req));
  const b = body(req);
  if (cmd === 'modify') validate(b, txValidation(kind));
  if (cmd === 'releaseAmount') validate(b, RELEASE);
  return prisma.$transaction(async (db) => {
    const { a, t } = await resolve(db);
    if (cmd === 'releaseAmount') return result(a, await releaseAmount(db, a, t, userId(req)));
    if (cmd === 'undo' || cmd === 'reverse') {
      const r = await undoTx(db, a, t, cmd, userId(req));
      return result(a, cmd === 'reverse' ? r : t, { reversed: true });
    }
    if (t.transaction_type_enum !== TxType.DEPOSIT && t.transaction_type_enum !== TxType.WITHDRAWAL)
      throw businessValidation(
        `validation.msg.${KIND_RESOURCE[kind]}.transaction.update.not.allowed`,
        `Savings account transaction ${t.id} of this type cannot be modified`,
        'id',
      );
    await undoTx(db, a, t, 'undo', userId(req));
    const fresh = (await db.savingsAccount.findUnique({ where: { id: a.id } }))!;
    const args = await txArgs(db, kind, b, req);
    const n =
      t.transaction_type_enum === TxType.DEPOSIT
        ? await deposit(db, fresh, args)
        : await withdraw(db, fresh, args);
    return result(a, n, { transactionAmount: args.amount, transactionDate: b.transactionDate });
  });
}

const template = async (a: SavingsAccount) => ({
  accountId: a.id,
  accountNo: a.account_no,
  date: asArray(today()),
  currency: currencyData(a.currency_code ?? 'EUR', a.currency_digits ?? 2, a.currency_multiplesof ?? 0),
  paymentTypeOptions: (await prisma.extPaymentType.findMany()).map((p) => ({
    id: p.id,
    name: p.name,
    isCashPayment: p.is_cash,
  })),
});

const CREDIT_TYPES: number[] = [TxType.DEPOSIT, TxType.INTEREST_POSTING, TxType.AMOUNT_RELEASE];
/** GET .../transactions/search (SavingsTransactionSearch): fechas, importes, tipos, crédito/débito y paginación. */
async function search(req: FastifyRequest, a: SavingsAccount) {
  const q = query(req);
  const types = q.types ? q.types.split(',').map((x) => Number(x.trim())) : null;
  if (types?.some((x) => !Number.isInteger(x))) throw unsupportedQuery('types', q.types);
  let rows = await prisma.savingsAccountTransaction.findMany({
    where: { savings_account_id: a.id },
    orderBy: [{ transaction_date: 'desc' }, { id: 'desc' }],
  });
  rows = rows.filter(
    (t) =>
      (!q.fromDate || (t.transaction_date ?? '') >= q.fromDate) &&
      (!q.toDate || (t.transaction_date ?? '') <= q.toDate) &&
      (!q.fromSubmittedDate || (t.submitted_on_date ?? '') >= q.fromSubmittedDate) &&
      (!q.toSubmittedDate || (t.submitted_on_date ?? '') <= q.toSubmittedDate) &&
      (!q.fromAmount || (t.amount ?? 0) >= Number(q.fromAmount)) &&
      (!q.toAmount || (t.amount ?? 0) <= Number(q.toAmount)) &&
      (!types || types.includes(t.transaction_type_enum ?? -1)) &&
      (q.credit !== 'true' || CREDIT_TYPES.includes(t.transaction_type_enum ?? -1)) &&
      (q.debit !== 'true' || !CREDIT_TYPES.includes(t.transaction_type_enum ?? -1)),
  );
  const offset = Number(q.offset ?? 0) || 0;
  const limit = q.limit ? Number(q.limit) : rows.length;
  return {
    total: rows.length,
    content: await Promise.all(rows.slice(offset, offset + limit).map((t) => txJson(prisma, t, a))),
  };
}

const COLUMNS: Record<string, keyof SavingsAccountTransaction> = {
  id: 'id',
  amount: 'amount',
  transactionDate: 'transaction_date',
  transaction_date: 'transaction_date',
  submittedOnDate: 'submitted_on_date',
  transactionType: 'transaction_type_enum',
  transaction_type_enum: 'transaction_type_enum',
  reversed: 'is_reversed',
  is_reversed: 'is_reversed',
  externalId: 'external_id',
  external_id: 'external_id',
  runningBalance: 'running_balance_derived',
  reasonForBlock: 'reason_for_block',
};
type Filter = { operator: string; values: string[] };
/** POST .../transactions/query (AdvancedQueryRequest): filtros por columna y columnas de resultado. */
async function advancedQuery(req: FastifyRequest, a: SavingsAccount) {
  const b = body(req);
  const base = ((b.request as Body | undefined)?.baseQuery ?? {}) as {
    columnFilters?: { column: string; filters: Filter[] }[];
    resultColumns?: string[];
  };
  const cols = base.resultColumns?.length
    ? base.resultColumns
    : ['id', 'amount', 'transactionDate', 'transactionType'];
  const unknown = [...cols, ...(base.columnFilters ?? []).map((c) => c.column)].filter((c) => !COLUMNS[c]);
  if (unknown.length)
    throw validationErrors(
      unknown.map((c) => ({
        parameterName: c,
        userMessageGlobalisationCode: 'error.msg.column.not.exists',
        defaultUserMessage: `Column ${c} does not exist`,
      })),
    );
  const cmp = (v: unknown, f: Filter) => {
    const x = (typeof v === 'number' ? f.values.map(Number) : f.values.map(String)) as (string | number)[];
    const val = v as string | number;
    switch (f.operator) {
      case 'EQ':
        return val === x[0];
      case 'NEQ':
        return val !== x[0];
      case 'GT':
        return val > x[0];
      case 'GTE':
        return val >= x[0];
      case 'LT':
        return val < x[0];
      case 'LTE':
        return val <= x[0];
      case 'BTW':
        return val >= x[0] && val <= x[1];
      case 'IN':
        return (x as unknown[]).includes(val);
      case 'LIKE':
        return String(val).includes(String(x[0]).replace(/%/g, ''));
      default:
        throw unsupportedQuery('operator', f.operator);
    }
  };
  const rows = (
    await prisma.savingsAccountTransaction.findMany({
      where: { savings_account_id: a.id },
      orderBy: { id: 'asc' },
    })
  ).filter((t) =>
    (base.columnFilters ?? []).every((c) => c.filters.every((f) => cmp(t[COLUMNS[c.column]], f))),
  );
  return {
    total: rows.length,
    content: rows.map((t) => Object.fromEntries(cols.map((c) => [c, t[COLUMNS[c]]]))),
  };
}

export function registerTransactions(app: FastifyInstance) {
  const S = '/v1/savingsaccounts';
  const read = 'READ_SAVINGSACCOUNT';
  const txPerm = (kind: Kind) => (req: FastifyRequest) => {
    const R = KIND_RESOURCE[kind].toUpperCase();
    const c = (command(req) ?? '').trim();
    const map: Record<string, string> = {
      deposit: `DEPOSIT_${R}`,
      gsimDeposit: 'DEPOSIT_GSIMACCOUNT',
      withdrawal: `WITHDRAWAL_${R}`,
      'force-withdrawal': 'FORCE_WITHDRAWAL_SAVINGSACCOUNT',
      postInterestAsOn: 'POSTINTERESTASONDATE_SAVINGSACCOUNT',
      holdAmount: 'HOLDAMOUNT_SAVINGSACCOUNT',
      undo: `UNDOTRANSACTION_${R}`,
      reverse: 'REVERSETRANSACTION_SAVINGSACCOUNT',
      modify: `ADJUSTTRANSACTION_${R}`,
      releaseAmount: 'RELEASEAMOUNT_SAVINGSACCOUNT',
    };
    return map[c] ?? `DEPOSIT_${R}`;
  };
  const byId = (req: FastifyRequest) => (db: Tx) => loadAccount(db, pathId(req, 'savingsId'), 'savings');
  const byExt = (req: FastifyRequest) => (db: Tx) =>
    accountByExternalId(db, pathStr(req, 'savingsExternalId'));
  const txById = async (db: Tx, a: SavingsAccount, id: number) => {
    const t =
      id > 0
        ? await db.savingsAccountTransaction.findFirst({ where: { id, savings_account_id: a.id } })
        : null;
    if (!t)
      throw notFound(
        'error.msg.saving.account.trasaction.id.invalid',
        `Savings account transaction with identifier ${id} does not exist`,
      );
    return t;
  };
  const txByExt = async (db: Tx, a: SavingsAccount, ext: string) => {
    const t = await db.savingsAccountTransaction.findFirst({
      where: { external_id: ext, savings_account_id: a.id },
    });
    if (!t)
      throw notFound(
        'error.msg.saving.account.trasaction.id.invalid',
        `Savings account transaction with external identifier ${ext} does not exist`,
      );
    return t;
  };
  const cmdQ = {
    command: {
      description: 'deposit | withdrawal | force-withdrawal | postInterestAsOn | holdAmount | gsimDeposit',
    },
  };
  const adjQ = { command: { description: 'undo | reverse | modify | releaseAmount' } };
  const searchQ = Object.fromEntries(
    [
      'fromDate',
      'toDate',
      'fromSubmittedDate',
      'toSubmittedDate',
      'fromAmount',
      'toAmount',
      'types',
      'credit',
      'debit',
      'offset',
      'limit',
      'orderBy',
      'sortOrder',
    ].map((k) => [k, { description: k }]),
  );

  for (const [prefix, acct] of [
    [`${S}/{savingsId}`, byId],
    [`${S}/external-id/{savingsExternalId}`, byExt],
  ] as const) {
    route(
      app,
      op('POST', `${prefix}/transactions`, {
        tag: TAG,
        permission: txPerm('savings'),
        response: 'command',
        query: cmdQ,
      }),
      (req) => createTx(req, 'savings', acct(req)),
    );
    route(app, op('GET', `${prefix}/transactions/template`, { tag: TAG, permission: read }), async (req) =>
      template(await acct(req)(prisma)),
    );
    route(
      app,
      op('GET', `${prefix}/transactions/search`, { tag: TAG, permission: read, query: searchQ }),
      async (req) => search(req, await acct(req)(prisma)),
    );
    route(app, op('POST', `${prefix}/transactions/query`, { tag: TAG, permission: read }), async (req) =>
      advancedQuery(req, await acct(req)(prisma)),
    );
    route(
      app,
      op('GET', `${prefix}/transactions/{transactionId}`, { tag: TAG, permission: read }),
      async (req) => {
        const a = await acct(req)(prisma);
        return txJson(prisma, await txById(prisma, a, pathId(req, 'transactionId')), a);
      },
    );
    route(
      app,
      op('POST', `${prefix}/transactions/{transactionId}`, {
        tag: TAG,
        permission: txPerm('savings'),
        response: 'command',
        query: adjQ,
      }),
      (req) =>
        adjustTx(req, 'savings', async (db) => {
          const a = await acct(req)(db);
          return { a, t: await txById(db, a, pathId(req, 'transactionId')) };
        }),
    );
    route(
      app,
      op('GET', `${prefix}/transactions/external-id/{transactionExternalId}`, { tag: TAG, permission: read }),
      async (req) => {
        const a = await acct(req)(prisma);
        return txJson(prisma, await txByExt(prisma, a, pathStr(req, 'transactionExternalId')), a);
      },
    );
    route(
      app,
      op('POST', `${prefix}/transactions/external-id/{transactionExternalId}`, {
        tag: TAG,
        permission: txPerm('savings'),
        response: 'command',
        query: adjQ,
      }),
      (req) =>
        adjustTx(req, 'savings', async (db) => {
          const a = await acct(req)(db);
          return { a, t: await txByExt(db, a, pathStr(req, 'transactionExternalId')) };
        }),
    );
  }

  route(
    app,
    op('GET', `${S}/{savingsId}/onholdtransactions`, {
      tag: TAG,
      permission: read,
      response: 'list',
      query: { offset: { description: 'offset' }, limit: { description: 'limit' } },
    }),
    async (req) => {
      const a = await byId(req)(prisma);
      const q = query(req);
      const rows = await prisma.depositAccountOnHoldTransaction.findMany({
        where: { savings_account_id: a.id },
        orderBy: { id: 'asc' },
      });
      const offset = Number(q.offset ?? 0) || 0;
      const page = rows.slice(offset, q.limit ? offset + Number(q.limit) : undefined);
      return {
        totalFilteredRecords: rows.length,
        pageItems: page.map((h) => ({
          id: h.id,
          amount: h.amount,
          transactionType: {
            id: h.transaction_type_enum,
            code: h.transaction_type_enum === 1 ? 'onHold' : 'release',
            value: h.transaction_type_enum === 1 ? 'hold' : 'release',
          },
          transactionDate: asArray(h.transaction_date),
          reversed: h.is_reversed,
          savingsId: a.id,
          savingsAccountNo: a.account_no,
        })),
      };
    },
  );

  // ------------------------------------------------------------------ plazo fijo y recurrente
  for (const kind of ['fixed', 'recurring'] as const) {
    const P = `/v1/${KIND_PATH[kind]}/{${kind === 'fixed' ? 'fixedDepositAccountId' : 'recurringDepositAccountId'}}`;
    const param = kind === 'fixed' ? 'fixedDepositAccountId' : 'recurringDepositAccountId';
    const R = KIND_RESOURCE[kind].toUpperCase();
    const acct = (req: FastifyRequest) => (db: Tx) => loadAccount(db, pathId(req, param), kind);
    const depTx = async (db: Tx, a: SavingsAccount, id: number) => {
      const t =
        id > 0
          ? await db.savingsAccountTransaction.findFirst({ where: { id, savings_account_id: a.id } })
          : null;
      if (!t)
        throw notFound(
          `error.msg.${KIND_RESOURCE[kind]}.transaction.id.invalid`,
          `Deposit account transaction with identifier ${id} does not exist`,
        );
      return t;
    };
    route(
      app,
      op('POST', `${P}/transactions`, {
        tag: TAG,
        permission: txPerm(kind),
        response: 'command',
        query: { command: { description: 'deposit | withdrawal' } },
      }),
      (req) => createTx(req, kind, acct(req)),
    );
    route(
      app,
      op('GET', `${P}/transactions/template`, {
        tag: TAG,
        permission: `READ_${R}`,
        query: { command: { description: 'deposit | withdrawal' } },
      }),
      async (req) => {
        const a = await acct(req)(prisma);
        const t = await template(a);
        if (kind === 'recurring') {
          const rd = await prisma.depositAccountRecurringDetail.findFirst({
            where: { savings_account_id: a.id },
          });
          return { ...t, amount: rd?.mandatory_recommended_deposit_amount ?? null };
        }
        return t;
      },
    );
    route(
      app,
      op('GET', `${P}/transactions/{transactionId}`, { tag: TAG, permission: `READ_${R}` }),
      async (req) => {
        const a = await acct(req)(prisma);
        return txJson(prisma, await depTx(prisma, a, pathId(req, 'transactionId')), a);
      },
    );
    route(
      app,
      op('POST', `${P}/transactions/{transactionId}`, {
        tag: TAG,
        permission: txPerm(kind),
        response: 'command',
        query: { command: { description: 'undo | modify' } },
      }),
      (req) =>
        adjustTx(req, kind, async (db) => {
          const a = await acct(req)(db);
          return { a, t: await depTx(db, a, pathId(req, 'transactionId')) };
        }),
    );
    if (kind === 'fixed')
      route(
        app,
        op('GET', `${P}/transactions`, { tag: TAG, permission: `READ_${R}`, response: 'list' }),
        async (req) => {
          const a = await acct(req)(prisma);
          const rows = await prisma.savingsAccountTransaction.findMany({
            where: { savings_account_id: a.id },
            orderBy: [{ transaction_date: 'asc' }, { id: 'asc' }],
          });
          return Promise.all(rows.map((t) => txJson(prisma, t, a)));
        },
      );
  }
}
