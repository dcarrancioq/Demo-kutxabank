import { z } from 'zod';
import {
  AccountingRuleType,
  AccountNumberPrefixType,
  AmortizationMethod,
  ChargeAppliesTo,
  ChargeCalculationType,
  ChargePaymentMode,
  ChargeTimeType,
  CHARGE_TIME_BY_APPLIES_TO,
  DaysInMonthType,
  DaysInYearType,
  EntityAccountType,
  GLAccountType,
  InterestCalculationPeriodMethod,
  InterestMethod,
  PeriodFrequencyType,
  PREFIXES_BY_ACCOUNT_TYPE,
  RateAppliesTo,
  TransactionProcessingStrategy,
  WorkingCapitalAmortizationType,
  ids,
  type EnumOption,
} from './enums';

const oneOf = (options: EnumOption[]) => z.literal(ids(options) as [number, ...number[]]);
const text = (max: number) => z.string().trim().min(1).max(max);
const optText = (max: number) => z.string().trim().max(max).optional().nullable();
const isoDate = z.iso.date();
const money = z.number().positive();
const moneyOrZero = z.number().nonnegative();
const currency = z.string().trim().length(3).toUpperCase();

type Ctx = z.core.$RefinementCtx;
export const fail = (ctx: Ctx, path: string, code: string, message: string) =>
  ctx.addIssue({ code: 'custom', path: [path], message, params: { code } });

/** min ≤ valor ≤ max (APP-006-VAL-0291/0292, WorkingCapitalLoanProductDataValidator). */
const minDefaultMax = (ctx: Ctx, v: Record<string, unknown>, min: string, def: string, max: string) => {
  const lo = v[min] as number | null | undefined;
  const mid = v[def] as number | null | undefined;
  const hi = v[max] as number | null | undefined;
  if (lo != null && hi != null && lo > hi)
    fail(ctx, min, 'must.be.less.than.or.equal.to.max', `${min} debe ser ≤ ${max}`);
  if (mid != null && lo != null && mid < lo)
    fail(ctx, def, 'must.be.greater.than.or.equal.to.min', `${def} debe ser ≥ ${min}`);
  if (mid != null && hi != null && mid > hi)
    fail(ctx, def, 'must.be.less.than.or.equal.to.max', `${def} debe ser ≤ ${max}`);
};

// ---------------------------------------------------------------- Fondos (FR-009)
export const FundInput = z
  .object({ name: text(100), externalId: optText(100) })
  .meta({ id: 'FundInput', description: 'Fondo (m_fund). APP-013-FR-0024/0025' });

// ---------------------------------------------------------------- Tipos (FR-007)
export const RateInput = z
  .object({
    name: text(250),
    percentage: z.number().nonnegative(),
    productApply: oneOf(RateAppliesTo),
    active: z.boolean().default(true),
  })
  .meta({ id: 'RateInput', description: 'Tipo (m_rate). APP-013-FR-0026/0027' });

// ---------------------------------------------------------------- Tipos flotantes (FR-011)
export const FloatingRatePeriodInput = z.object({
  fromDate: isoDate,
  interestRate: z.number().nonnegative(),
  isDifferentialToBaseLendingRate: z.boolean().default(false),
});
const floatingRateBase = z.object({
  name: text(200),
  isBaseLendingRate: z.boolean().default(false),
  isActive: z.boolean().default(true),
  ratePeriods: z.array(FloatingRatePeriodInput).default([]),
});
const floatingRateRules = (v: z.infer<typeof floatingRateBase>, ctx: Ctx) => {
  const seen = new Set<string>();
  v.ratePeriods.forEach((p) => {
    if (seen.has(p.fromDate))
      fail(
        ctx,
        'ratePeriods',
        'error.msg.floatingrates.duplicate.active.fromdate',
        `Periodo duplicado ${p.fromDate}`,
      );
    seen.add(p.fromDate);
  });
};
export const FloatingRateInput = floatingRateBase.superRefine(floatingRateRules).meta({
  id: 'FloatingRateInput',
  description: 'Tipo flotante y periodos (m_floating_rates, m_floating_rates_periods)',
});

// ---------------------------------------------------------------- Impuestos (FR-004)
const taxComponentBase = z.object({
  name: text(50),
  percentage: z.number().positive().max(100),
  debitAccountType: oneOf(GLAccountType).optional().nullable(),
  debitAccountId: z.int().positive().optional().nullable(),
  creditAccountType: oneOf(GLAccountType).optional().nullable(),
  creditAccountId: z.int().positive().optional().nullable(),
  startDate: isoDate.optional(),
});
const taxComponentRules = (v: z.infer<typeof taxComponentBase>, ctx: Ctx) => {
  for (const side of ['debit', 'credit'] as const) {
    const type = v[`${side}AccountType`];
    const id = v[`${side}AccountId`];
    if (type != null && id == null)
      fail(
        ctx,
        `${side}AccountId`,
        'cannot.be.blank',
        `${side}AccountId es obligatorio si se informa el tipo`,
      );
    if (id != null && type == null)
      fail(
        ctx,
        `${side}AccountType`,
        'cannot.be.blank',
        `${side}AccountType es obligatorio si se informa la cuenta`,
      );
  }
};
export const TaxComponentInput = taxComponentBase.superRefine(taxComponentRules).meta({
  id: 'TaxComponentInput',
  description: 'Componente de impuesto (m_tax_component). APP-013-FR-0030',
});
export const TaxComponentUpdate = z
  .object({
    name: text(50).optional(),
    percentage: z.number().positive().max(100).optional(),
    startDate: isoDate.optional(),
  })
  .meta({
    id: 'TaxComponentUpdate',
    description: 'Actualización con histórico (m_tax_component_history). APP-013-FR-0032',
  });

export const TaxGroupMappingInput = z.object({
  id: z.int().positive().optional(),
  taxComponentId: z.int().positive(),
  startDate: isoDate.optional(),
  endDate: isoDate.optional(),
});
export const TaxGroupInput = z
  .object({ name: text(50), taxComponents: z.array(TaxGroupMappingInput).min(1) })
  .superRefine((v, ctx) => {
    v.taxComponents.forEach((m) => {
      if (m.id == null && m.endDate)
        fail(
          ctx,
          'endDate',
          'not.supported.for.new.association',
          'Una asociación nueva no admite fecha de fin',
        );
      if (m.startDate && m.endDate && m.endDate <= m.startDate)
        fail(ctx, 'endDate', 'must.be.after.start.date', 'La fecha de fin debe ser posterior a la de inicio');
    });
  })
  .meta({
    id: 'TaxGroupInput',
    description: 'Grupo de impuestos (m_tax_group, m_tax_group_mappings). APP-013-FR-0031/0033',
  });

// ---------------------------------------------------------------- Cargos (FR-006)
const chargeBase = z.object({
  name: text(100),
  currencyCode: currency,
  chargeAppliesTo: oneOf(ChargeAppliesTo),
  chargeTimeType: oneOf(ChargeTimeType),
  chargeCalculationType: oneOf(ChargeCalculationType),
  chargePaymentMode: oneOf(ChargePaymentMode).optional().nullable(),
  amount: money,
  penalty: z.boolean().default(false),
  active: z.boolean().default(true),
  minCap: moneyOrZero.optional().nullable(),
  maxCap: moneyOrZero.optional().nullable(),
  feeInterval: z.int().positive().optional().nullable(),
  feeFrequency: oneOf(PeriodFrequencyType).optional().nullable(),
  taxGroupId: z.int().positive().optional().nullable(),
});
export const chargeRules = (v: z.infer<typeof chargeBase>, ctx: Ctx) => {
  const allowed = CHARGE_TIME_BY_APPLIES_TO[v.chargeAppliesTo] ?? [];
  if (!allowed.includes(v.chargeTimeType))
    fail(
      ctx,
      'chargeTimeType',
      'not.allowed.for.charge.applies.to',
      'Momento de cobro no válido para el ámbito del cargo',
    );
  const isLoan = v.chargeAppliesTo === 1;
  if (isLoan && v.penalty && (v.chargeTimeType === 1 || v.chargeTimeType === 12))
    fail(
      ctx,
      'penalty',
      'error.msg.charge.due.at.disbursement.cannot.be.penalty',
      'Un cargo al desembolso no puede ser penalización',
    );
  if (isLoan && !v.penalty && v.chargeTimeType === 9)
    fail(
      ctx,
      'chargeTimeType',
      'error.msg.charge.must.be.penalty',
      'Un cargo por cuota vencida debe ser penalización',
    );
  if (v.chargeAppliesTo === 2 && v.chargeCalculationType === 2 && ![5, 16].includes(v.chargeTimeType))
    fail(
      ctx,
      'chargeCalculationType',
      'savings.charge.calculation.type.percentage.allowed.only.for.withdrawal.or.NoActivity',
      'En ahorro, el porcentaje sólo se admite para retirada o inactividad',
    );
  if (v.minCap != null && v.maxCap != null && v.minCap > v.maxCap)
    fail(ctx, 'minCap', 'must.be.less.than.or.equal.to.max', 'El mínimo debe ser ≤ máximo');
};
export const ChargeInput = chargeBase
  .superRefine(chargeRules)
  .meta({ id: 'ChargeInput', description: 'Definición de cargo (m_charge). APP-013-FR-0018/0020' });

// ---------------------------------------------------------------- Formato de número de cuenta (FR-008)
export const AccountNumberFormatInput = z
  .object({
    accountType: oneOf(EntityAccountType),
    prefixType: oneOf(AccountNumberPrefixType),
    prefixCharacter: optText(50),
  })
  .superRefine((v, ctx) => {
    if (!(PREFIXES_BY_ACCOUNT_TYPE[v.accountType] ?? []).includes(v.prefixType))
      fail(
        ctx,
        'prefixType',
        'is.not.one.of.expected.enumerations',
        'Prefijo no válido para el tipo de cuenta',
      );
    if (v.prefixType === 401 && !v.prefixCharacter)
      fail(ctx, 'prefixCharacter', 'cannot.be.blank', 'El prefijo libre requiere prefixCharacter');
  })
  .meta({
    id: 'AccountNumberFormatInput',
    description: 'Formato de número de cuenta (c_account_number_format)',
  });
export const AccountNumberFormatUpdate = z.object({
  prefixType: oneOf(AccountNumberPrefixType),
  prefixCharacter: optText(50),
});

// ---------------------------------------------------------------- Tablas de tipos de interés (FR-002)
export const ChartSlabInput = z
  .object({
    description: optText(200),
    periodType: oneOf(PeriodFrequencyType).optional().nullable(),
    fromPeriod: z.int().nonnegative().optional().nullable(),
    toPeriod: z.int().positive().optional().nullable(),
    amountRangeFrom: moneyOrZero.optional().nullable(),
    amountRangeTo: money.optional().nullable(),
    annualInterestRate: z.number().nonnegative(),
    currencyCode: currency,
  })
  .superRefine((s, ctx) => {
    if (s.fromPeriod == null && s.amountRangeFrom == null)
      fail(
        ctx,
        'fromPeriod',
        'fromperiod.or.amountRangeFrom.required',
        'Indique plazo desde o importe desde',
      );
    if (s.fromPeriod != null && s.periodType == null)
      fail(ctx, 'periodType', 'cannot.be.blank', 'periodType obligatorio');
    if (s.fromPeriod != null && s.toPeriod != null && s.fromPeriod > s.toPeriod)
      fail(ctx, 'fromPeriod', 'fromperiod.greater.than.to.period', 'El plazo desde supera al plazo hasta');
    if (s.amountRangeFrom != null && s.amountRangeTo != null && s.amountRangeFrom > s.amountRangeTo)
      fail(
        ctx,
        'amountRangeFrom',
        'amountRangeFrom.greater.than.amountRangeTo',
        'El importe desde supera al importe hasta',
      );
  })
  .meta({ id: 'ChartSlabInput', description: 'Tramo de tabla de tipos (m_interest_rate_slab)' });
export const InterestRateChartInput = z
  .object({
    name: text(100),
    description: optText(200),
    fromDate: isoDate,
    endDate: isoDate.optional().nullable(),
    isPrimaryGroupingByAmount: z.boolean().default(false),
    chartSlabs: z.array(ChartSlabInput).min(1),
  })
  .superRefine((v, ctx) => {
    if (v.endDate && v.fromDate > v.endDate)
      fail(ctx, 'fromDate', 'from.date.is.after.to.date', 'La fecha desde es posterior a la fecha hasta');
  })
  .meta({
    id: 'InterestRateChartInput',
    description: 'Tabla de tipos de interés de depósitos (m_interest_rate_chart)',
  });

// ---------------------------------------------------------------- Productos de préstamo (FR-001)
const loanProductBase = z.object({
  name: text(100),
  shortName: text(8),
  externalId: optText(100),
  description: optText(500),
  fundId: z.int().positive().optional().nullable(),
  startDate: isoDate.optional().nullable(),
  closeDate: isoDate.optional().nullable(),
  includeInBorrowerCycle: z.boolean().default(false),
  currencyCode: currency,
  digitsAfterDecimal: z.int().min(0).max(6),
  inMultiplesOf: z.int().nonnegative().optional().nullable(),
  principal: money,
  minPrincipal: money.optional().nullable(),
  maxPrincipal: money.optional().nullable(),
  numberOfRepayments: z.int().positive(),
  minNumberOfRepayments: z.int().positive().optional().nullable(),
  maxNumberOfRepayments: z.int().positive().optional().nullable(),
  repaymentEvery: z.int().positive(),
  repaymentFrequencyType: z.literal([0, 1, 2]),
  isLinkedToFloatingInterestRates: z.boolean().default(false),
  interestRatePerPeriod: moneyOrZero.optional().nullable(),
  minInterestRatePerPeriod: moneyOrZero.optional().nullable(),
  maxInterestRatePerPeriod: moneyOrZero.optional().nullable(),
  interestRateFrequencyType: z.literal([2, 3]).optional().nullable(),
  floatingRatesId: z.int().positive().optional().nullable(),
  interestRateDifferential: moneyOrZero.optional().nullable(),
  minDifferentialLendingRate: moneyOrZero.optional().nullable(),
  defaultDifferentialLendingRate: moneyOrZero.optional().nullable(),
  maxDifferentialLendingRate: moneyOrZero.optional().nullable(),
  isFloatingInterestRateCalculationAllowed: z.boolean().default(false),
  amortizationType: oneOf(AmortizationMethod),
  interestType: oneOf(InterestMethod),
  interestCalculationPeriodType: oneOf(InterestCalculationPeriodMethod),
  isInterestRecalculationEnabled: z.boolean().default(false),
  transactionProcessingStrategyCode: z.enum(TransactionProcessingStrategy as [string, ...string[]]),
  graceOnPrincipalPayment: z.int().nonnegative().optional().nullable(),
  graceOnInterestPayment: z.int().nonnegative().optional().nullable(),
  inArrearsTolerance: moneyOrZero.optional().nullable(),
  daysInYearType: oneOf(DaysInYearType),
  daysInMonthType: oneOf(DaysInMonthType),
  accountingRule: oneOf(AccountingRuleType),
  charges: z.array(z.int().positive()).default([]),
});
export type LoanProductInputT = z.infer<typeof loanProductBase>;
export const loanProductRules = (v: LoanProductInputT, ctx: Ctx) => {
  minDefaultMax(ctx, v, 'minPrincipal', 'principal', 'maxPrincipal');
  minDefaultMax(ctx, v, 'minNumberOfRepayments', 'numberOfRepayments', 'maxNumberOfRepayments');
  if (v.startDate && v.closeDate && v.closeDate < v.startDate)
    fail(
      ctx,
      'closeDate',
      'error.msg.loan.product.close.date.cannot.be.before.start.date.close.date',
      'La fecha de cierre no puede ser anterior a la de inicio',
    );
  if (v.isLinkedToFloatingInterestRates) {
    for (const p of [
      'interestRatePerPeriod',
      'minInterestRatePerPeriod',
      'maxInterestRatePerPeriod',
      'interestRateFrequencyType',
    ] as const)
      if (v[p] != null)
        fail(
          ctx,
          p,
          'not.supported.when.isLinkedToFloatingInterestRates.is.true',
          `${p} no se admite con tipo flotante`,
        );
    if (!(v.interestType === 0 && v.isInterestRecalculationEnabled))
      fail(
        ctx,
        'isLinkedToFloatingInterestRates',
        'supported.only.for.declining.balance.interest.recalculation.enabled',
        'El tipo flotante sólo se admite con saldo decreciente y recálculo de intereses',
      );
    if (v.floatingRatesId == null)
      fail(ctx, 'floatingRatesId', 'cannot.be.blank', 'floatingRatesId obligatorio');
    for (const p of [
      'interestRateDifferential',
      'minDifferentialLendingRate',
      'defaultDifferentialLendingRate',
      'maxDifferentialLendingRate',
    ] as const)
      if (v[p] == null) fail(ctx, p, 'cannot.be.blank', `${p} obligatorio`);
    minDefaultMax(
      ctx,
      v,
      'minDifferentialLendingRate',
      'defaultDifferentialLendingRate',
      'maxDifferentialLendingRate',
    );
  } else {
    if (v.interestRatePerPeriod == null)
      fail(ctx, 'interestRatePerPeriod', 'cannot.be.blank', 'interestRatePerPeriod obligatorio');
    if (v.interestRateFrequencyType == null)
      fail(ctx, 'interestRateFrequencyType', 'cannot.be.blank', 'interestRateFrequencyType obligatorio');
    for (const p of [
      'floatingRatesId',
      'minDifferentialLendingRate',
      'defaultDifferentialLendingRate',
      'maxDifferentialLendingRate',
    ] as const)
      if (v[p] != null)
        fail(
          ctx,
          p,
          'not.supported.when.isLinkedToFloatingInterestRates.is.false',
          `${p} sólo se admite con tipo flotante`,
        );
    minDefaultMax(ctx, v, 'minInterestRatePerPeriod', 'interestRatePerPeriod', 'maxInterestRatePerPeriod');
  }
};
export const LoanProductInput = loanProductBase.superRefine(loanProductRules).meta({
  id: 'LoanProductInput',
  description: 'Producto de préstamo (m_product_loan). Subconjunto principal de atributos.',
});
export const LoanProductUpdate = loanProductBase.partial().meta({ id: 'LoanProductUpdate' });

export const ProductMixInput = z
  .object({ restrictedProducts: z.array(z.int().positive()) })
  .meta({ id: 'ProductMixInput', description: 'Mezcla de productos (m_product_mix)' });

// ---------------------------------------------------------------- Capital circulante (FR-003)
const wcBase = z.object({
  name: text(100),
  shortName: text(8),
  externalId: optText(100),
  description: optText(500),
  fundId: z.int().positive().optional().nullable(),
  startDate: isoDate.optional().nullable(),
  closeDate: isoDate.optional().nullable(),
  currencyCode: currency,
  digitsAfterDecimal: z.int().min(0).max(6),
  inMultiplesOf: z.int().nonnegative().optional().nullable(),
  amortizationType: oneOf(WorkingCapitalAmortizationType),
  npvDayCount: z.int().positive(),
  principal: money,
  minPrincipal: money.optional().nullable(),
  maxPrincipal: money.optional().nullable(),
  periodPaymentRate: z.number().positive(),
  minPeriodPaymentRate: z.number().positive().optional().nullable(),
  maxPeriodPaymentRate: z.number().positive().optional().nullable(),
  discount: moneyOrZero.optional().nullable(),
  repaymentEvery: z.int().positive(),
  repaymentFrequencyType: z.literal([0, 2]),
  delinquencyGraceDays: z.int().nonnegative().optional().nullable(),
  accountingRule: oneOf(AccountingRuleType),
});
export const WorkingCapitalLoanProductInput = wcBase
  .superRefine((v, ctx) => {
    minDefaultMax(ctx, v, 'minPrincipal', 'principal', 'maxPrincipal');
    minDefaultMax(ctx, v, 'minPeriodPaymentRate', 'periodPaymentRate', 'maxPeriodPaymentRate');
    if (v.startDate && v.closeDate && v.closeDate < v.startDate)
      fail(
        ctx,
        'closeDate',
        'must.be.after.startDate',
        'La fecha de cierre no puede ser anterior a la de inicio',
      );
  })
  .meta({
    id: 'WorkingCapitalLoanProductInput',
    description: 'Producto de capital circulante (m_wc_loan_product)',
  });
export const WorkingCapitalLoanProductUpdate = wcBase
  .partial()
  .meta({ id: 'WorkingCapitalLoanProductUpdate' });

// ---------------------------------------------------------------- Productos de acciones (FR-005)
const shareBase = z.object({
  name: text(200),
  shortName: text(4),
  externalId: text(100),
  description: text(500),
  currencyCode: currency,
  digitsAfterDecimal: z.int().min(0).max(6),
  inMultiplesOf: z.int().nonnegative().optional().nullable(),
  totalShares: z.int().positive(),
  sharesIssued: z.int().nonnegative(),
  unitPrice: money,
  minimumShares: z.int().positive().optional().nullable(),
  nominalShares: z.int().positive(),
  maximumShares: z.int().positive().optional().nullable(),
  allowDividendCalculationForInactiveClients: z.boolean().default(false),
  lockinPeriodFrequency: z.int().positive().optional().nullable(),
  lockinPeriodFrequencyType: oneOf(PeriodFrequencyType).optional().nullable(),
  accountingRule: z.literal([1, 2]),
  marketPrices: z.array(z.object({ fromDate: isoDate, shareValue: money })).default([]),
});
export const ShareProductInput = shareBase
  .superRefine((v, ctx) => {
    if (v.sharesIssued > v.totalShares)
      fail(
        ctx,
        'sharesIssued',
        'sharesIssued.cannot.be.greater.than.totalNumberOfShares',
        'Emitidas > total',
      );
    if (v.minimumShares != null && v.nominalShares <= v.minimumShares)
      fail(ctx, 'nominalShares', 'must.be.greater.than.minimumShares', 'Nominal debe ser > mínimo');
    if (v.maximumShares != null && v.maximumShares <= v.nominalShares)
      fail(ctx, 'maximumShares', 'must.be.greater.than.nominalShares', 'Máximo debe ser > nominal');
  })
  .meta({
    id: 'ShareProductInput',
    description: 'Producto de acciones (m_share_product, m_share_product_market_price)',
  });
export const ShareProductUpdate = shareBase.partial().meta({ id: 'ShareProductUpdate' });

export const ShareDividendInput = z
  .object({ dividendPeriodStartDate: isoDate, dividendPeriodEndDate: isoDate, dividendAmount: money })
  .superRefine((v, ctx) => {
    if (v.dividendPeriodEndDate <= v.dividendPeriodStartDate)
      fail(ctx, 'dividendPeriodEndDate', 'must.be.after.start.date', 'El fin debe ser posterior al inicio');
  })
  .meta({
    id: 'ShareDividendInput',
    description: 'Dividendo de producto de acciones (m_share_product_dividend_pay_out)',
  });

export const IdParam = z.object({ id: z.coerce.number().int().positive() });
