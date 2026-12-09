import { describe, expect, it } from 'vitest';
import {
  AccountNumberFormatInput,
  ChargeInput,
  deploymentStatus,
  InterestRateChartInput,
  LoanProductInput,
  ShareProductInput,
  simulateSchedule,
  TaxComponentInput,
  TaxGroupInput,
  WorkingCapitalLoanProductInput,
} from '../src';

type Res = { success: boolean; error?: { issues: { params?: unknown; code: string }[] } };
const codes = (r: Res) =>
  (r.error?.issues ?? []).map((i) => (i.params as { code?: string } | undefined)?.code ?? i.code);

const loan = {
  name: 'Préstamo test',
  shortName: 'PT',
  currencyCode: 'eur',
  digitsAfterDecimal: 2,
  principal: 1000,
  minPrincipal: 500,
  maxPrincipal: 2000,
  numberOfRepayments: 12,
  repaymentEvery: 1,
  repaymentFrequencyType: 2,
  interestRatePerPeriod: 5,
  interestRateFrequencyType: 3,
  amortizationType: 1,
  interestType: 0,
  interestCalculationPeriodType: 1,
  transactionProcessingStrategyCode: 'mifos-standard-strategy',
  daysInYearType: 365,
  daysInMonthType: 30,
  accountingRule: 1,
};

describe('Cargos (DOM-F08-FR-006)', () => {
  const base = { name: 'C', currencyCode: 'EUR', chargeAppliesTo: 1, chargeCalculationType: 1, amount: 10 };
  it('APP-013-BR-0010: un cargo al desembolso no puede ser penalización', () => {
    expect(codes(ChargeInput.safeParse({ ...base, chargeTimeType: 1, penalty: true }))).toContain(
      'error.msg.charge.due.at.disbursement.cannot.be.penalty',
    );
  });
  it('APP-013-BR-0011: un cargo por cuota vencida debe ser penalización', () => {
    expect(codes(ChargeInput.safeParse({ ...base, chargeTimeType: 9 }))).toContain(
      'error.msg.charge.must.be.penalty',
    );
    expect(ChargeInput.safeParse({ ...base, chargeTimeType: 9, penalty: true }).success).toBe(true);
  });
  it('APP-013-VAL-0011: en ahorro el porcentaje sólo para retirada o inactividad', () => {
    const s = { ...base, chargeAppliesTo: 2, chargeCalculationType: 2 };
    expect(codes(ChargeInput.safeParse({ ...s, chargeTimeType: 7 }))).toContain(
      'savings.charge.calculation.type.percentage.allowed.only.for.withdrawal.or.NoActivity',
    );
    expect(ChargeInput.safeParse({ ...s, chargeTimeType: 5 }).success).toBe(true);
  });
  it('ChargeTimeType.validLoanValues(): rechaza momentos de cobro no válidos para el ámbito', () => {
    expect(codes(ChargeInput.safeParse({ ...base, chargeTimeType: 7 }))).toContain(
      'not.allowed.for.charge.applies.to',
    );
  });
});

describe('Impuestos (DOM-F08-FR-004)', () => {
  it('APP-013-VAL-0025: porcentaje > 0 y ≤ 100', () => {
    expect(TaxComponentInput.safeParse({ name: 'IVA', percentage: 0 }).success).toBe(false);
    expect(TaxComponentInput.safeParse({ name: 'IVA', percentage: 101 }).success).toBe(false);
    expect(TaxComponentInput.safeParse({ name: 'IVA', percentage: 21 }).success).toBe(true);
  });
  it('APP-013-VAL-0026/0027: tipo de cuenta y cuenta contable se informan juntos', () => {
    expect(TaxComponentInput.safeParse({ name: 'IVA', percentage: 21, creditAccountType: 2 }).success).toBe(
      false,
    );
  });
  it('APP-013-VAL-0054: una asociación nueva no admite fecha de fin', () => {
    const r = TaxGroupInput.safeParse({
      name: 'G',
      taxComponents: [{ taxComponentId: 1, endDate: '2030-01-01' }],
    });
    expect(codes(r)).toContain('not.supported.for.new.association');
  });
  it('el grupo requiere al menos un componente', () => {
    expect(TaxGroupInput.safeParse({ name: 'G', taxComponents: [] }).success).toBe(false);
  });
});

describe('Formatos de número de cuenta (DOM-F08-FR-008)', () => {
  it('el prefijo debe ser válido para el tipo de cuenta', () => {
    expect(AccountNumberFormatInput.safeParse({ accountType: 4, prefixType: 201 }).success).toBe(false);
    expect(AccountNumberFormatInput.safeParse({ accountType: 2, prefixType: 201 }).success).toBe(true);
  });
  it('el prefijo libre requiere prefixCharacter', () => {
    expect(AccountNumberFormatInput.safeParse({ accountType: 1, prefixType: 401 }).success).toBe(false);
  });
});

describe('Tablas de tipos (DOM-F08-FR-002)', () => {
  const slab = { periodType: 2, fromPeriod: 1, toPeriod: 12, annualInterestRate: 2, currencyCode: 'EUR' };
  it('fecha desde posterior a fecha hasta', () => {
    const r = InterestRateChartInput.safeParse({
      name: 'T',
      fromDate: '2030-01-02',
      endDate: '2030-01-01',
      chartSlabs: [slab],
    });
    expect(codes(r)).toContain('from.date.is.after.to.date');
  });
  it('plazo desde mayor que plazo hasta', () => {
    const r = InterestRateChartInput.safeParse({
      name: 'T',
      fromDate: '2030-01-01',
      chartSlabs: [{ ...slab, fromPeriod: 13 }],
    });
    expect(codes(r)).toContain('fromperiod.greater.than.to.period');
  });
  it('requiere plazo o importe desde', () => {
    const r = InterestRateChartInput.safeParse({
      name: 'T',
      fromDate: '2030-01-01',
      chartSlabs: [{ annualInterestRate: 1, currencyCode: 'EUR' }],
    });
    expect(codes(r)).toContain('fromperiod.or.amountRangeFrom.required');
  });
});

describe('Productos de préstamo (DOM-F08-FR-001)', () => {
  it('acepta un producto válido y normaliza la divisa', () => {
    const r = LoanProductInput.safeParse(loan);
    expect(r.success).toBe(true);
    expect(r.data?.currencyCode).toBe('EUR');
  });
  it('decimales en [0, 6]', () => {
    expect(LoanProductInput.safeParse({ ...loan, digitsAfterDecimal: 7 }).success).toBe(false);
  });
  it('mínimo ≤ valor por defecto ≤ máximo', () => {
    expect(LoanProductInput.safeParse({ ...loan, principal: 3000 }).success).toBe(false);
  });
  it('APP-006-BR-0423: cierre no anterior al inicio', () => {
    const r = LoanProductInput.safeParse({ ...loan, startDate: '2030-02-01', closeDate: '2030-01-01' });
    expect(codes(r)).toContain('error.msg.loan.product.close.date.cannot.be.before.start.date.close.date');
  });
  it('APP-006-VAL-0184/0188: tipo flotante excluye tipo fijo y exige saldo decreciente con recálculo', () => {
    const c = codes(
      LoanProductInput.safeParse({ ...loan, isLinkedToFloatingInterestRates: true, floatingRatesId: 1 }),
    );
    expect(c).toContain('not.supported.when.isLinkedToFloatingInterestRates.is.true');
    expect(c).toContain('supported.only.for.declining.balance.interest.recalculation.enabled');
  });
  it('diferenciales sólo con tipo flotante', () => {
    expect(codes(LoanProductInput.safeParse({ ...loan, minDifferentialLendingRate: 1 }))).toContain(
      'not.supported.when.isLinkedToFloatingInterestRates.is.false',
    );
  });
});

describe('Capital circulante y acciones (FR-003, FR-005)', () => {
  it('APP-008-VAL-0390: cierre posterior al inicio', () => {
    const r = WorkingCapitalLoanProductInput.safeParse({
      name: 'W',
      shortName: 'W',
      currencyCode: 'EUR',
      digitsAfterDecimal: 2,
      amortizationType: 1,
      npvDayCount: 360,
      principal: 10,
      periodPaymentRate: 5,
      repaymentEvery: 1,
      repaymentFrequencyType: 2,
      accountingRule: 1,
      startDate: '2030-02-01',
      closeDate: '2030-01-01',
    });
    expect(codes(r)).toContain('must.be.after.startDate');
  });
  it('acciones emitidas no superan el total', () => {
    const r = ShareProductInput.safeParse({
      name: 'S',
      shortName: 'S',
      externalId: 'S',
      description: 'd',
      currencyCode: 'EUR',
      digitsAfterDecimal: 2,
      totalShares: 10,
      sharesIssued: 11,
      unitPrice: 1,
      nominalShares: 1,
      accountingRule: 2,
    });
    expect(codes(r)).toContain('sharesIssued.cannot.be.greater.than.totalNumberOfShares');
  });
});

describe('Vigencia de producto y simulación indicativa', () => {
  const today = new Date('2030-06-15T00:00:00Z');
  it('estado según vigencia', () => {
    expect(deploymentStatus('2030-07-01', null, today)).toBe('SCHEDULED');
    expect(deploymentStatus('2030-01-01', '2030-06-01', today)).toBe('CLOSED');
    expect(deploymentStatus('2030-01-01', null, today)).toBe('ACTIVE');
  });
  it('cuotas constantes amortizan todo el principal', () => {
    const rows = simulateSchedule({
      principal: 12000,
      numberOfRepayments: 12,
      annualRate: 6,
      periodsPerYear: 12,
      amortizationType: 1,
      interestType: 0,
    });
    expect(rows).toHaveLength(12);
    expect(rows.at(-1)?.balance).toBe(0);
    expect(Math.abs(rows[0].installment - rows[5].installment)).toBeLessThan(0.02);
    expect(rows.reduce((s, r) => s + r.principal, 0)).toBeCloseTo(12000, 1);
  });
  it('interés plano: interés constante en cada periodo', () => {
    const rows = simulateSchedule({
      principal: 1200,
      numberOfRepayments: 12,
      annualRate: 12,
      periodsPerYear: 12,
      amortizationType: 1,
      interestType: 1,
    });
    expect(new Set(rows.map((r) => r.interest)).size).toBe(1);
  });
});
