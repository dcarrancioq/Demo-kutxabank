/** Representaciones JSON con la misma forma que las respuestas observadas en el AS-IS (fechas como [año, mes, día]). */
import {
  accountingRule,
  asArray,
  calcType,
  chargeCalc,
  chargeTime,
  compounding,
  daysInYear,
  depositType,
  onClosure,
  periodFrequency,
  posting,
  preClosurePenalOn,
  statusData,
  subStatusData,
  today,
  txTypeData,
} from '@f04/shared';
import type {
  ExtCharge,
  SavingsAccount,
  SavingsAccountCharge,
  SavingsAccountTransaction,
  SavingsProduct,
} from '@prisma/client';
import type { Tx } from '../db';
import { currencyData, kindOf, round2 } from './common';
import { availableBalance, recurringFrequency } from './ledger';

const chargeAppliesTo = { id: 2, code: 'chargeAppliesTo.savings', value: 'Savings' };

export const chargeDefJson = (c: ExtCharge) => ({
  id: c.id,
  name: c.name,
  active: c.is_active,
  penalty: c.is_penalty,
  currency: currencyData(c.currency_code ?? 'EUR'),
  amount: c.amount,
  chargeTimeType: chargeTime.opt(c.charge_time_enum),
  chargeAppliesTo,
  chargeCalculationType: chargeCalc.opt(c.charge_calculation_enum),
  chargePaymentMode: { id: c.charge_payment_mode ?? 0, code: 'chargepaymentmode.regular', value: 'Regular' },
  feeOnMonthDay: c.fee_on_month ? [c.fee_on_month, c.fee_on_day] : null,
  feeInterval: c.fee_interval,
});

export async function chartsJson(db: Tx, chartIds: number[], code: string) {
  const charts = await db.extInterestRateChart.findMany({
    where: { id: { in: chartIds } },
    orderBy: { from_date: 'asc' },
  });
  const slabs = await db.extInterestRateSlab.findMany({
    where: { interest_rate_chart_id: { in: chartIds } },
    orderBy: { id: 'asc' },
  });
  return charts.map((c) => ({
    id: c.id,
    name: c.name,
    description: c.description,
    fromDate: asArray(c.from_date),
    endDate: asArray(c.end_date),
    isPrimaryGroupingByAmount: c.is_primary_grouping_by_amount,
    chartSlabs: slabs
      .filter((s) => s.interest_rate_chart_id === c.id)
      .map((s) => ({
        id: s.id,
        description: s.description,
        periodType: periodFrequency.opt(s.period_type_enum),
        fromPeriod: s.from_period,
        toPeriod: s.to_period,
        amountRangeFrom: s.amount_range_from,
        amountRangeTo: s.amount_range_to,
        annualInterestRate: s.annual_interest_rate,
        currency: currencyData(s.currency_code ?? code),
      })),
  }));
}
export const activeChart = <T extends { fromDate: number[] | null; endDate: number[] | null }>(
  charts: T[],
  on = today(),
) => {
  const d = (a: number[] | null) =>
    a ? a.map((x, i) => String(x).padStart(i ? 2 : 4, '0')).join('-') : null;
  return (
    charts.find((c) => (d(c.fromDate) ?? '') <= on && (!c.endDate || (d(c.endDate) ?? '') >= on)) ??
    charts.at(-1) ??
    null
  );
};

export async function productJson(db: Tx, p: SavingsProduct) {
  const kind = kindOf(p.deposit_type_enum);
  const links = await db.savingsProductCharge.findMany({ where: { savings_product_id: p.id } });
  const charges = await db.extCharge.findMany({ where: { id: { in: links.map((l) => l.charge_id) } } });
  const out: Record<string, unknown> = {
    id: p.id,
    name: p.name,
    shortName: p.short_name,
    description: p.description,
    depositType: depositType.opt(p.deposit_type_enum),
    currency: currencyData(p.currency_code ?? 'EUR', p.currency_digits ?? 2, p.currency_multiplesof ?? 0),
    nominalAnnualInterestRate: p.nominal_annual_interest_rate,
    interestCompoundingPeriodType: compounding.opt(p.interest_compounding_period_enum),
    interestPostingPeriodType: posting.opt(p.interest_posting_period_enum),
    interestCalculationType: calcType.opt(p.interest_calculation_type_enum),
    interestCalculationDaysInYearType: daysInYear.opt(p.interest_calculation_days_in_year_type_enum),
    minRequiredOpeningBalance: p.min_required_opening_balance,
    lockinPeriodFrequency: p.lockin_period_frequency,
    lockinPeriodFrequencyType: periodFrequency.opt(p.lockin_period_frequency_enum),
    withdrawalFeeForTransfers: p.withdrawal_fee_for_transfer ?? false,
    accountingRule: accountingRule.opt(p.accounting_type),
    minBalanceForInterestCalculation: p.min_balance_for_interest_calculation,
    withHoldTax: p.withhold_tax ?? false,
    taxGroup: p.tax_group_id ? { id: p.tax_group_id } : null,
    isDormancyTrackingActive: p.is_dormancy_tracking_active ?? false,
    daysToInactive: p.days_to_inactive,
    daysToDormancy: p.days_to_dormancy,
    daysToEscheat: p.days_to_escheat,
    charges: charges.map(chargeDefJson),
  };
  if (kind === 'savings')
    Object.assign(out, {
      allowOverdraft: p.allow_overdraft ?? false,
      overdraftLimit: p.overdraft_limit,
      nominalAnnualInterestRateOverdraft: p.nominal_annual_interest_rate_overdraft,
      minOverdraftForInterestCalculation: p.min_overdraft_for_interest_calculation,
      minRequiredBalance: p.min_required_balance,
      enforceMinRequiredBalance: p.enforce_min_required_balance ?? false,
      lienAllowed: p.is_lien_allowed ?? false,
      maxAllowedLienLimit: p.max_allowed_lien_limit,
    });
  else {
    const t = await db.depositProductTermAndPreclosure.findFirst({ where: { savings_product_id: p.id } });
    const chartLinks = await db.depositProductInterestRateChart.findMany({
      where: { deposit_product_id: p.id },
    });
    const charts = await chartsJson(
      db,
      chartLinks.map((c) => c.interest_rate_chart_id),
      p.currency_code ?? 'EUR',
    );
    Object.assign(out, {
      minDepositTerm: t?.min_deposit_term ?? null,
      maxDepositTerm: t?.max_deposit_term ?? null,
      minDepositTermType: periodFrequency.opt(t?.min_deposit_term_type_enum),
      maxDepositTermType: periodFrequency.opt(t?.max_deposit_term_type_enum),
      inMultiplesOfDepositTerm: t?.in_multiples_of_deposit_term ?? null,
      inMultiplesOfDepositTermType: periodFrequency.opt(t?.in_multiples_of_deposit_term_type_enum),
      preClosurePenalApplicable: t?.pre_closure_penal_applicable ?? false,
      preClosurePenalInterest: t?.pre_closure_penal_interest ?? null,
      preClosurePenalInterestOnType: preClosurePenalOn.opt(t?.pre_closure_penal_interest_on_enum),
      minDepositAmount: t?.min_deposit_amount ?? null,
      depositAmount: t?.deposit_amount ?? null,
      maxDepositAmount: t?.max_deposit_amount ?? null,
      activeChart: activeChart(charts),
      interestRateCharts: charts,
    });
    if (kind === 'recurring') {
      const r = await db.depositProductRecurringDetail.findFirst({ where: { savings_product_id: p.id } });
      Object.assign(out, {
        isMandatoryDeposit: r?.is_mandatory ?? false,
        allowWithdrawal: r?.allow_withdrawal ?? false,
        adjustAdvanceTowardsFuturePayments: r?.adjust_advance_towards_future_payments ?? false,
      });
    }
  }
  return out;
}

export async function txJson(db: Tx, t: SavingsAccountTransaction, a: SavingsAccount) {
  const pd = t.payment_detail_id
    ? await db.extPaymentDetail.findUnique({ where: { id: t.payment_detail_id } })
    : null;
  const pt = pd?.payment_type_id
    ? await db.extPaymentType.findUnique({ where: { id: pd.payment_type_id } })
    : null;
  return {
    id: t.id,
    transactionType: txTypeData(t.transaction_type_enum ?? 0),
    accountId: a.id,
    accountNo: a.account_no,
    date: asArray(t.transaction_date),
    submittedOnDate: asArray(t.submitted_on_date),
    currency: currencyData(a.currency_code ?? 'EUR', a.currency_digits ?? 2, a.currency_multiplesof ?? 0),
    amount: t.amount,
    runningBalance: t.running_balance_derived,
    reversed: t.is_reversed,
    isReversal: t.is_reversal,
    originalTransactionId: t.original_transaction_id,
    releaseTransactionId: t.release_id_of_hold_amount,
    reasonForBlock: t.reason_for_block,
    isManualTransaction: t.is_manual ?? false,
    lienTransaction: t.is_lien_transaction ?? false,
    externalId: t.external_id,
    paymentDetailData: pd
      ? {
          id: pd.id,
          paymentType: pt ? { id: pt.id, name: pt.name } : null,
          accountNumber: pd.account_number,
          checkNumber: pd.check_number,
          routingCode: pd.routing_code,
          receiptNumber: pd.receipt_number,
          bankNumber: pd.bank_number,
        }
      : null,
  };
}

export const accountChargeJson = (c: SavingsAccountCharge, def: ExtCharge | null, a: SavingsAccount) => ({
  id: c.id,
  chargeId: c.charge_id,
  accountId: a.id,
  name: def?.name ?? null,
  chargeTimeType: chargeTime.opt(c.charge_time_enum),
  chargeCalculationType: chargeCalc.opt(c.charge_calculation_enum),
  percentage: c.calculation_percentage,
  amountPercentageAppliedTo: c.calculation_on_amount,
  currency: currencyData(a.currency_code ?? 'EUR', a.currency_digits ?? 2),
  amount: c.amount,
  amountPaid: c.amount_paid_derived ?? 0,
  amountWaived: c.amount_waived_derived ?? 0,
  amountWrittenOff: c.amount_writtenoff_derived ?? 0,
  amountOutstanding: c.amount_outstanding_derived ?? 0,
  amountOrPercentage: c.charge_calculation_enum === 2 ? c.calculation_percentage : c.amount,
  penalty: c.is_penalty,
  isActive: c.is_active,
  isPaid: c.is_paid_derived ?? false,
  isWaived: c.waived ?? false,
  inactivationDate: asArray(c.inactivated_on_date),
  dueDate: asArray(c.charge_due_date),
  feeOnMonthDay: c.fee_on_month ? [c.fee_on_month, c.fee_on_day] : null,
  feeInterval: c.fee_interval,
  freeWithdrawalCount: c.free_withdrawal_count,
});

const userName = async (db: Tx, id: number | null) =>
  id ? ((await db.extAppUser.findUnique({ where: { id } }))?.username ?? null) : null;

export async function accountJson(db: Tx, a: SavingsAccount, associations: string[] = []) {
  const kind = kindOf(a.deposit_type_enum);
  const [client, group, product, staff] = await Promise.all([
    a.client_id ? db.extClient.findUnique({ where: { id: a.client_id } }) : null,
    a.group_id ? db.extGroup.findUnique({ where: { id: a.group_id } }) : null,
    db.savingsProduct.findUnique({ where: { id: a.product_id ?? 0 } }),
    a.field_officer_id ? db.extStaff.findUnique({ where: { id: a.field_officer_id } }) : null,
  ]);
  const currency = currencyData(
    a.currency_code ?? 'EUR',
    a.currency_digits ?? 2,
    a.currency_multiplesof ?? 0,
  );
  const out: Record<string, unknown> = {
    id: a.id,
    accountNo: a.account_no,
    externalId: a.external_id,
    depositType: depositType.opt(a.deposit_type_enum),
    clientId: a.client_id,
    clientName: client?.display_name ?? null,
    groupId: a.group_id,
    groupName: group?.name ?? null,
    gsimId: a.gsim_id,
    fieldOfficerId: a.field_officer_id,
    fieldOfficerName: staff?.display_name ?? null,
    status: statusData(a.status_enum ?? 100),
    subStatus: subStatusData(a.sub_status_enum ?? 0),
    reasonForBlock: a.reason_for_block,
    timeline: {
      submittedOnDate: asArray(a.submittedon_date),
      submittedByUsername: await userName(db, a.submittedon_userid),
      approvedOnDate: asArray(a.approvedon_date),
      approvedByUsername: await userName(db, a.approvedon_userid),
      rejectedOnDate: asArray(a.rejectedon_date),
      withdrawnOnDate: asArray(a.withdrawnon_date),
      activatedOnDate: asArray(a.activatedon_date),
      activatedByUsername: await userName(db, a.activatedon_userid),
      closedOnDate: asArray(a.closedon_date),
    },
    currency,
    nominalAnnualInterestRate: a.nominal_annual_interest_rate,
    interestCompoundingPeriodType: compounding.opt(a.interest_compounding_period_enum),
    interestPostingPeriodType: posting.opt(a.interest_posting_period_enum),
    interestCalculationType: calcType.opt(a.interest_calculation_type_enum),
    interestCalculationDaysInYearType: daysInYear.opt(a.interest_calculation_days_in_year_type_enum),
    minRequiredOpeningBalance: a.min_required_opening_balance,
    lockinPeriodFrequency: a.lockin_period_frequency,
    lockinPeriodFrequencyType: periodFrequency.opt(a.lockin_period_frequency_enum),
    lockedInUntilDate: asArray(a.lockedin_until_date_derived),
    withdrawalFeeForTransfers: a.withdrawal_fee_for_transfer ?? false,
    allowOverdraft: a.allow_overdraft ?? false,
    overdraftLimit: a.overdraft_limit,
    minRequiredBalance: a.min_required_balance,
    enforceMinRequiredBalance: a.enforce_min_required_balance ?? false,
    lienAllowed: a.is_lien_allowed ?? false,
    maxAllowedLienLimit: a.max_allowed_lien_limit,
    minBalanceForInterestCalculation: a.min_balance_for_interest_calculation,
    onHoldFunds: a.on_hold_funds_derived ?? 0,
    savingsAmountOnHold: a.total_savings_amount_on_hold ?? 0,
    withHoldTax: a.withhold_tax ?? false,
    taxGroup: a.tax_group_id ? { id: a.tax_group_id } : null,
    summary: {
      currency,
      totalDeposits: a.total_deposits_derived ?? 0,
      totalWithdrawals: a.total_withdrawals_derived ?? 0,
      totalWithdrawalFees: a.total_withdrawal_fees_derived ?? 0,
      totalAnnualFees: a.total_annual_fees_derived ?? 0,
      totalInterestEarned: a.total_interest_earned_derived ?? 0,
      totalInterestPosted: a.total_interest_posted_derived ?? 0,
      accountBalance: a.account_balance_derived ?? 0,
      totalFeeCharge: a.total_fees_charge_derived ?? 0,
      totalPenaltyCharge: a.total_penalty_charge_derived ?? 0,
      totalOverdraftInterestDerived: a.total_overdraft_interest_derived ?? 0,
      totalWithholdTax: a.total_withhold_tax_derived ?? 0,
      interestNotPosted: round2(
        (a.total_interest_earned_derived ?? 0) - (a.total_interest_posted_derived ?? 0),
      ),
      lastInterestCalculationDate: asArray(a.last_interest_calculation_date),
      interestPostedTillDate: asArray(a.interest_posted_till_date),
      availableBalance: availableBalance(a),
    },
  };
  if (kind === 'savings')
    Object.assign(out, { savingsProductId: a.product_id, savingsProductName: product?.name ?? null });
  else {
    const t = await db.depositAccountTermAndPreclosure.findFirst({ where: { savings_account_id: a.id } });
    const chart = await db.savingsAccountInterestRateChart.findFirst({ where: { savings_account_id: a.id } });
    const slabs = chart
      ? await db.savingsAccountInterestRateSlab.findMany({
          where: { savings_account_interest_rate_chart_id: chart.id },
        })
      : [];
    Object.assign(out, {
      depositProductId: a.product_id,
      depositProductName: product?.name ?? null,
      depositAmount: t?.deposit_amount ?? null,
      maturityAmount: t?.maturity_amount ?? null,
      maturityDate: asArray(t?.maturity_date),
      depositPeriod: t?.deposit_period ?? null,
      depositPeriodFrequency: periodFrequency.opt(t?.deposit_period_frequency_enum),
      minDepositTerm: t?.min_deposit_term ?? null,
      maxDepositTerm: t?.max_deposit_term ?? null,
      minDepositTermType: periodFrequency.opt(t?.min_deposit_term_type_enum),
      maxDepositTermType: periodFrequency.opt(t?.max_deposit_term_type_enum),
      inMultiplesOfDepositTerm: t?.in_multiples_of_deposit_term ?? null,
      inMultiplesOfDepositTermType: periodFrequency.opt(t?.in_multiples_of_deposit_term_type_enum),
      preClosurePenalApplicable: t?.pre_closure_penal_applicable ?? false,
      preClosurePenalInterest: t?.pre_closure_penal_interest ?? null,
      preClosurePenalInterestOnType: preClosurePenalOn.opt(t?.pre_closure_penal_interest_on_enum),
      onAccountClosure: onClosure.opt(t?.on_account_closure_enum),
      transferInterestToSavings: t?.transfer_interest_to_linked_account ?? false,
      isRateChartOverridden: t?.is_rate_chart_overridden ?? false,
      accountChart: chart
        ? {
            id: chart.id,
            name: chart.name,
            description: chart.description,
            fromDate: asArray(chart.from_date),
            endDate: asArray(chart.end_date),
            accountId: a.id,
            chartSlabs: slabs.map((s) => ({
              id: s.id,
              description: s.description,
              periodType: periodFrequency.opt(s.period_type_enum),
              fromPeriod: s.from_period,
              toPeriod: s.to_period,
              amountRangeFrom: s.amount_range_from,
              amountRangeTo: s.amount_range_to,
              annualInterestRate: s.annual_interest_rate,
              currency,
            })),
          }
        : null,
    });
    if (kind === 'recurring') {
      const r = await db.depositAccountRecurringDetail.findFirst({ where: { savings_account_id: a.id } });
      const f = await recurringFrequency(db, a.id);
      Object.assign(out, {
        mandatoryRecommendedDepositAmount: r?.mandatory_recommended_deposit_amount ?? null,
        isMandatoryDeposit: r?.is_mandatory ?? false,
        allowWithdrawal: r?.allow_withdrawal ?? false,
        adjustAdvanceTowardsFuturePayments: r?.adjust_advance_towards_future_payments ?? false,
        isCalendarInherited: r?.is_calendar_inherited ?? false,
        totalOverdueAmount: r?.total_overdue_amount ?? 0,
        noOfOverdueInstallments: r?.no_of_overdue_installments ?? 0,
        expectedFirstDepositOnDate: asArray(t?.expected_firstdepositon_date),
        recurringFrequency: f?.every ?? null,
        recurringFrequencyType: periodFrequency.opt(f?.type),
      });
      if (associations.includes('all') || associations.includes('schedule')) {
        const items = await db.mandatorySavingsSchedule.findMany({
          where: { savings_account_id: a.id },
          orderBy: { installment: 'asc' },
        });
        out.schedule = {
          currency,
          periods: items.map((i) => ({
            period: i.installment,
            fromDate: asArray(i.fromdate),
            dueDate: asArray(i.duedate),
            depositAmount: i.deposit_amount,
            depositAmountCompleted: i.deposit_amount_completed_derived ?? 0,
            totalOutstanding: round2((i.deposit_amount ?? 0) - (i.deposit_amount_completed_derived ?? 0)),
            complete: i.completed_derived ?? false,
            obligationsMetOnDate: asArray(i.obligations_met_on_date),
          })),
        };
      }
    }
  }
  if (associations.includes('all') || associations.includes('transactions')) {
    const txs = await db.savingsAccountTransaction.findMany({
      where: { savings_account_id: a.id },
      orderBy: [{ transaction_date: 'desc' }, { id: 'desc' }],
    });
    out.transactions = await Promise.all(txs.map((t) => txJson(db, t, a)));
  }
  if (associations.includes('all') || associations.includes('charges')) {
    const charges = await db.savingsAccountCharge.findMany({
      where: { savings_account_id: a.id },
      orderBy: { id: 'asc' },
    });
    const defs = await db.extCharge.findMany({ where: { id: { in: charges.map((c) => c.charge_id ?? 0) } } });
    out.charges = charges.map((c) => accountChargeJson(c, defs.find((d) => d.id === c.charge_id) ?? null, a));
  }
  return out;
}
