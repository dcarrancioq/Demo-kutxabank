const MONTHS = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];
/** Fecha en formato Fineract «dd MMMM yyyy» (locale en). */
export const fmt = (d: Date) =>
  `${String(d.getUTCDate()).padStart(2, '0')} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
export const today = () => {
  const n = new Date();
  return new Date(Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()));
};
export const addDays = (d: Date, n: number) => new Date(d.getTime() + n * 86_400_000);
export const addMonths = (d: Date, n: number) => {
  const x = new Date(d);
  x.setUTCMonth(x.getUTCMonth() + n);
  return x;
};
export const T = (offsetDays = 0) => fmt(addDays(today(), offsetDays));
export const DF = { dateFormat: 'dd MMMM yyyy', locale: 'en' } as const;
