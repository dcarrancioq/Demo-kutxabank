/** Reglas comunes de productos de ahorro y depósito (SavingsProduct, FixedDepositProduct, RecurringDepositProduct). */
import {
  accountingRule,
  calcType,
  chargeCalc,
  chargeTime,
  compounding,
  daysInYear,
  periodFrequency,
  posting,
  preClosurePenalOn,
  parseDate,
} from '@f04/shared';
import type { Tx } from '../db';
import { dataIntegrity, notFound } from '../errors';
import { currencyOptions, KIND_TYPE, PRODUCT_RESOURCE, fail, num, type Body, type Kind } from './common';
import { chargeDefJson } from './serialize';

const DUPLICATE: Record<Kind, string> = {
  savings: 'product.savings',
  fixed: 'fixeddepositproduct',
  recurring: 'recurringdepositproduct',
};

/** Nombre y nombre corto únicos en m_savings_product (restricciones sp_unq_name / sp_unq_short_name del AS-IS). */
export async function assertUniqueNames(db: Tx, kind: Kind, b: Body, excludeId = 0) {
  if (
    typeof b.name === 'string' &&
    (await db.savingsProduct.findFirst({ where: { name: b.name, id: { not: excludeId } } }))
  )
    throw dataIntegrity(
      `error.msg.${DUPLICATE[kind]}.duplicate.name`,
      `Savings product with name \`${b.name}\` already exists`,
      'name',
    );
  if (
    typeof b.shortName === 'string' &&
    (await db.savingsProduct.findFirst({ where: { short_name: b.shortName, id: { not: excludeId } } }))
  )
    throw dataIntegrity(
      `error.msg.${DUPLICATE[kind]}.duplicate.short.name`,
      `Savings product with short name \`${b.shortName}\` already exists`,
      'shortName',
    );
}

/** Cargos del producto (m_savings_product_charge). El catálogo de cargos pertenece a DOM-F08. */
export async function linkCharges(db: Tx, productId: number, charges: unknown) {
  if (!Array.isArray(charges)) return;
  await db.savingsProductCharge.deleteMany({ where: { savings_product_id: productId } });
  for (const c of charges) {
    const id = Number((c as { id?: unknown })?.id);
    const def = Number.isInteger(id) && id > 0 ? await db.extCharge.findUnique({ where: { id } }) : null;
    if (!def) throw notFound('error.msg.charge.id.invalid', `Charge with identifier ${id} does not exist`);
    await db.savingsProductCharge.create({ data: { savings_product_id: productId, charge_id: id } });
  }
}

const toMonths = (v: number, type: number | null) =>
  type === 3 ? v * 12 : type === 1 ? v / 4.345 : type === 0 ? v / 30 : v;

/** FixedDepositProduct/RecurringDepositProduct.validateDomainRules. */
export function depositProductRules(
  kind: Kind,
  t: { min: number | null; minType: number | null; max: number | null; maxType: number | null },
  hasCharts: boolean,
  rate: number | null,
) {
  const res = PRODUCT_RESOURCE[kind];
  if (t.min !== null && t.max !== null && toMonths(t.max, t.maxType) < toMonths(t.min, t.minType))
    throw fail(
      res,
      'maxDepositTerm',
      'max.term.lessthan.min.term',
      'Max deposit term should be greater than min deposit term',
    );
  if (!hasCharts && rate === null)
    throw fail(
      res,
      'nominalAnnualInterestRate',
      'interest.chart.or.nominal.interest.rate.required',
      'Interest chart or nominal interest rate is required',
    );
}

export function depositAmountRules(kind: Kind, b: Body) {
  const res = PRODUCT_RESOURCE[kind];
  const min = num(b, 'minDepositAmount');
  const max = num(b, 'maxDepositAmount');
  const amt = num(b, 'depositAmount');
  if (min !== null && max !== null && max < min)
    throw fail(
      res,
      'maxDepositAmount',
      'is.less.than.min',
      'Max deposit amount is less than min deposit amount',
    );
  if (amt !== null && ((min !== null && amt < min) || (max !== null && amt > max)))
    throw fail(
      res,
      'depositAmount',
      'amount.is.not.within.min.max.range',
      'Deposit amount is not within min and max amount range',
    );
}

/** Tablas de tipos (chart + slabs). Se guardan en el adaptador del catálogo de tipos (DOM-F08) y se enlazan al producto. */
export async function saveCharts(db: Tx, productId: number, charts: unknown, currency: string, b: Body) {
  if (!Array.isArray(charts)) return;
  const links = await db.depositProductInterestRateChart.findMany({
    where: { deposit_product_id: productId },
  });
  const ids = links.map((l) => l.interest_rate_chart_id);
  await db.extInterestRateSlab.deleteMany({ where: { interest_rate_chart_id: { in: ids } } });
  await db.depositProductInterestRateChart.deleteMany({ where: { deposit_product_id: productId } });
  await db.extInterestRateChart.deleteMany({ where: { id: { in: ids } } });
  for (const raw of charts as Body[]) {
    const fmt = (raw.dateFormat as string) ?? (b.dateFormat as string) ?? 'dd MMMM yyyy';
    const chart = await db.extInterestRateChart.create({
      data: {
        name: (raw.name as string) ?? null,
        description: (raw.description as string) ?? null,
        from_date: parseDate(raw.fromDate, fmt) ?? '1970-01-01',
        end_date: raw.endDate ? parseDate(raw.endDate, fmt) : null,
        is_primary_grouping_by_amount: raw.isPrimaryGroupingByAmount === true,
      },
    });
    await db.depositProductInterestRateChart.create({
      data: { deposit_product_id: productId, interest_rate_chart_id: chart.id },
    });
    for (const s of (Array.isArray(raw.chartSlabs) ? raw.chartSlabs : []) as Body[]) {
      const fromPeriod = num(s, 'fromPeriod');
      const toPeriod = num(s, 'toPeriod');
      if (fromPeriod !== null && toPeriod !== null && toPeriod < fromPeriod)
        throw fail(
          'interestratechartslab',
          'toPeriod',
          'to.period.should.be.greater.than.from.period',
          'To period should be greater than from period',
        );
      await db.extInterestRateSlab.create({
        data: {
          interest_rate_chart_id: chart.id,
          description: (s.description as string) ?? null,
          period_type_enum: num(s, 'periodType'),
          from_period: fromPeriod,
          to_period: toPeriod,
          amount_range_from: num(s, 'amountRangeFrom'),
          amount_range_to: num(s, 'amountRangeTo'),
          annual_interest_rate: num(s, 'annualInterestRate') ?? 0,
          currency_code: currency,
        },
      });
    }
  }
}

export async function productTemplate(db: Tx, kind: Kind) {
  const charges = await db.extCharge.findMany({ where: { charge_applies_to_enum: 2, is_active: true } });
  const base = {
    currencyOptions: currencyOptions(),
    interestCompoundingPeriodTypeOptions: compounding.options(),
    interestPostingPeriodTypeOptions: posting.options(),
    interestCalculationTypeOptions: calcType.options(),
    interestCalculationDaysInYearTypeOptions: daysInYear.options(),
    lockinPeriodFrequencyTypeOptions: periodFrequency.options(),
    withdrawalFeeTypeOptions: chargeCalc.options(),
    accountingRuleOptions: accountingRule.options(),
    chargeOptions: charges.map(chargeDefJson),
    chargeTimeTypeOptions: chargeTime.options(),
    accountingMappingOptions: { note: 'Las cuentas contables pertenecen a DOM-F07 Contabilidad Financiera' },
    taxGroupOptions: [],
    depositType: KIND_TYPE[kind],
  };
  if (kind === 'savings') return base;
  return {
    ...base,
    periodFrequencyTypeOptions: periodFrequency.options(),
    preClosurePenalInterestOnTypeOptions: preClosurePenalOn.options(),
    chartTemplate: { periodTypes: periodFrequency.options(), currencyOptions: currencyOptions() },
  };
}
