/** Correspondencia parámetro de la API ↔ columna observada en las tablas DOM-F04 (mismos nombres que el AS-IS). */
import { bool, has, num, str, type Body } from './common';

export type FieldType = 'num' | 'int' | 'bool' | 'str';
export type Field = [param: string, column: string, type: FieldType];

const INTEREST: Field[] = [
  ['nominalAnnualInterestRate', 'nominal_annual_interest_rate', 'num'],
  ['interestCompoundingPeriodType', 'interest_compounding_period_enum', 'int'],
  ['interestPostingPeriodType', 'interest_posting_period_enum', 'int'],
  ['interestCalculationType', 'interest_calculation_type_enum', 'int'],
  ['interestCalculationDaysInYearType', 'interest_calculation_days_in_year_type_enum', 'int'],
  ['minRequiredOpeningBalance', 'min_required_opening_balance', 'num'],
  ['lockinPeriodFrequency', 'lockin_period_frequency', 'int'],
  ['lockinPeriodFrequencyType', 'lockin_period_frequency_enum', 'int'],
  ['withdrawalFeeForTransfers', 'withdrawal_fee_for_transfer', 'bool'],
  ['minBalanceForInterestCalculation', 'min_balance_for_interest_calculation', 'num'],
  ['withHoldTax', 'withhold_tax', 'bool'],
  ['taxGroupId', 'tax_group_id', 'int'],
];
const OVERDRAFT: Field[] = [
  ['allowOverdraft', 'allow_overdraft', 'bool'],
  ['overdraftLimit', 'overdraft_limit', 'num'],
  ['nominalAnnualInterestRateOverdraft', 'nominal_annual_interest_rate_overdraft', 'num'],
  ['minOverdraftForInterestCalculation', 'min_overdraft_for_interest_calculation', 'num'],
  ['minRequiredBalance', 'min_required_balance', 'num'],
  ['enforceMinRequiredBalance', 'enforce_min_required_balance', 'bool'],
  ['lienAllowed', 'is_lien_allowed', 'bool'],
  ['maxAllowedLienLimit', 'max_allowed_lien_limit', 'num'],
];

export const PRODUCT_FIELDS: Field[] = [
  ['name', 'name', 'str'],
  ['shortName', 'short_name', 'str'],
  ['description', 'description', 'str'],
  ['currencyCode', 'currency_code', 'str'],
  ['digitsAfterDecimal', 'currency_digits', 'int'],
  ['inMultiplesOf', 'currency_multiplesof', 'int'],
  ['accountingRule', 'accounting_type', 'int'],
  ['isDormancyTrackingActive', 'is_dormancy_tracking_active', 'bool'],
  ['daysToInactive', 'days_to_inactive', 'int'],
  ['daysToDormancy', 'days_to_dormancy', 'int'],
  ['daysToEscheat', 'days_to_escheat', 'int'],
  ...INTEREST,
];
export const SAVINGS_PRODUCT_FIELDS: Field[] = [...PRODUCT_FIELDS, ...OVERDRAFT];

export const TERM_FIELDS: Field[] = [
  ['minDepositTerm', 'min_deposit_term', 'int'],
  ['maxDepositTerm', 'max_deposit_term', 'int'],
  ['minDepositTermTypeId', 'min_deposit_term_type_enum', 'int'],
  ['maxDepositTermTypeId', 'max_deposit_term_type_enum', 'int'],
  ['inMultiplesOfDepositTerm', 'in_multiples_of_deposit_term', 'int'],
  ['inMultiplesOfDepositTermTypeId', 'in_multiples_of_deposit_term_type_enum', 'int'],
  ['preClosurePenalApplicable', 'pre_closure_penal_applicable', 'bool'],
  ['preClosurePenalInterest', 'pre_closure_penal_interest', 'num'],
  ['preClosurePenalInterestOnTypeId', 'pre_closure_penal_interest_on_enum', 'int'],
];
export const PRODUCT_TERM_FIELDS: Field[] = [
  ...TERM_FIELDS,
  ['minDepositAmount', 'min_deposit_amount', 'num'],
  ['maxDepositAmount', 'max_deposit_amount', 'num'],
  ['depositAmount', 'deposit_amount', 'num'],
];
export const ACCOUNT_TERM_FIELDS: Field[] = [
  ...TERM_FIELDS,
  ['depositAmount', 'deposit_amount', 'num'],
  ['depositPeriod', 'deposit_period', 'int'],
  ['depositPeriodFrequencyId', 'deposit_period_frequency_enum', 'int'],
  ['transferInterestToSavings', 'transfer_interest_to_linked_account', 'bool'],
];
export const RECURRING_FIELDS: Field[] = [
  ['isMandatoryDeposit', 'is_mandatory', 'bool'],
  ['allowWithdrawal', 'allow_withdrawal', 'bool'],
  ['adjustAdvanceTowardsFuturePayments', 'adjust_advance_towards_future_payments', 'bool'],
];
export const ACCOUNT_RECURRING_FIELDS: Field[] = [
  ...RECURRING_FIELDS,
  ['mandatoryRecommendedDepositAmount', 'mandatory_recommended_deposit_amount', 'num'],
  ['isCalendarInherited', 'is_calendar_inherited', 'bool'],
];

export const ACCOUNT_FIELDS: Field[] = [
  ['externalId', 'external_id', 'str'],
  ['fieldOfficerId', 'field_officer_id', 'int'],
  ...INTEREST,
];
export const SAVINGS_ACCOUNT_FIELDS: Field[] = [...ACCOUNT_FIELDS, ...OVERDRAFT];

const read = (b: Body, p: string, t: FieldType) =>
  t === 'bool'
    ? bool(b, p)
    : t === 'str'
      ? str(b, p)
      : t === 'int'
        ? num(b, p) === null
          ? null
          : Math.trunc(num(b, p)!)
        : num(b, p);

/** Valores de columna presentes en el cuerpo y cambios respecto al registro actual (respuesta `changes` del AS-IS). */
export function assign(b: Body, fields: Field[], current: Record<string, unknown> = {}) {
  const data: Record<string, unknown> = {};
  const changes: Record<string, unknown> = {};
  for (const [p, c, t] of fields) {
    if (!has(b, p)) continue;
    const v = read(b, p, t);
    data[c] = v;
    if (current[c] !== v) changes[p] = b[p];
  }
  return { data, changes };
}

/** Valores por omisión heredados del producto al crear una cuenta. */
export function inherit(product: Record<string, unknown>, fields: Field[]) {
  const out: Record<string, unknown> = {};
  for (const [, c] of fields)
    if (c in product && c !== 'external_id' && c !== 'field_officer_id') out[c] = product[c];
  return out;
}
