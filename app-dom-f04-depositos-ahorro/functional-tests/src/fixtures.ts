import { brief, Http, Resp } from './http.js';
import { DF, T } from './dates.js';

/** Datos sintéticos comunes a todos los casos. Se crean igual en AS-IS y TO-BE. */
export type World = {
  run: string;
  clientId: number;
  inactiveClientId: number;
  groupId: number;
  staffId: number;
  paymentTypeId: number;
  charges: { due: number; withdrawalFee: number; annualFee: number; activation: number; monthly: number };
  savingsProductId: number;
  fdProductId: number;
  rdProductId: number;
};

export class SetupError extends Error {}

export const must = (r: Resp, what: string): any => {
  if (r.status >= 300) throw new SetupError(`${what}: ${brief(r)} ${r.text.slice(0, 300)}`);
  return r.json;
};

export const savingsProductBody = (run: string, extra: Record<string, unknown> = {}) => ({
  name: `Ahorro Vista ${run}`,
  shortName: `AV${run.slice(-6)}`.slice(0, 8),
  description: 'Producto de ahorro sintético para pruebas funcionales',
  currencyCode: 'EUR',
  digitsAfterDecimal: 2,
  inMultiplesOf: 0,
  nominalAnnualInterestRate: 5,
  interestCompoundingPeriodType: 1,
  interestPostingPeriodType: 4,
  interestCalculationType: 1,
  interestCalculationDaysInYearType: 365,
  accountingRule: 1,
  locale: 'en',
  ...extra,
});

export const chart = (rate = 3) => [
  {
    fromDate: '01 January 2026',
    ...DF,
    chartSlabs: [{ periodType: 2, fromPeriod: 1, toPeriod: 120, annualInterestRate: rate }],
  },
];

const depositCommon = {
  currencyCode: 'EUR',
  digitsAfterDecimal: 2,
  inMultiplesOf: 0,
  interestCompoundingPeriodType: 4,
  interestPostingPeriodType: 4,
  interestCalculationType: 1,
  interestCalculationDaysInYearType: 365,
  accountingRule: 1,
  minDepositTerm: 6,
  minDepositTermTypeId: 2,
  maxDepositTerm: 60,
  maxDepositTermTypeId: 2,
  depositAmount: 5000,
  minDepositAmount: 100,
  maxDepositAmount: 100000,
  preClosurePenalApplicable: false,
  ...DF,
};

export const fdProductBody = (run: string, extra: Record<string, unknown> = {}) => ({
  name: `Plazo Fijo ${run}`,
  shortName: `PF${run.slice(-6)}`.slice(0, 8),
  description: 'Depósito a plazo sintético',
  ...depositCommon,
  charts: chart(),
  ...extra,
});

export const rdProductBody = (run: string, extra: Record<string, unknown> = {}) => ({
  name: `Ahorro Programado ${run}`,
  shortName: `AP${run.slice(-6)}`.slice(0, 8),
  description: 'Depósito recurrente sintético',
  ...depositCommon,
  isMandatoryDeposit: false,
  allowWithdrawal: false,
  adjustAdvanceTowardsFuturePayments: false,
  charts: chart(2.5),
  ...extra,
});

const chargeBase = {
  currencyCode: 'EUR',
  chargeAppliesTo: 2,
  chargeCalculationType: 1,
  chargePaymentMode: 0,
  active: true,
  penalty: false,
  locale: 'en',
};

export async function setupWorld(h: Http, run: string): Promise<World> {
  const client = must(
    await h.post('/v1/clients', {
      officeId: 1,
      legalFormId: 1,
      firstname: 'Lucía',
      lastname: `Ahorro ${run}`,
      active: true,
      activationDate: T(-120),
      ...DF,
    }),
    'cliente activo',
  );
  const inactive = must(
    await h.post('/v1/clients', {
      officeId: 1,
      legalFormId: 1,
      firstname: 'Íñigo',
      lastname: `Pendiente ${run}`,
      active: false,
      submittedOnDate: T(-30),
      ...DF,
    }),
    'cliente pendiente',
  );
  const group = must(
    await h.post('/v1/groups', {
      officeId: 1,
      name: `Cuadrilla ${run}`,
      active: true,
      activationDate: T(-110),
      clientMembers: [client.clientId],
      ...DF,
    }),
    'grupo',
  );
  const staff = must(
    await h.post('/v1/staff', {
      officeId: 1,
      firstname: 'Gestor',
      lastname: `Ahorro ${run}`,
      isLoanOfficer: true,
      isActive: true,
      joiningDate: T(-300),
      ...DF,
    }),
    'gestor',
  );
  const pts = must(await h.get('/v1/paymenttypes'), 'tipos de pago') as any[];
  const charge = async (name: string, extra: Record<string, unknown>) =>
    must(await h.post('/v1/charges', { name: `${name} ${run}`, ...chargeBase, ...extra }), `cargo ${name}`)
      .resourceId as number;
  const charges = {
    due: await charge('Comisión puntual', { chargeTimeType: 2, amount: 10 }),
    withdrawalFee: await charge('Comisión reintegro', { chargeTimeType: 5, amount: 2 }),
    annualFee: await charge('Cuota anual', {
      chargeTimeType: 6,
      amount: 25,
      feeOnMonthDay: '01 December',
      monthDayFormat: 'dd MMMM',
    }),
    activation: await charge('Comisión apertura', { chargeTimeType: 3, amount: 5 }),
    monthly: await charge('Cuota mensual', {
      chargeTimeType: 7,
      amount: 3,
      feeOnMonthDay: '15 January',
      monthDayFormat: 'dd MMMM',
      feeInterval: 1,
    }),
  };
  const sp = must(await h.post('/v1/savingsproducts', savingsProductBody(run)), 'producto ahorro');
  const fd = must(await h.post('/v1/fixeddepositproducts', fdProductBody(run)), 'producto plazo fijo');
  const rd = must(await h.post('/v1/recurringdepositproducts', rdProductBody(run)), 'producto recurrente');
  return {
    run,
    clientId: client.clientId,
    inactiveClientId: inactive.clientId,
    groupId: group.groupId,
    staffId: staff.resourceId,
    paymentTypeId: pts[0]?.id ?? 1,
    charges,
    savingsProductId: sp.resourceId,
    fdProductId: fd.resourceId,
    rdProductId: rd.resourceId,
  };
}

/** Operaciones auxiliares de ciclo de vida, compartidas por los casos. */
export class Ops {
  constructor(
    readonly h: Http,
    readonly w: World,
  ) {}

  async submitSavings(extra: Record<string, unknown> = {}) {
    return must(
      await this.h.post('/v1/savingsaccounts', {
        clientId: this.w.clientId,
        productId: this.w.savingsProductId,
        submittedOnDate: T(-90),
        ...DF,
        ...extra,
      }),
      'alta cuenta ahorro',
    ).savingsId as number;
  }
  async approve(id: number, date = T(-90), kind = 'savingsaccounts') {
    return must(
      await this.h.post(`/v1/${kind}/${id}`, { approvedOnDate: date, ...DF }, { command: 'approve' }),
      'aprobar',
    );
  }
  async activate(id: number, date = T(-90), kind = 'savingsaccounts') {
    return must(
      await this.h.post(`/v1/${kind}/${id}`, { activatedOnDate: date, ...DF }, { command: 'activate' }),
      'activar',
    );
  }
  async deposit(id: number, amount: number, date = T(-90), kind = 'savingsaccounts') {
    return must(
      await this.h.post(
        `/v1/${kind}/${id}/transactions`,
        {
          transactionDate: date,
          transactionAmount: amount,
          paymentTypeId: this.w.paymentTypeId,
          ...DF,
          locale: 'en',
        },
        { command: 'deposit' },
      ),
      'depósito',
    );
  }
  async approvedSavings(extra: Record<string, unknown> = {}) {
    const id = await this.submitSavings(extra);
    await this.approve(id);
    return id;
  }
  async activeSavings(balance = 1000, extra: Record<string, unknown> = {}) {
    const id = await this.approvedSavings(extra);
    await this.activate(id);
    if (balance > 0) await this.deposit(id, balance);
    return id;
  }
  async account(
    id: number,
    kind = 'savingsaccounts',
    query: Record<string, unknown> = { associations: 'all' },
  ) {
    return must(await this.h.get(`/v1/${kind}/${id}`, query), 'consulta cuenta');
  }
  async submitFd(extra: Record<string, unknown> = {}) {
    return must(
      await this.h.post('/v1/fixeddepositaccounts', {
        clientId: this.w.clientId,
        productId: this.w.fdProductId,
        submittedOnDate: T(-60),
        depositAmount: 5000,
        depositPeriod: 12,
        depositPeriodFrequencyId: 2,
        ...DF,
        ...extra,
      }),
      'alta plazo fijo',
    ).savingsId as number;
  }
  async activeFd(extra: Record<string, unknown> = {}) {
    const id = await this.submitFd(extra);
    await this.approve(id, T(-60), 'fixeddepositaccounts');
    await this.activate(id, T(-60), 'fixeddepositaccounts');
    return id;
  }
  async submitRd(extra: Record<string, unknown> = {}) {
    return must(
      await this.h.post('/v1/recurringdepositaccounts', {
        clientId: this.w.clientId,
        productId: this.w.rdProductId,
        submittedOnDate: T(-60),
        depositPeriod: 12,
        depositPeriodFrequencyId: 2,
        mandatoryRecommendedDepositAmount: 100,
        recurringFrequency: 1,
        recurringFrequencyType: 2,
        isCalendarInherited: false,
        expectedFirstDepositOnDate: T(-59),
        ...DF,
        ...extra,
      }),
      'alta depósito recurrente',
    ).savingsId as number;
  }
  async activeRd(extra: Record<string, unknown> = {}) {
    const id = await this.submitRd(extra);
    await this.approve(id, T(-60), 'recurringdepositaccounts');
    await this.activate(id, T(-59), 'recurringdepositaccounts');
    return id;
  }
}
