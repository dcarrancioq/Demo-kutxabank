/** Utilidades de dominio compartidas: lectura de parámetros con formato AS-IS, divisas, cargadores y códigos de error. */
import { DepositType, parseDate, today } from '@f04/shared';
import type { FastifyRequest } from 'fastify';
import { prisma, type Tx } from '../db';
import { businessValidation, invalid, notFound } from '../errors';

export type Kind = 'savings' | 'fixed' | 'recurring';
export const KIND_TYPE: Record<Kind, number> = {
  savings: DepositType.SAVINGS,
  fixed: DepositType.FIXED,
  recurring: DepositType.RECURRING,
};
export const KIND_RESOURCE: Record<Kind, string> = {
  savings: 'savingsaccount',
  fixed: 'fixeddepositaccount',
  recurring: 'recurringdepositaccount',
};
export const PRODUCT_RESOURCE: Record<Kind, string> = {
  savings: 'savingsproduct',
  fixed: 'fixeddepositproduct',
  recurring: 'recurringdepositproduct',
};
export const KIND_PATH: Record<Kind, string> = {
  savings: 'savingsaccounts',
  fixed: 'fixeddepositaccounts',
  recurring: 'recurringdepositaccounts',
};
export const kindOf = (depositType: number | null | undefined): Kind =>
  depositType === 200 ? 'fixed' : depositType === 300 ? 'recurring' : 'savings';

/** Divisas de referencia (DOM-F08 es el propietario del catálogo de divisas; aquí se replican las usadas). */
export const CURRENCIES: Record<string, { name: string; displaySymbol: string }> = {
  EUR: { name: 'Euro', displaySymbol: '€' },
  USD: { name: 'US Dollar', displaySymbol: '$' },
  GBP: { name: 'Pound Sterling', displaySymbol: '£' },
  CHF: { name: 'Swiss Franc', displaySymbol: 'CHF' },
};
export const currencyData = (code: string, digits = 2, inMultiplesOf = 0) => {
  const c = CURRENCIES[code] ?? { name: code, displaySymbol: code };
  return {
    code,
    name: c.name,
    decimalPlaces: digits,
    inMultiplesOf,
    displaySymbol: c.displaySymbol,
    nameCode: `currency.${code}`,
    displayLabel: `${c.name} (${c.displaySymbol})`,
  };
};
export const currencyOptions = () => Object.keys(CURRENCIES).map((c) => currencyData(c));

export type Body = Record<string, unknown>;
export const has = (b: Body, k: string) => Object.prototype.hasOwnProperty.call(b, k) && b[k] !== undefined;
export const num = (b: Body, k: string): number | null => {
  const v = b[k];
  if (v === null || v === undefined || v === '') return null;
  const n = typeof v === 'number' ? v : Number(String(v).replace(/,/g, ''));
  return Number.isFinite(n) ? n : null;
};
export const int = (b: Body, k: string) => {
  const n = num(b, k);
  return n === null ? null : Math.trunc(n);
};
export const bool = (b: Body, k: string): boolean | null => {
  const v = b[k];
  if (v === true || v === 'true') return true;
  if (v === false || v === 'false') return false;
  return null;
};
export const str = (b: Body, k: string): string | null =>
  b[k] === null || b[k] === undefined ? null : String(b[k]);

/** Fecha de negocio enviada con `dateFormat` y `locale` (mismo contrato que el AS-IS). */
export function date(b: Body, k: string, resource: string): string | null {
  if (!has(b, k) || b[k] === null || b[k] === '') return null;
  const format = typeof b.dateFormat === 'string' ? b.dateFormat : 'dd MMMM yyyy';
  const d = parseDate(b[k], format);
  if (!d)
    throw invalid(
      resource,
      k,
      'invalid.date.format',
      `The parameter \`${k}\` is invalid based on the dateFormat: \`${format}\` and locale: \`${b.locale ?? 'en'}\` provided`,
    );
  return d;
}
export const monthDay = (b: Body, k: string): { month: number; day: number } | null => {
  if (!has(b, k) || !b[k]) return null;
  const d = parseDate(
    `${b[k]} 2000`,
    `${typeof b.monthDayFormat === 'string' ? b.monthDayFormat : 'dd MMMM'} yyyy`,
  );
  return d ? { month: Number(d.slice(5, 7)), day: Number(d.slice(8, 10)) } : null;
};

export const fail = (resource: string, param: string, code: string, message = code) =>
  businessValidation(`validation.msg.${resource}.${param}.${code}`, message, param);
export const notFuture = (d: string, resource: string, param: string) => {
  if (d > today())
    throw fail(resource, param, 'cannot.be.a.future.date', `The ${param} cannot be a future date`);
};

export const userId = (req: FastifyRequest) => req.principal?.id ?? null;
export const username = async (id: number | null | undefined) =>
  id ? ((await prisma.extAppUser.findUnique({ where: { id } }))?.username ?? null) : null;

export async function loadAccount(db: Tx, id: number, kind: Kind | null) {
  const a = id > 0 ? await db.savingsAccount.findUnique({ where: { id } }) : null;
  if (!a || (kind && a.deposit_type_enum !== KIND_TYPE[kind])) {
    if (kind === 'fixed' || kind === 'recurring')
      throw notFound(
        `error.msg.${KIND_RESOURCE[kind]}.id.invalid`,
        `Deposit account with identifier ${id} does not exist`,
      );
    throw notFound(
      'error.msg.saving.account.id.invalid',
      `Savings account with identifier ${id} does not exist`,
    );
  }
  return a;
}
export async function accountByExternalId(db: Tx, externalId: string) {
  const a = await db.savingsAccount.findFirst({
    where: { external_id: externalId, deposit_type_enum: KIND_TYPE.savings },
  });
  if (!a)
    throw notFound(
      'error.msg.saving.account.id.invalid',
      `Savings account with external identifier ${externalId} does not exist`,
    );
  return a;
}
export async function loadProduct(db: Tx, id: number, kind: Kind) {
  const p = id > 0 ? await db.savingsProduct.findUnique({ where: { id } }) : null;
  if (!p || p.deposit_type_enum !== KIND_TYPE[kind])
    throw notFound(
      `error.msg.${PRODUCT_RESOURCE[kind]}.id.invalid`,
      `${kind === 'savings' ? 'Savings' : 'Deposit'} product with identifier ${id} does not exist`,
    );
  return p;
}
export async function loadTransaction(db: Tx, accountId: number, txId: number) {
  const t = txId > 0 ? await db.savingsAccountTransaction.findUnique({ where: { id: txId } }) : null;
  if (!t || t.savings_account_id !== accountId)
    throw notFound(
      'error.msg.saving.account.trasaction.id.invalid',
      `Savings account transaction with identifier ${txId} does not exist`,
    );
  return t;
}
export async function loadClient(db: Tx, id: number) {
  const c = await db.extClient.findUnique({ where: { id } });
  if (!c) throw notFound('error.msg.client.id.invalid', `Client with identifier ${id} does not exist`);
  return c;
}
export async function loadGroup(db: Tx, id: number) {
  const g = await db.extGroup.findUnique({ where: { id } });
  if (!g) throw notFound('error.msg.group.id.invalid', `Group with identifier ${id} does not exist`);
  return g;
}
export async function loadStaff(db: Tx, id: number) {
  const s = await db.extStaff.findUnique({ where: { id } });
  if (!s) throw notFound('error.msg.staff.id.invalid', `Staff with identifier ${id} does not exist`);
  return s;
}
export const accountNo = (id: number) => String(id).padStart(9, '0');
export const round2 = (v: number, d = 2) => Math.round((v + Number.EPSILON) * 10 ** d) / 10 ** d;
