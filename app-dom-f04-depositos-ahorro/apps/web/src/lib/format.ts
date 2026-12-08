const nf = (d = 2) =>
  new Intl.NumberFormat('es-ES', { minimumFractionDigits: d === 0 ? 0 : 2, maximumFractionDigits: d });
export const num = (v: number | null | undefined, d = 2) => (v == null ? '—' : nf(d).format(v));
export const pct = (v: number | null | undefined) =>
  v == null ? '—' : `${new Intl.NumberFormat('es-ES', { maximumFractionDigits: 2 }).format(v)} %`;
export const money = (v: number | null | undefined, ccy = 'EUR') =>
  v == null ? '—' : new Intl.NumberFormat('es-ES', { style: 'currency', currency: ccy }).format(v);
export const compact = (v: number) =>
  new Intl.NumberFormat('es-ES', { notation: 'compact', maximumFractionDigits: 1 }).format(v);
/** Fecha de la API ([y, m, d] o yyyy-mm-dd) en formato corto español. */
export const date = (v: number[] | string | null | undefined) => {
  if (!v || (Array.isArray(v) && v.length < 3)) return '—';
  const d = Array.isArray(v) ? new Date(Date.UTC(v[0], v[1] - 1, v[2])) : new Date(v);
  return new Intl.DateTimeFormat('es-ES', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(d);
};
export const isoOf = (v: number[] | null | undefined) =>
  v && v.length >= 3 ? `${v[0]}-${String(v[1]).padStart(2, '0')}-${String(v[2]).padStart(2, '0')}` : null;

const TX_ES: Record<number, string> = {
  1: 'Ingreso',
  2: 'Reintegro',
  3: 'Abono de intereses',
  4: 'Comisión de reintegro',
  5: 'Cuota anual',
  6: 'Condonación de cargo',
  7: 'Pago de cargo',
  18: 'Retención fiscal',
  20: 'Retención de importe',
  21: 'Liberación de retención',
};
/** Tipo de movimiento (SavingsAccountTransactionType) en lenguaje de negocio. */
export const txLabel = (t: { id: number; value: string }) => TX_ES[t.id] ?? t.value;
