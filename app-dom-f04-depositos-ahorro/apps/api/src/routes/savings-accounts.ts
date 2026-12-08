/** Cuentas de ahorro: SavingsAccountsApiResource (alta, consulta, modificación, órdenes, borrado, GSIM y variantes por externalId). */
import { AccountStatus, SubStatus, today } from '@f04/shared';
import type { FastifyInstance, FastifyRequest } from 'fastify';
import type { SavingsAccount } from '@prisma/client';
import { prisma, type Tx } from '../db';
import { businessValidation, notFound, unsupportedQuery } from '../errors';
import { emit } from '../events';
import { body, command, op, pathId, pathStr, query, route } from '../registry';
import { validate, type ValidateOptions } from '../validation';
import {
  accountByExternalId,
  bool,
  currencyOptions,
  date,
  fail,
  int,
  loadAccount,
  loadClient,
  loadGroup,
  loadProduct,
  userId,
  type Body,
} from '../domain/common';
import {
  activate,
  approve,
  assignOfficer,
  closeSavings,
  deleteAccount,
  modifyAccount,
  reject,
  submitAccount,
  undoApproval,
  unassignOfficer,
  withdrawnByApplicant,
} from '../domain/accounts';
import { calculateInterest, postInterest } from '../domain/ledger';
import { paymentDetail } from '../domain/payment';
import { accountJson, chargeDefJson, productJson } from '../domain/serialize';

const TAG = 'Cuentas de ahorro';
const S = '/v1/savingsaccounts';
const RES = 'savingsaccount';

export const SAVINGS_SUBMIT: ValidateOptions = {
  resource: RES,
  validators: [
    'SavingsAccountDataValidator.validateForSubmit',
    'SavingsAccountDataValidator.validateOverdraftParams',
    'SavingsAccountDataValidator.validateLienParams',
  ],
  required: ['productId', 'submittedOnDate'],
  nested: {
    charges: {
      resource: `${RES}.charges`,
      validators: ['SavingsAccountDataValidator.validateSavingsCharges'],
      supported: null,
    },
  },
};
export const SAVINGS_UPDATE: ValidateOptions = {
  resource: RES,
  validators: [
    'SavingsAccountDataValidator.validateForUpdate',
    'SavingsAccountDataValidator.validateOverdraftParams',
    'SavingsAccountDataValidator.validateLienParams',
  ],
  nested: {
    charges: {
      resource: `${RES}.charges`,
      validators: ['SavingsAccountDataValidator.validateSavingsCharges'],
      supported: null,
    },
  },
};

type Cmd = {
  permission: string;
  validation?: ValidateOptions;
  run: (db: Tx, a: SavingsAccount, b: Body, req: FastifyRequest) => Promise<Record<string, unknown>>;
};
const T = 'SavingsAccountApplicationTransitionApiJsonValidator';
const X = 'SavingsAccountTransactionDataValidator';

/** Bloqueos: SavingsAccount.block/unblock/blockCredits/unblockCredits/blockDebits/unblockDebits. */
async function setSubStatus(db: Tx, a: SavingsAccount, cmd: string, b: Body) {
  const sub = a.sub_status_enum ?? 0;
  const res = `${RES}.${cmd}`;
  const reason = typeof b.reasonForBlock === 'string' ? b.reasonForBlock : null;
  if (a.status_enum !== AccountStatus.ACTIVE && !cmd.startsWith('unblock'))
    throw businessValidation(`validation.msg.${res}.not.in.active.state`, 'Account is not active', 'status');
  let next = sub;
  switch (cmd) {
    case 'block':
      if (sub === SubStatus.BLOCK)
        throw businessValidation(
          `validation.msg.${res}.currently.set`,
          'Account is already blocked',
          'subStatus',
        );
      next = SubStatus.BLOCK;
      break;
    case 'unblock':
      if (sub !== SubStatus.BLOCK)
        throw businessValidation(
          `validation.msg.${res}.not.in.blocked.state`,
          'Account is not blocked',
          'status',
        );
      next = SubStatus.NONE;
      break;
    case 'blockcredit':
      if (sub === SubStatus.BLOCK_CREDIT || sub === SubStatus.BLOCK)
        throw businessValidation(
          `validation.msg.${res}.currently.set`,
          'Credits are already blocked',
          'subStatus',
        );
      next = sub === SubStatus.BLOCK_DEBIT ? SubStatus.BLOCK : SubStatus.BLOCK_CREDIT;
      break;
    case 'unblockcredit':
      if (sub !== SubStatus.BLOCK_CREDIT && sub !== SubStatus.BLOCK)
        throw businessValidation(
          `validation.msg.${res}.credits.are.not.blocked`,
          'Credits are not blocked',
          'subStatus',
        );
      next = sub === SubStatus.BLOCK ? SubStatus.BLOCK_DEBIT : SubStatus.NONE;
      break;
    case 'blockdebit':
      if (sub === SubStatus.BLOCK_DEBIT || sub === SubStatus.BLOCK)
        throw businessValidation(
          `validation.msg.${res}.currently.set`,
          'Debits are already blocked',
          'subStatus',
        );
      next = sub === SubStatus.BLOCK_CREDIT ? SubStatus.BLOCK : SubStatus.BLOCK_DEBIT;
      break;
    case 'unblockdebit':
      if (sub !== SubStatus.BLOCK_DEBIT && sub !== SubStatus.BLOCK)
        throw businessValidation(
          `validation.msg.${res}.debits.are.not.blocked`,
          'Debits are not blocked',
          'subStatus',
        );
      next = sub === SubStatus.BLOCK ? SubStatus.BLOCK_CREDIT : SubStatus.NONE;
      break;
  }
  await db.savingsAccount.update({
    where: { id: a.id },
    data: {
      sub_status_enum: next,
      reason_for_block: next === SubStatus.NONE ? null : (reason ?? a.reason_for_block),
    },
  });
  return { subStatus: next, ...(reason ? { reasonForBlock: reason } : {}) };
}
const block = (cmd: string, permission: string): Cmd => ({
  permission,
  validation: { resource: RES, validators: [], supported: null },
  run: (db, a, b) => setSubStatus(db, a, cmd, b),
});

export const SAVINGS_COMMANDS: Record<string, Cmd> = {
  approve: {
    permission: 'APPROVE_SAVINGSACCOUNT',
    validation: {
      resource: `${RES}.approval`,
      validators: [`${T}.validateApproval`],
      required: ['approvedOnDate'],
    },
    run: (db, a, b, req) => approve(db, 'savings', a, b, userId(req)),
  },
  undoapproval: {
    permission: 'APPROVALUNDO_SAVINGSACCOUNT',
    validation: { resource: `${RES}.undo.approval`, validators: [`${T}.validateForUndo`] },
    run: (db, a) => undoApproval(db, 'savings', a),
  },
  reject: {
    permission: 'REJECT_SAVINGSACCOUNT',
    validation: {
      resource: `${RES}.reject`,
      validators: [`${T}.validateRejection`],
      required: ['rejectedOnDate'],
    },
    run: (db, a, b, req) => reject(db, 'savings', a, b, userId(req)),
  },
  withdrawnbyapplicant: {
    permission: 'WITHDRAW_SAVINGSACCOUNT',
    validation: {
      resource: `${RES}.withdrawnByApplicant`,
      validators: [`${T}.validateApplicantWithdrawal`],
      required: ['withdrawnOnDate'],
    },
    run: (db, a, b, req) => withdrawnByApplicant(db, 'savings', a, b, userId(req)),
  },
  activate: {
    permission: 'ACTIVATE_SAVINGSACCOUNT',
    validation: {
      resource: `${RES}.activate`,
      validators: [`${X}.validateActivation`],
      required: ['activatedOnDate'],
    },
    run: (db, a, b, req) => activate(db, 'savings', a, b, userId(req)),
  },
  close: {
    permission: 'CLOSE_SAVINGSACCOUNT',
    validation: {
      resource: `${RES}.close`,
      validators: [`${X}.validateClosing`, `${X}.validatePaymentTypeDetails`],
      required: ['closedOnDate'],
    },
    run: async (db, a, b, req) => closeSavings(db, a, b, userId(req), await paymentDetail(db, b)),
  },
  calculateinterest: {
    permission: 'CALCULATEINTEREST_SAVINGSACCOUNT',
    validation: { resource: RES, validators: [], supported: null },
    run: async (db, a) => ({ totalInterestEarned: await activeOnly(a, () => calculateInterest(db, a.id)) }),
  },
  postinterest: {
    permission: 'POSTINTEREST_SAVINGSACCOUNT',
    validation: { resource: RES, validators: [`${X}.validatePostInterest`] },
    run: async (db, a, b, req) => {
      const asOn = bool(b, 'isPostInterestAsOn') === true;
      const upTo = asOn ? (date(b, 'transactionDate', RES) ?? today()) : today();
      const r = await activeOnly(a, () => postInterest(db, a.id, upTo, asOn, userId(req)));
      return { postings: r.created };
    },
  },
  assignsavingsofficer: {
    permission: 'UPDATESAVINGSOFFICER_SAVINGSACCOUNT',
    validation: {
      resource: RES,
      validators: ['SavingsAccountDataValidator.validateForAssignSavingsOfficer'],
      required: ['toSavingsOfficerId', 'assignmentDate'],
    },
    run: (db, a, b) => assignOfficer(db, a, b),
  },
  unassignsavingsofficer: {
    permission: 'REMOVESAVINGSOFFICER_SAVINGSACCOUNT',
    validation: {
      resource: RES,
      validators: ['SavingsAccountDataValidator.validateForUnAssignSavingsOfficer'],
      required: ['unassignedDate'],
    },
    run: (db, a, b) => unassignOfficer(db, a, b),
  },
  block: block('block', 'BLOCK_SAVINGSACCOUNT'),
  unblock: block('unblock', 'UNBLOCK_SAVINGSACCOUNT'),
  blockcredit: block('blockcredit', 'BLOCKCREDIT_SAVINGSACCOUNT'),
  unblockcredit: block('unblockcredit', 'UNBLOCKCREDIT_SAVINGSACCOUNT'),
  blockdebit: block('blockdebit', 'BLOCKDEBIT_SAVINGSACCOUNT'),
  unblockdebit: block('unblockdebit', 'UNBLOCKDEBIT_SAVINGSACCOUNT'),
};

async function activeOnly<T>(a: SavingsAccount, f: () => Promise<T>) {
  if (a.status_enum !== AccountStatus.ACTIVE)
    throw businessValidation(
      `validation.msg.${RES}.transaction.account.is.not.active`,
      'Transaction is not allowed. Account is not active.',
      'accountStatus',
    );
  return f();
}

const cmdPermission = (table: Record<string, Cmd>, fallback: string) => (req: FastifyRequest) =>
  table[command(req).toLowerCase()]?.permission ?? fallback;

async function runCommand(req: FastifyRequest, resolve: (db: Tx) => Promise<SavingsAccount>) {
  const cmd = command(req).toLowerCase();
  const def = SAVINGS_COMMANDS[cmd];
  if (!def) throw unsupportedQuery('command', command(req));
  const b = body(req);
  if (def.validation) validate(b, def.validation);
  return prisma.$transaction(async (db) => {
    const a = await resolve(db);
    const changes = await def.run(db, a, b, req);
    return {
      officeId: 1,
      clientId: a.client_id,
      groupId: a.group_id,
      savingsId: a.id,
      resourceId: a.id,
      changes,
    };
  });
}

const CHARGE_STATUS = ['all', 'active', 'inactive'];
async function retrieve(req: FastifyRequest, a: SavingsAccount) {
  const q = query(req);
  if (q.chargeStatus && !CHARGE_STATUS.includes(q.chargeStatus))
    throw unsupportedQuery('chargeStatus', q.chargeStatus);
  const assoc = (q.associations ?? '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  const out = await accountJson(prisma, a, assoc);
  if (q.chargeStatus && q.chargeStatus !== 'all' && Array.isArray(out.charges))
    out.charges = (out.charges as { isActive: boolean }[]).filter((c) =>
      q.chargeStatus === 'active' ? c.isActive : !c.isActive,
    );
  return out;
}

async function update(req: FastifyRequest, resolve: (db: Tx) => Promise<SavingsAccount>) {
  const b = body(req);
  if (command(req).toLowerCase() === 'updatewithholdtax') {
    validate(b, {
      resource: RES,
      validators: ['DepositAccountDataValidator.validateWithHoldTax'],
      supported: null,
    });
    return prisma.$transaction(async (db) => {
      const a = await resolve(db);
      const withHold = bool(b, 'withHoldTax') === true;
      if (withHold && !a.tax_group_id)
        throw fail(
          RES,
          'withHoldTax',
          'not.supported.for.this.account',
          'Withhold tax requires a tax group on the account',
        );
      await db.savingsAccount.update({ where: { id: a.id }, data: { withhold_tax: withHold } });
      return { savingsId: a.id, resourceId: a.id, changes: { withHoldTax: withHold } };
    });
  }
  if (command(req)) throw unsupportedQuery('command', command(req));
  validate(b, SAVINGS_UPDATE);
  return prisma.$transaction(async (db) => {
    const a = await resolve(db);
    const changes = await modifyAccount(db, 'savings', a, b);
    return {
      officeId: 1,
      clientId: a.client_id,
      groupId: a.group_id,
      savingsId: a.id,
      resourceId: a.id,
      changes,
    };
  });
}
async function remove(resolve: (db: Tx) => Promise<SavingsAccount>) {
  return prisma.$transaction(async (db) => {
    const a = await resolve(db);
    await deleteAccount(db, 'savings', a);
    return { officeId: 1, clientId: a.client_id, groupId: a.group_id, savingsId: a.id, resourceId: a.id };
  });
}

export function registerSavingsAccounts(app: FastifyInstance) {
  route(
    app,
    op('GET', S, {
      tag: TAG,
      permission: 'READ_SAVINGSACCOUNT',
      response: 'list',
      query: {
        offset: { description: 'Desplazamiento' },
        limit: { description: 'Tamaño de página' },
        orderBy: { description: 'Campo de orden' },
        sortOrder: { description: 'ASC | DESC' },
        externalId: { description: 'Identificador externo' },
      },
    }),
    async (req) => {
      const q = query(req);
      const where = { deposit_type_enum: 100, ...(q.externalId ? { external_id: q.externalId } : {}) };
      const total = await prisma.savingsAccount.count({ where });
      const sort: 'asc' | 'desc' = (q.sortOrder ?? 'ASC').toUpperCase() === 'DESC' ? 'desc' : 'asc';
      const orderBy: Record<string, 'asc' | 'desc'> =
        q.orderBy && ['id', 'account_no', 'accountNo', 'submittedon_date'].includes(q.orderBy)
          ? { [q.orderBy === 'accountNo' ? 'account_no' : q.orderBy]: sort }
          : { id: sort as 'asc' | 'desc' };
      const rows = await prisma.savingsAccount.findMany({
        where,
        orderBy,
        skip: Number(q.offset ?? 0) || 0,
        take: q.limit ? Number(q.limit) : undefined,
      });
      return {
        totalFilteredRecords: total,
        pageItems: await Promise.all(rows.map((a) => accountJson(prisma, a))),
      };
    },
  );

  route(
    app,
    op('POST', S, { tag: TAG, permission: 'CREATE_SAVINGSACCOUNT', response: 'command' }),
    async (req) => {
      const b = body(req);
      validate(b, SAVINGS_SUBMIT);
      return prisma.$transaction(async (db) => {
        const a = await submitAccount(db, 'savings', b, userId(req));
        return { officeId: 1, clientId: a.client_id, groupId: a.group_id, savingsId: a.id, resourceId: a.id };
      });
    },
  );

  route(app, op('GET', `${S}/template`, { tag: TAG, permission: 'READ_SAVINGSACCOUNT' }), async (req) => {
    const q = query(req);
    const client = q.clientId ? await loadClient(prisma, Number(q.clientId)) : null;
    const group = q.groupId ? await loadGroup(prisma, Number(q.groupId)) : null;
    const products = await prisma.savingsProduct.findMany({ where: { deposit_type_enum: 100 } });
    const staff = await prisma.extStaff.findMany({ where: { is_active: true } });
    const charges = await prisma.extCharge.findMany({
      where: { charge_applies_to_enum: 2, is_active: true },
    });
    const out: Record<string, unknown> = {
      clientId: client?.id ?? null,
      clientName: client?.display_name ?? null,
      groupId: group?.id ?? null,
      groupName: group?.name ?? null,
      productOptions: products.map((p) => ({ id: p.id, name: p.name })),
      fieldOfficerOptions: staff.map((s) => ({ id: s.id, displayName: s.display_name, isLoanOfficer: true })),
      chargeOptions: charges.map(chargeDefJson),
      currencyOptions: currencyOptions(),
    };
    if (q.productId)
      Object.assign(out, {
        product: await productJson(prisma, await loadProduct(prisma, Number(q.productId), 'savings')),
      });
    return out;
  });

  const byId = (req: FastifyRequest) => (db: Tx) => loadAccount(db, pathId(req, 'accountId'), 'savings');
  const byExt = (req: FastifyRequest) => (db: Tx) => accountByExternalId(db, pathStr(req, 'externalId'));
  const perm = cmdPermission(SAVINGS_COMMANDS, 'UPDATE_SAVINGSACCOUNT');
  const upPerm = (req: FastifyRequest) =>
    command(req).toLowerCase() === 'updatewithholdtax'
      ? 'UPDATEWITHHOLDTAX_SAVINGSACCOUNT'
      : 'UPDATE_SAVINGSACCOUNT';
  const q = {
    associations: { description: 'all | transactions | charges' },
    chargeStatus: { description: 'all | active | inactive' },
  };

  route(
    app,
    op('GET', `${S}/{accountId}`, { tag: TAG, permission: 'READ_SAVINGSACCOUNT', query: q }),
    async (req) => retrieve(req, await byId(req)(prisma)),
  );
  route(
    app,
    op('PUT', `${S}/{accountId}`, { tag: TAG, permission: upPerm, response: 'command' }),
    async (req) => update(req, byId(req)),
  );
  route(
    app,
    op('POST', `${S}/{accountId}`, {
      tag: TAG,
      permission: perm,
      response: 'command',
      query: { command: { description: 'Orden', enum: Object.keys(SAVINGS_COMMANDS) } },
    }),
    async (req) => runCommand(req, byId(req)),
  );
  route(
    app,
    op('DELETE', `${S}/{accountId}`, { tag: TAG, permission: 'DELETE_SAVINGSACCOUNT', response: 'command' }),
    async (req) => remove(byId(req)),
  );

  route(
    app,
    op('GET', `${S}/external-id/{externalId}`, { tag: TAG, permission: 'READ_SAVINGSACCOUNT', query: q }),
    async (req) => retrieve(req, await byExt(req)(prisma)),
  );
  route(
    app,
    op('PUT', `${S}/external-id/{externalId}`, { tag: TAG, permission: upPerm, response: 'command' }),
    async (req) => update(req, byExt(req)),
  );
  route(
    app,
    op('POST', `${S}/external-id/{externalId}`, { tag: TAG, permission: perm, response: 'command' }),
    async (req) => runCommand(req, byExt(req)),
  );
  route(
    app,
    op('DELETE', `${S}/external-id/{externalId}`, {
      tag: TAG,
      permission: 'DELETE_SAVINGSACCOUNT',
      response: 'command',
    }),
    async (req) => remove(byExt(req)),
  );

  // ------------------------------------------------------------------ GSIM (GroupSavingsIndividualMonitoring)
  route(
    app,
    op('POST', `${S}/gsim`, { tag: 'GSIM', permission: 'CREATE_GSIMACCOUNT', response: 'command' }),
    async (req) => {
      const b = body(req);
      const list = Array.isArray(b.clientArray) ? (b.clientArray as Body[]) : [];
      if (!list.length)
        throw businessValidation(
          'validation.msg.gsim.clientArray.cannot.be.blank',
          'The parameter `clientArray` is mandatory.',
          'clientArray',
        );
      const items = list.map((x) => {
        const { isGSIM, isParentAccount, ...rest } = x;
        void isGSIM;
        void isParentAccount;
        validate(rest, SAVINGS_SUBMIT);
        return rest;
      });
      return prisma.$transaction(async (db) => {
        const groupId = int(items[0], 'groupId');
        if (!groupId)
          throw businessValidation(
            'validation.msg.gsim.groupId.cannot.be.blank',
            'The parameter `groupId` is mandatory.',
            'groupId',
          );
        await loadGroup(db, groupId);
        const g = await db.gsimAccounts.create({
          data: {
            group_id: groupId,
            account_number: `GSIM-${Date.now()}`,
            parent_deposit: 0,
            child_accounts_count: items.length,
            accepting_child: true,
            savings_status_id: AccountStatus.SUBMITTED,
            application_id: null,
          },
        });
        await db.gsimAccounts.update({
          where: { id: g.id },
          data: { account_number: String(g.id).padStart(9, '0') },
        });
        const ids: number[] = [];
        for (const it of items)
          ids.push((await submitAccount(db, 'savings', it, userId(req), { gsimId: g.id })).id);
        return { officeId: 1, groupId, gsimId: g.id, savingsId: ids[0], resourceId: ids[0] };
      });
    },
  );
  const gsimChildren = async (db: Tx, gsimId: number) => {
    const g = gsimId > 0 ? await db.gsimAccounts.findUnique({ where: { id: gsimId } }) : null;
    if (!g)
      throw notFound(
        'error.msg.gsim.account.id.invalid',
        `GSIM account with identifier ${gsimId} does not exist`,
      );
    return { g, children: await db.savingsAccount.findMany({ where: { gsim_id: gsimId } }) };
  };
  route(
    app,
    op('PUT', `${S}/gsim/{parentAccountId}`, {
      tag: 'GSIM',
      permission: 'UPDATE_GSIMACCOUNT',
      response: 'command',
    }),
    async (req) => {
      const b = body(req);
      validate(b, SAVINGS_UPDATE);
      return prisma.$transaction(async (db) => {
        const { g, children } = await gsimChildren(db, pathId(req, 'parentAccountId'));
        const changes: Record<string, unknown> = {};
        for (const c of children) Object.assign(changes, await modifyAccount(db, 'savings', c, b));
        return { gsimId: g.id, resourceId: g.id, changes };
      });
    },
  );
  const GSIM_PERM: Record<string, string> = {
    approve: 'APPROVE_GSIMACCOUNT',
    undoapproval: 'APPROVALUNDO_GSIMACCOUNT',
    reject: 'REJECT_GSIMACCOUNT',
    activate: 'ACTIVATE_GSIMACCOUNT',
    close: 'CLOSE_GSIMACCOUNT',
  };
  route(
    app,
    op('POST', `${S}/gsimcommands/{parentAccountId}`, {
      tag: 'GSIM',
      permission: (req) => GSIM_PERM[command(req).toLowerCase()] ?? 'UPDATE_GSIMACCOUNT',
      response: 'command',
    }),
    async (req) => {
      const cmd = command(req).toLowerCase();
      const def = GSIM_PERM[cmd] ? SAVINGS_COMMANDS[cmd] : null;
      if (!def) throw unsupportedQuery('command', command(req));
      const b = body(req);
      if (def.validation) validate(b, def.validation);
      return prisma.$transaction(async (db) => {
        const { g, children } = await gsimChildren(db, pathId(req, 'parentAccountId'));
        for (const c of children) await def.run(db, c, { withdrawBalance: true, ...b }, req);
        const after = await db.savingsAccount.findMany({ where: { gsim_id: g.id } });
        await db.gsimAccounts.update({
          where: { id: g.id },
          data: { savings_status_id: after[0]?.status_enum ?? g.savings_status_id },
        });
        return { gsimId: g.id, resourceId: g.id, changes: { status: after[0]?.status_enum } };
      });
    },
  );

  route(
    app,
    op('GET', '/v1/internal/savingsaccounts/status/{statusId}', {
      tag: 'Consultas internas',
      permission: 'READ_SAVINGSACCOUNT',
      response: 'list',
    }),
    async (req) => {
      const status = pathId(req, 'statusId');
      const rows = await prisma.savingsAccount.findMany({
        where: { status_enum: status },
        select: { id: true },
        orderBy: { id: 'asc' },
      });
      return rows.map((r) => r.id);
    },
  );
}

export { emit };
