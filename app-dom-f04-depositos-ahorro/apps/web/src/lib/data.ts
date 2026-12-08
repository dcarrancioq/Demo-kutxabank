import type { Account, Paged } from './types';
/** Algunas consultas heredadas devuelven lista y otras página ({ totalFilteredRecords, pageItems }). */
export const items = <T>(d: T[] | Paged<T> | null | undefined): T[] =>
  !d ? [] : Array.isArray(d) ? d : (d.pageItems ?? []);
export const KIND_PATH = {
  savings: 'savingsaccounts',
  fixed: 'fixeddepositaccounts',
  recurring: 'recurringdepositaccounts',
} as const;
export type Kind = keyof typeof KIND_PATH;
export const KIND_LABEL: Record<Kind, string> = {
  savings: 'Cuenta de ahorro',
  fixed: 'Depósito a plazo fijo',
  recurring: 'Depósito recurrente',
};
export const productName = (a: Account) => a.savingsProductName ?? a.depositProductName ?? '—';
