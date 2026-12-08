/** Enumeraciones heredadas de Apache Fineract (mismos identificadores y códigos que el AS-IS). */
export type EnumOption = { id: number; code: string; value: string };

const def = <K extends string>(prefix: string, items: Record<K, [number, string, string]>) => {
  const byId = new Map<number, EnumOption & { key: K }>();
  for (const [key, [id, code, value]] of Object.entries(items) as [K, [number, string, string]][])
    byId.set(id, { id, code: `${prefix}.${code}`, value, key });
  const opt = (id: number | null | undefined): EnumOption | null => {
    const o = byId.get(Number(id));
    return o ? { id: o.id, code: o.code, value: o.value } : null;
  };
  const ids = [...byId.keys()];
  const options = () => [...byId.values()].map(({ id, code, value }) => ({ id, code, value }));
  return { opt, ids, options, byId, key: (id: number) => byId.get(id)?.key };
};

export const AccountStatus = {
  SUBMITTED: 100,
  APPROVED: 200,
  ACTIVE: 300,
  WITHDRAWN: 400,
  REJECTED: 500,
  CLOSED: 600,
  PREMATURE_CLOSED: 700,
  MATURED: 800,
} as const;

export const accountStatus = def('savingsAccountStatusType', {
  submittedAndPendingApproval: [100, 'submitted.and.pending.approval', 'Submitted and pending approval'],
  approved: [200, 'approved', 'Approved'],
  active: [300, 'active', 'Active'],
  withdrawnByApplicant: [400, 'withdrawn.by.applicant', 'Withdrawn by applicant'],
  rejected: [500, 'rejected', 'Rejected'],
  closed: [600, 'closed', 'Closed'],
  prematureClosed: [700, 'pre.mature.closure', 'Premature Closed'],
  matured: [800, 'matured', 'Matured'],
});

export const statusData = (id: number) => {
  const o = accountStatus.opt(id) ?? { id, code: 'savingsAccountStatusType.invalid', value: 'Invalid' };
  return {
    ...o,
    submittedAndPendingApproval: id === 100,
    approved: id === 200,
    rejected: id === 500,
    withdrawnByApplicant: id === 400,
    active: id === 300,
    closed: id === 600,
    prematureClosed: id === 700,
    transferInProgress: id === 303,
    transferOnHold: id === 304,
    matured: id === 800,
  };
};

export const SubStatus = {
  NONE: 0,
  INACTIVE: 100,
  DORMANT: 200,
  ESCHEAT: 300,
  BLOCK: 400,
  BLOCK_CREDIT: 500,
  BLOCK_DEBIT: 600,
} as const;
export const subStatus = def('SavingsAccountSubStatusEnum', {
  none: [0, 'none', 'None'],
  inactive: [100, 'inactive', 'Inactive'],
  dormant: [200, 'dormant', 'Dormant'],
  escheat: [300, 'escheat', 'Escheat'],
  block: [400, 'block', 'Block'],
  blockCredit: [500, 'blockCredit', 'Block Credit'],
  blockDebit: [600, 'blockDebit', 'Block Debit'],
});
export const subStatusData = (id: number) => ({
  ...(subStatus.opt(id) ?? subStatus.opt(0)!),
  none: id === 0,
  inactive: id === 100,
  dormant: id === 200,
  escheat: id === 300,
  block: id === 400,
  blockCredit: id === 500,
  blockDebit: id === 600,
});

export const TxType = {
  DEPOSIT: 1,
  WITHDRAWAL: 2,
  INTEREST_POSTING: 3,
  WITHDRAWAL_FEE: 4,
  ANNUAL_FEE: 5,
  WAIVE_CHARGES: 6,
  PAY_CHARGE: 7,
  WITHHOLD_TAX: 18,
  AMOUNT_HOLD: 20,
  AMOUNT_RELEASE: 21,
} as const;
export const txType = def('savingsAccountTransactionType', {
  deposit: [1, 'deposit', 'Deposit'],
  withdrawal: [2, 'withdrawal', 'Withdrawal'],
  interestPosting: [3, 'interestPosting', 'Interest posting'],
  withdrawalFee: [4, 'withdrawalFee', 'Withdrawal fee'],
  annualFee: [5, 'annualFee', 'Annual Fee'],
  waiveCharges: [6, 'waiveCharge', 'Waive Charge'],
  payCharge: [7, 'payCharge', 'Pay Charge'],
  withholdTax: [18, 'withholdTax', 'Withhold Tax'],
  amountHold: [20, 'onHold', 'Amount on hold'],
  amountRelease: [21, 'release', 'Release Amount'],
});
/** Signo del movimiento sobre el saldo contable (CREDIT +1, DEBIT −1, sin efecto 0). */
export const txSign = (t: number) => ({ 1: 1, 2: -1, 3: 1, 4: -1, 5: -1, 7: -1, 18: -1 })[t] ?? 0;
export const txTypeData = (t: number) => {
  const o = txType.opt(t) ?? { id: t, code: 'savingsAccountTransactionType.invalid', value: 'Invalid' };
  const sign = txSign(t);
  return {
    ...o,
    deposit: t === 1,
    withdrawal: t === 2,
    interestPosting: t === 3,
    withdrawalFee: t === 4,
    annualFee: t === 5,
    waiveCharge: t === 6,
    payCharge: t === 7,
    withholdTax: t === 18,
    amountHold: t === 20,
    amountRelease: t === 21,
    feeDeduction: t === 4 || t === 5 || t === 7,
    depositOrWithdrawal: t === 1 || t === 2,
    entryType: sign > 0 ? 'CREDIT' : sign < 0 ? 'DEBIT' : null,
    credit: sign > 0,
    debit: sign < 0,
  };
};

export const compounding = def('savingsCompoundingInterestPeriodType', {
  daily: [1, 'daily', 'Daily'],
  monthly: [4, 'monthly', 'Monthly'],
  quarterly: [5, 'quarterly', 'Quarterly'],
  biannual: [6, 'biannual', 'Semi-Annual'],
  annual: [7, 'annual', 'Annually'],
});
export const posting = def('savingsPostingInterestPeriodType', {
  monthly: [4, 'monthly', 'Monthly'],
  quarterly: [5, 'quarterly', 'Quarterly'],
  biannual: [6, 'biannual', 'BiAnnual'],
  annual: [7, 'annual', 'Annually'],
});
export const calcType = def('savingsInterestCalculationType', {
  dailyBalance: [1, 'dailybalance', 'Daily Balance'],
  averageDailyBalance: [2, 'averagedailybalance', 'Average Daily Balance'],
});
export const daysInYear = def('savingsInterestCalculationDaysInYearType', {
  days360: [360, 'days360', '360 Days'],
  days365: [365, 'days365', '365 Days'],
});
export const periodFrequency = def('savingsPeriodFrequencyType', {
  days: [0, 'days', 'Days'],
  weeks: [1, 'weeks', 'Weeks'],
  months: [2, 'months', 'Months'],
  years: [3, 'years', 'Years'],
});
export const onClosure = def('depositAccountClosureType', {
  withdrawDeposit: [100, 'withdrawDeposit', 'Withdraw Deposit'],
  transferToSavings: [200, 'transferToSavings', 'Transfer to Savings'],
  reinvestPrincipalAndInterest: [300, 'reinvestPrincipalAndInterest', 'Re-Invest Principal and Interest'],
  reinvestPrincipalOnly: [400, 'reinvestPrincipalOnly', 'Re-Invest Principal Only'],
});
export const preClosurePenalOn = def('preClosurePenalInterestOnType', {
  wholeTerm: [1, 'wholeTerm', 'Whole term'],
  tillPrematureWithdrawal: [2, 'tillPrematureWithdrawal', 'Till Premature Withdrawal'],
});
export const depositType = def('depositAccountType', {
  savingsDeposit: [100, 'savingsDeposit', 'Savings'],
  fixedDeposit: [200, 'fixedDeposit', 'Fixed Deposit'],
  recurringDeposit: [300, 'recurringDeposit', 'Recurring Deposit'],
  currentDeposit: [400, 'currentDeposit', 'Current Deposit'],
});
export const DepositType = { SAVINGS: 100, FIXED: 200, RECURRING: 300 } as const;
export const accountingRule = def('accountingRuleType', {
  none: [1, 'none', 'NONE'],
  cash: [2, 'cash', 'CASH BASED'],
  accrualPeriodic: [3, 'accrual.periodic', 'ACCRUAL PERIODIC'],
});
export const lockinType = periodFrequency;
export const chargeTime = def('chargeTimeType', {
  disbursement: [1, 'disbursement', 'Disbursement'],
  specifiedDueDate: [2, 'specifiedDueDate', 'Specified due date'],
  savingsActivation: [3, 'savingsActivation', 'Savings Activation'],
  savingsClosure: [4, 'savingsClosure', 'Savings Closure'],
  withdrawalFee: [5, 'withdrawalFee', 'Withdrawal Fee'],
  annualFee: [6, 'annualFee', 'Annual Fee'],
  monthlyFee: [7, 'monthlyFee', 'Monthly Fee'],
  weeklyFee: [11, 'weeklyFee', 'Weekly Fee'],
  overdraftFee: [9, 'overdraftFee', 'Overdraft Fee'],
});
export const ChargeTime = {
  SPECIFIED_DUE_DATE: 2,
  ACTIVATION: 3,
  CLOSURE: 4,
  WITHDRAWAL_FEE: 5,
  ANNUAL_FEE: 6,
  MONTHLY_FEE: 7,
  WEEKLY_FEE: 11,
} as const;
export const chargeCalc = def('chargeCalculationType', {
  flat: [1, 'flat', 'Flat'],
  percentOfAmount: [2, 'percent.of.amount', '% Amount'],
});
export const onHoldType = def('deposutAccountOnHoldTransactionType', {
  hold: [1, 'hold', 'hold'],
  release: [2, 'release', 'release'],
});
