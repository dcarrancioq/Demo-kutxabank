// Simulación indicativa de cuadro de amortización para el diseño de producto (Product Design).
// El cálculo real del cuadro pertenece a DOM-F03 (Cumplimiento de Préstamos); esto sólo ilustra el diseño.
export type ScheduleInput = {
  principal: number;
  numberOfRepayments: number;
  annualRate: number; // %
  periodsPerYear: number;
  amortizationType: 0 | 1; // 0 principal constante, 1 cuotas constantes
  interestType: 0 | 1; // 0 saldo decreciente, 1 plano
  digits?: number;
};

export type ScheduleRow = {
  period: number;
  principal: number;
  interest: number;
  installment: number;
  balance: number;
};

const round = (n: number, d: number) => Math.round(n * 10 ** d) / 10 ** d;

export function simulateSchedule(i: ScheduleInput): ScheduleRow[] {
  const d = i.digits ?? 2;
  const n = i.numberOfRepayments;
  const r = i.annualRate / 100 / i.periodsPerYear;
  const rows: ScheduleRow[] = [];
  let balance = i.principal;
  const flatInterest = i.principal * r;
  const annuity = r === 0 ? i.principal / n : (i.principal * r) / (1 - (1 + r) ** -n);
  for (let p = 1; p <= n; p++) {
    const interest = i.interestType === 1 ? flatInterest : balance * r;
    let principal =
      i.interestType === 1 || i.amortizationType === 0
        ? i.principal / n
        : Math.min(balance, annuity - interest);
    if (p === n) principal = balance;
    balance = Math.max(0, balance - principal);
    rows.push({
      period: p,
      principal: round(principal, d),
      interest: round(interest, d),
      installment: round(principal + interest, d),
      balance: round(balance, d),
    });
  }
  return rows;
}

export const periodsPerYear = (every: number, frequencyType: number) => {
  const base = frequencyType === 0 ? 365 : frequencyType === 1 ? 52 : frequencyType === 2 ? 12 : 1;
  return base / every;
};
