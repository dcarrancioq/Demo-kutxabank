// Enumerados heredados del AS-IS (valores numéricos idénticos a los enums Java de Apache Fineract).
export type EnumOption = { id: number; code: string; label: string };

const opt = (id: number, code: string, label: string): EnumOption => ({ id, code, label });

export const ChargeAppliesTo = [
  opt(1, 'chargeAppliesTo.loan', 'Préstamo'),
  opt(2, 'chargeAppliesTo.savings', 'Ahorro'),
  opt(3, 'chargeAppliesTo.client', 'Cliente'),
  opt(4, 'chargeAppliesTo.shares', 'Acciones'),
  opt(5, 'chargeAppliesTo.workingCapitalLoan', 'Capital circulante'),
];

export const ChargeTimeType = [
  opt(1, 'chargeTimeType.disbursement', 'Desembolso'),
  opt(2, 'chargeTimeType.specifiedDueDate', 'Fecha de vencimiento especificada'),
  opt(3, 'chargeTimeType.savingsActivation', 'Activación de ahorro'),
  opt(4, 'chargeTimeType.savingsClosure', 'Cierre de ahorro'),
  opt(5, 'chargeTimeType.withdrawalFee', 'Comisión por retirada'),
  opt(6, 'chargeTimeType.annualFee', 'Cuota anual'),
  opt(7, 'chargeTimeType.monthlyFee', 'Cuota mensual'),
  opt(8, 'chargeTimeType.instalmentFee', 'Comisión por cuota'),
  opt(9, 'chargeTimeType.overdueInstallment', 'Cuota vencida'),
  opt(10, 'chargeTimeType.overdraftFee', 'Comisión por descubierto'),
  opt(11, 'chargeTimeType.weeklyFee', 'Cuota semanal'),
  opt(12, 'chargeTimeType.tranchedisbursement', 'Desembolso por tramo'),
  opt(13, 'chargeTimeType.activation', 'Activación de cuenta de acciones'),
  opt(14, 'chargeTimeType.sharespurchase', 'Compra de acciones'),
  opt(15, 'chargeTimeType.sharesredeem', 'Reembolso de acciones'),
  opt(16, 'chargeTimeType.savingsNoActivityFee', 'Comisión por inactividad'),
  opt(17, 'chargeTimeType.downPayment', 'Pago inicial'),
];

/** ChargeTimeType.validLoanValues(), validSavingsValues(), validClientValues(), validShareValues(), validWorkingCapitalLoanProduct() */
export const CHARGE_TIME_BY_APPLIES_TO: Record<number, number[]> = {
  1: [1, 2, 8, 9, 12, 17],
  2: [2, 3, 4, 5, 6, 7, 10, 11, 16],
  3: [2],
  4: [13, 14, 15],
  5: [1, 2],
};

export const ChargeCalculationType = [
  opt(1, 'chargeCalculationType.flat', 'Importe fijo'),
  opt(2, 'chargeCalculationType.percent.of.amount', '% del importe'),
  opt(3, 'chargeCalculationType.percent.of.amount.and.interest', '% del importe e interés'),
  opt(4, 'chargeCalculationType.percent.of.interest', '% del interés'),
  opt(5, 'chargeCalculationType.percent.of.disbursement.amount', '% del importe desembolsado'),
];

export const ChargePaymentMode = [
  opt(0, 'chargepaymentmode.regular', 'Regular'),
  opt(1, 'chargepaymentmode.accounttransfer', 'Transferencia de cuenta'),
];

export const GLAccountType = [
  opt(1, 'accountType.asset', 'Activo'),
  opt(2, 'accountType.liability', 'Pasivo'),
  opt(3, 'accountType.equity', 'Patrimonio'),
  opt(4, 'accountType.income', 'Ingreso'),
  opt(5, 'accountType.expense', 'Gasto'),
];

export const RateAppliesTo = [opt(1, 'rateAppliesTo.loan', 'Préstamo')];

export const AccountingRuleType = [
  opt(1, 'accountingRuleType.none', 'Sin contabilidad'),
  opt(2, 'accountingRuleType.cash', 'Contabilidad de caja'),
  opt(3, 'accountingRuleType.accrual.periodic', 'Devengo periódico'),
  opt(4, 'accountingRuleType.accrual.upfront', 'Devengo anticipado'),
];

export const PeriodFrequencyType = [
  opt(0, 'periodFrequencyType.days', 'Días'),
  opt(1, 'periodFrequencyType.weeks', 'Semanas'),
  opt(2, 'periodFrequencyType.months', 'Meses'),
  opt(3, 'periodFrequencyType.years', 'Años'),
];

export const InterestMethod = [
  opt(0, 'interestType.declining.balance', 'Saldo decreciente'),
  opt(1, 'interestType.flat', 'Interés plano'),
];

export const AmortizationMethod = [
  opt(0, 'amortizationType.equal.principal', 'Principal constante'),
  opt(1, 'amortizationType.equal.installments', 'Cuotas constantes'),
];

export const InterestCalculationPeriodMethod = [
  opt(0, 'interestCalculationPeriodType.daily', 'Diario'),
  opt(1, 'interestCalculationPeriodType.same.as.repayment.period', 'Igual al periodo de pago'),
];

export const DaysInYearType = [
  opt(1, 'DaysInYearType.ACTUAL', 'Reales'),
  opt(360, 'DaysInYearType.DAYS_360', '360 días'),
  opt(364, 'DaysInYearType.DAYS_364', '364 días'),
  opt(365, 'DaysInYearType.DAYS_365', '365 días'),
];

export const DaysInMonthType = [
  opt(1, 'DaysInMonthType.ACTUAL', 'Reales'),
  opt(30, 'DaysInMonthType.DAYS_30', '30 días'),
];

export const TransactionProcessingStrategy = [
  'mifos-standard-strategy',
  'heavensfamily-strategy',
  'creocore-strategy',
  'rbi-india-strategy',
  'principal-interest-penalties-fees-order-strategy',
  'interest-principal-penalties-fees-order-strategy',
  'early-repayment-strategy',
  'due-penalty-fee-interest-principal-in-advance-principal-penalty-fee-interest-strategy',
  'due-penalty-interest-principal-fee-in-advance-penalty-interest-principal-fee-strategy',
  'advanced-payment-allocation-strategy',
];

export const EntityAccountType = [
  opt(1, 'accountType.client', 'Cliente'),
  opt(2, 'accountType.loan', 'Préstamo'),
  opt(3, 'accountType.savings', 'Ahorro'),
  opt(4, 'accountType.center', 'Centro'),
  opt(5, 'accountType.group', 'Grupo'),
  opt(6, 'accountType.shares', 'Acciones'),
  opt(7, 'accountType.workingCapitalLoan', 'Capital circulante'),
];

export const AccountNumberPrefixType = [
  opt(1, 'accountNumberPrefixType.officeName', 'Nombre de la oficina'),
  opt(101, 'accountNumberPrefixType.clientType', 'Tipo de cliente'),
  opt(201, 'accountNumberPrefixType.loanProductShortName', 'Nombre corto del producto de préstamo'),
  opt(301, 'accountNumberPrefixType.savingsProductShortName', 'Nombre corto del producto de ahorro'),
  opt(401, 'accountNumberPrefixType.prefixShortName', 'Prefijo libre'),
];

/**
 * AccountNumberFormatEnumerations.accountNumberPrefixesFor*. Para SHARES (6) el AS-IS no declara conjunto
 * (NOT_OBSERVED); se admite sólo OFFICE_NAME de forma conservadora.
 */
export const PREFIXES_BY_ACCOUNT_TYPE: Record<number, number[]> = {
  1: [1, 101, 401],
  2: [1, 201, 401],
  3: [1, 301, 401],
  4: [1],
  5: [1],
  6: [1],
  7: [1, 201, 401],
};

export const WorkingCapitalAmortizationType = [opt(1, 'EIR', 'Tipo de interés efectivo (EIR)')];

export const DividendStatus = [opt(1, 'INITIATED', 'Iniciado'), opt(2, 'APPROVED', 'Aprobado')];

export const labelOf = (options: EnumOption[], id: number | null | undefined) =>
  options.find((o) => o.id === id)?.label ?? (id == null ? '—' : String(id));

export const ids = (options: EnumOption[]) => options.map((o) => o.id);
