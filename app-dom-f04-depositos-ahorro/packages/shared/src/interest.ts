/**
 * Motor de interés de ahorro derivado del código AS-IS (EndOfDayBalance, DailyCompoundingPeriod,
 * MonthlyCompoundingPeriod, PostingPeriod, FixedDepositAccountInterestCalculationServiceImpl).
 * Funciones puras: sin acceso a base de datos.
 */
import { addDays, addMonths, daysBetween, iso } from './dates';

export type Movement = { date: string; amount: number };
export type InterestConfig = {
  nominalAnnualInterestRate: number;
  compoundingType: number; // 1 diario, 4 mensual, 5 trimestral, 6 semestral, 7 anual
  postingType: number; // 4 mensual, 5 trimestral, 6 semestral, 7 anual
  calculationType: number; // 1 saldo diario, 2 saldo medio diario
  daysInYear: number; // 360 | 365
  minBalanceForInterestCalculation?: number | null;
  digits?: number;
};
export type PostingPeriodResult = {
  from: string;
  to: string;
  postingDate: string;
  interest: number;
  openingBalance: number;
  closingBalance: number;
};

export const round = (v: number, digits = 2) => {
  const f = 10 ** digits;
  return Math.round((v + Number.EPSILON) * f) / f;
};

const monthsPerPeriod = (type: number) => ({ 4: 1, 5: 3, 6: 6, 7: 12 })[type] ?? 1;

/** Fin (exclusivo) del periodo que contiene `date`, alineado al calendario (mes, trimestre, semestre, año natural). */
export const periodEnd = (date: string, type: number) => {
  if (type === 1) return addDays(date, 1);
  const n = monthsPerPeriod(type);
  const y = Number(date.slice(0, 4));
  const m = Number(date.slice(5, 7)) - 1;
  const startMonth = Math.floor(m / n) * n;
  return addMonths(iso(y, startMonth + 1, 1), n);
};

/** Saldos de fin de día agrupados en tramos [desde, hasta) con saldo constante. */
export function balanceSegments(movements: Movement[], opening: number, from: string, to: string) {
  const sorted = [...movements].filter((m) => m.date < to).sort((a, b) => a.date.localeCompare(b.date));
  let balance = opening;
  for (const m of sorted) if (m.date < from) balance += m.amount;
  const segments: { from: string; to: string; balance: number }[] = [];
  let cursor = from;
  for (const m of sorted.filter((x) => x.date >= from)) {
    if (m.date > cursor) segments.push({ from: cursor, to: m.date, balance });
    if (m.date > cursor) cursor = m.date;
    balance += m.amount;
  }
  if (cursor < to) segments.push({ from: cursor, to, balance });
  return segments;
}

/** Interés de un periodo de abono aplicando el periodo de capitalización (código AS-IS EndOfDayBalance). */
export function periodInterest(
  segments: { from: string; to: string; balance: number }[],
  cfg: InterestConfig,
) {
  const r = cfg.nominalAnnualInterestRate / 100 / cfg.daysInYear;
  const min = cfg.minBalanceForInterestCalculation ?? 0;
  let compounded = 0;
  if (cfg.compoundingType === 1) {
    for (const s of segments) {
      const days = daysBetween(s.from, s.to);
      if (days <= 0 || s.balance <= 0 || s.balance < min) continue;
      compounded += (s.balance + compounded) * (Math.pow(1 + r, days) - 1);
    }
    return compounded;
  }
  // Capitalización periódica: interés simple diario dentro del subperiodo; se capitaliza al cierre de cada subperiodo.
  let pending = 0;
  let boundary = segments.length ? periodEnd(segments[0].from, cfg.compoundingType) : '';
  let avgSum = 0;
  let avgDays = 0;
  const flush = () => {
    if (cfg.calculationType === 2 && avgDays > 0) pending = (avgSum / avgDays + compounded) * r * avgDays;
    compounded += pending;
    pending = 0;
    avgSum = 0;
    avgDays = 0;
  };
  for (const seg of segments) {
    let from = seg.from;
    while (from < seg.to) {
      const to = seg.to < boundary ? seg.to : boundary;
      const days = daysBetween(from, to);
      const eligible = seg.balance > 0 && seg.balance >= min;
      if (cfg.calculationType === 2) {
        avgSum += (eligible ? seg.balance : 0) * days;
        avgDays += days;
      } else if (eligible) pending += (seg.balance + compounded) * r * days;
      from = to;
      if (from === boundary) {
        flush();
        boundary = periodEnd(boundary, cfg.compoundingType);
      }
    }
  }
  flush();
  return compounded;
}

/**
 * Periodos de abono completos entre `start` y `upTo` (incluido). Con `savings-interest-posting-current-period-end=false`
 * (valor por defecto AS-IS) el abono se fecha el primer día del periodo siguiente. Si `asOn` es true el último periodo
 * parcial se abona en `upTo` (abono a fecha, PostSavingsAccountInterestAsOnDate).
 */
export function postingPeriods(
  movements: Movement[],
  cfg: InterestConfig,
  start: string,
  upTo: string,
  asOn = false,
): PostingPeriodResult[] {
  const out: PostingPeriodResult[] = [];
  let from = start;
  let extra: Movement[] = [];
  while (true) {
    const end = periodEnd(from, cfg.postingType);
    const partial = end > upTo;
    if (partial && !(asOn && from < upTo)) break;
    const to = partial ? upTo : end;
    const all = [...movements, ...extra];
    const segs = balanceSegments(all, 0, from, to);
    const opening = segs[0]?.balance ?? 0;
    const interest = round(periodInterest(segs, cfg), cfg.digits ?? 2);
    const closing = all.filter((m) => m.date < to).reduce((a, m) => a + m.amount, 0) + interest;
    out.push({
      from,
      to,
      postingDate: to,
      interest,
      openingBalance: round(opening),
      closingBalance: round(closing),
    });
    extra = [...extra, { date: to, amount: interest }];
    if (partial) break;
    from = to;
  }
  return out;
}

/** Simulador `calculate-fd-interest` (FixedDepositAccountInterestCalculationServiceImpl.calculateInterestInternal). */
export function fdSimulatedMaturity(
  principal: number,
  annualRatePct: number,
  tenureInMonths: number,
  compoundingMonths: number,
) {
  const perAnnum = 12 / compoundingMonths;
  const n = Math.floor(tenureInMonths / compoundingMonths);
  return principal * Math.pow(1 + annualRatePct / perAnnum / 100, n);
}

/** Importe al vencimiento de un depósito: simula los abonos de interés desde la activación hasta el vencimiento. */
export function depositMaturity(movements: Movement[], cfg: InterestConfig, start: string, maturity: string) {
  const periods = postingPeriods(movements, cfg, start, maturity, true);
  const interest = round(periods.reduce((a, p) => a + p.interest, 0));
  const principal = round(movements.reduce((a, m) => a + m.amount, 0));
  return { principal, interest, maturityAmount: round(principal + interest), periods };
}

/** Tipo aplicable de una tabla de tipos por plazo (en meses) e importe. */
export function chartRate(
  slabs: {
    periodType: number | null;
    fromPeriod: number | null;
    toPeriod: number | null;
    amountRangeFrom: number | null;
    amountRangeTo: number | null;
    annualInterestRate: number;
  }[],
  periodInMonths: number,
  amount: number,
) {
  const inMonths = (v: number, t: number | null) =>
    t === 3 ? v * 12 : t === 1 ? v / 4.345 : t === 0 ? v / 30 : v;
  const hit = slabs.find(
    (s) =>
      (s.fromPeriod == null || periodInMonths >= inMonths(s.fromPeriod, s.periodType)) &&
      (s.toPeriod == null || periodInMonths <= inMonths(s.toPeriod, s.periodType)) &&
      (s.amountRangeFrom == null || amount >= s.amountRangeFrom) &&
      (s.amountRangeTo == null || amount <= s.amountRangeTo),
  );
  return hit?.annualInterestRate ?? null;
}
