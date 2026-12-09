const nf = (d = 2) => new Intl.NumberFormat('es-ES', { minimumFractionDigits: 0, maximumFractionDigits: d });
export const num = (v: number | null | undefined, d = 2) => (v == null ? '—' : nf(d).format(v));
export const pct = (v: number | null | undefined) => (v == null ? '—' : `${nf(2).format(v)} %`);
export const money = (v: number | null | undefined, ccy = 'EUR') =>
  v == null
    ? '—'
    : new Intl.NumberFormat('es-ES', { style: 'currency', currency: ccy, maximumFractionDigits: 0 }).format(
        v,
      );
export const date = (v: string | null | undefined) =>
  v
    ? new Intl.DateTimeFormat('es-ES', { day: '2-digit', month: 'short', year: 'numeric' }).format(
        new Date(v),
      )
    : '—';
export const compact = (v: number) =>
  new Intl.NumberFormat('es-ES', { notation: 'compact', maximumFractionDigits: 1 }).format(v);
