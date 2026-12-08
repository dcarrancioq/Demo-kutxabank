/** Fechas de negocio: ISO yyyy-mm-dd internamente; entrada/salida con el formato `dateFormat` + `locale` del AS-IS. */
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
const SHORT = MONTHS.map((m) => m.slice(0, 3));

export const today = (): string => new Date().toISOString().slice(0, 10);

const pad = (n: number) => String(n).padStart(2, '0');
export const iso = (y: number, m: number, d: number) => `${y}-${pad(m)}-${pad(d)}`;

/** Interpreta una fecha con un patrón Java tipo `dd MMMM yyyy`, `yyyy-MM-dd` o `dd MMMM` (sin año). Devuelve null si no encaja. */
export function parseDate(value: unknown, format = 'dd MMMM yyyy'): string | null {
  if (Array.isArray(value) && value.length === 3)
    return iso(Number(value[0]), Number(value[1]), Number(value[2]));
  if (typeof value !== 'string' || !value.trim()) return null;
  const tokens = format.match(/(dd|d|MMMM|MMM|MM|M|yyyy|yy|[^dMy]+)/g) ?? [];
  let re = '^';
  const order: string[] = [];
  for (const t of tokens) {
    if (/^d+$/.test(t)) {
      re += '(\\d{1,2})';
      order.push('d');
    } else if (t === 'MMMM') {
      re += '([A-Za-z]+)';
      order.push('MMMM');
    } else if (t === 'MMM') {
      re += '([A-Za-z]{3})';
      order.push('MMM');
    } else if (/^M+$/.test(t)) {
      re += '(\\d{1,2})';
      order.push('M');
    } else if (t === 'yyyy') {
      re += '(\\d{4})';
      order.push('y');
    } else if (t === 'yy') {
      re += '(\\d{2})';
      order.push('yy');
    } else re += t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }
  const m = new RegExp(re + '$', 'i').exec(value.trim());
  if (!m) return null;
  let d = 1,
    mo = 1,
    y = 2000;
  order.forEach((k, i) => {
    const v = m[i + 1];
    if (k === 'd') d = Number(v);
    if (k === 'M') mo = Number(v);
    if (k === 'MMMM') mo = MONTHS.findIndex((x) => x.toLowerCase() === v.toLowerCase()) + 1;
    if (k === 'MMM') mo = SHORT.findIndex((x) => x.toLowerCase() === v.toLowerCase()) + 1;
    if (k === 'y') y = Number(v);
    if (k === 'yy') y = 2000 + Number(v);
  });
  if (mo < 1 || mo > 12 || d < 1 || d > daysInMonth(y, mo)) return null;
  return iso(y, mo, d);
}

export const daysInMonth = (y: number, m: number) => new Date(Date.UTC(y, m, 0)).getUTCDate();
const toUtc = (s: string) =>
  Date.UTC(Number(s.slice(0, 4)), Number(s.slice(5, 7)) - 1, Number(s.slice(8, 10)));
const fromUtc = (t: number) => new Date(t).toISOString().slice(0, 10);
export const addDays = (s: string, n: number) => fromUtc(toUtc(s) + n * 86400000);
export const daysBetween = (a: string, b: string) => Math.round((toUtc(b) - toUtc(a)) / 86400000);
export function addMonths(s: string, n: number) {
  const y = Number(s.slice(0, 4));
  const m = Number(s.slice(5, 7)) - 1 + n;
  const ny = y + Math.floor(m / 12);
  const nm = (((m % 12) + 12) % 12) + 1;
  return iso(ny, nm, Math.min(Number(s.slice(8, 10)), daysInMonth(ny, nm)));
}
export const addPeriod = (s: string, n: number, freq: number) =>
  freq === 0
    ? addDays(s, n)
    : freq === 1
      ? addDays(s, 7 * n)
      : freq === 2
        ? addMonths(s, n)
        : addMonths(s, 12 * n);
export const firstOfNextMonth = (s: string) =>
  addMonths(iso(Number(s.slice(0, 4)), Number(s.slice(5, 7)), 1), 1);
/** Representación de fecha del AS-IS en JSON: [año, mes, día]. */
export const asArray = (s: string | null | undefined) =>
  s ? [Number(s.slice(0, 4)), Number(s.slice(5, 7)), Number(s.slice(8, 10))] : null;
export const formatDate = (s: string, format = 'dd MMMM yyyy') =>
  format
    .replace('yyyy', s.slice(0, 4))
    .replace('MMMM', MONTHS[Number(s.slice(5, 7)) - 1])
    .replace('dd', s.slice(8, 10));
