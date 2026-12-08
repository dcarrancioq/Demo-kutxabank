export type Opt = { id: number; code: string; value: string } | null;
export type Status = {
  id: number;
  code: string;
  value: string;
  submittedAndPendingApproval: boolean;
  approved: boolean;
  active: boolean;
  closed: boolean;
  rejected: boolean;
  withdrawnByApplicant: boolean;
  prematureClosed?: boolean;
  matured?: boolean;
};
export type Summary = {
  accountBalance: number;
  availableBalance: number;
  totalDeposits: number;
  totalWithdrawals: number;
  totalInterestPosted: number;
  totalInterestEarned: number;
  totalFeeCharge: number;
  totalPenaltyCharge: number;
  interestNotPosted: number;
};
export type Tx = {
  id: number;
  transactionType: { id: number; code: string; value: string; deposit?: boolean; withdrawal?: boolean };
  date: number[];
  amount: number;
  runningBalance: number;
  reversed: boolean;
  submittedByUsername?: string | null;
  reasonForBlock?: string | null;
};
export type Account = {
  id: number;
  accountNo: string;
  externalId: string | null;
  depositType: Opt;
  clientId: number | null;
  clientName: string | null;
  groupName: string | null;
  fieldOfficerName: string | null;
  status: Status;
  subStatus: {
    id: number;
    value: string;
    block?: boolean;
    blockCredit?: boolean;
    blockDebit?: boolean;
  } & Record<string, unknown>;
  reasonForBlock: string | null;
  timeline: Record<string, number[] | string | null>;
  currency: { code: string };
  nominalAnnualInterestRate: number | null;
  interestCompoundingPeriodType: Opt;
  interestPostingPeriodType: Opt;
  savingsProductName?: string | null;
  depositProductName?: string | null;
  depositAmount?: number | null;
  maturityAmount?: number | null;
  maturityDate?: number[] | null;
  depositPeriod?: number | null;
  depositPeriodFrequency?: Opt;
  mandatoryRecommendedDepositAmount?: number | null;
  savingsAmountOnHold: number;
  summary: Summary;
  transactions?: Tx[];
  charges?: AccountCharge[];
  schedule?: {
    periods: {
      period: number;
      dueDate: number[];
      depositAmount: number;
      depositAmountCompleted: number;
      totalOutstanding: number;
      complete: boolean;
    }[];
  };
  accountChart?: {
    chartSlabs: {
      fromPeriod: number | null;
      toPeriod: number | null;
      annualInterestRate: number;
      periodType: Opt;
    }[];
  } | null;
};
export type AccountCharge = {
  id: number;
  chargeId: number;
  name: string;
  chargeTimeType: Opt;
  amount: number;
  amountPaid: number;
  amountWaived: number;
  amountOutstanding: number;
  dueDate: number[] | null;
  isActive: boolean;
  penalty: boolean;
};
export type Product = {
  id: number;
  name: string;
  shortName: string;
  description: string | null;
  currency: { code: string };
  nominalAnnualInterestRate: number | null;
  interestCompoundingPeriodType: Opt;
  interestPostingPeriodType: Opt;
  minDepositTerm?: number | null;
  maxDepositTerm?: number | null;
  minDepositTermType?: Opt;
  maxDepositTermType?: Opt;
  activeChart?: {
    chartSlabs: {
      fromPeriod: number | null;
      toPeriod: number | null;
      annualInterestRate: number;
      periodType: Opt;
      amountRangeFrom?: number | null;
      amountRangeTo?: number | null;
    }[];
  } | null;
  charges?: unknown[];
};
export type Paged<T> = { totalFilteredRecords: number; pageItems: T[] };
export type BusinessEvent = {
  id: number;
  type: string;
  aggregateRootId: number;
  businessDate: string;
  createdAt: string;
  data: Record<string, unknown>;
};
export type Job = {
  jobId: number;
  displayName: string;
  shortName: string;
  cronExpression: string;
  active: boolean;
  lastRunHistory: { status: string; jobRunStartTime: string } | null;
};
