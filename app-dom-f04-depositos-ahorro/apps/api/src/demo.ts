/** Datos sintéticos de demostración (F04_DEMO=1): crea clientes, productos y cuentas a través de la propia API. */
import type { FastifyInstance } from 'fastify';
import { prisma } from './db';

const DF = { dateFormat: 'dd MMMM yyyy', locale: 'en' };
const MONTHS = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];
const T = (days: number) => {
  const d = new Date(Date.now() + days * 86400000);
  return `${String(d.getUTCDate()).padStart(2, '0')} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
};
const chart = (rates: [number, number, number][]) => [
  {
    fromDate: '01 January 2026',
    ...DF,
    chartSlabs: rates.map(([fromPeriod, toPeriod, annualInterestRate]) => ({
      periodType: 2,
      fromPeriod,
      toPeriod,
      annualInterestRate,
    })),
  },
];
const dep = {
  currencyCode: 'EUR',
  digitsAfterDecimal: 2,
  inMultiplesOf: 0,
  interestCompoundingPeriodType: 4,
  interestPostingPeriodType: 4,
  interestCalculationType: 1,
  interestCalculationDaysInYearType: 365,
  accountingRule: 1,
  minDepositTerm: 3,
  minDepositTermTypeId: 2,
  maxDepositTerm: 60,
  maxDepositTermTypeId: 2,
  minDepositAmount: 100,
  maxDepositAmount: 500000,
  preClosurePenalApplicable: true,
  preClosurePenalInterest: 0.5,
  preClosurePenalInterestOnTypeId: 1,
  ...DF,
};

export async function loadDemo(app: FastifyInstance) {
  if ((await prisma.savingsAccount.count()) > 0) return;
  const auth = `Basic ${Buffer.from(`mifos:${process.env.F04_ADMIN_PASSWORD ?? 'password'}`).toString('base64')}`;
  const call = async (method: 'POST' | 'GET', url: string, payload?: unknown) => {
    const r = await app.inject({ method, url, payload: payload as never, headers: { authorization: auth } });
    if (r.statusCode >= 400) throw new Error(`${method} ${url} → ${r.statusCode} ${r.body}`);
    return r.json();
  };
  const names = [
    ['Ane', 'Etxeberria'],
    ['Mikel', 'Agirre'],
    ['Leire', 'Urrutia'],
    ['Jon', 'Zubizarreta'],
    ['Maite', 'Arrieta'],
    ['Iker', 'Goikoetxea'],
  ];
  const clients: number[] = [];
  for (const [firstname, lastname] of names)
    clients.push(
      (
        await call('POST', '/v1/clients', {
          officeId: 1,
          legalFormId: 1,
          firstname,
          lastname,
          active: true,
          activationDate: T(-400),
          ...DF,
        })
      ).clientId,
    );
  const monthly = (
    await call('POST', '/v1/charges', {
      name: 'Cuota de mantenimiento',
      currencyCode: 'EUR',
      chargeAppliesTo: 2,
      chargeCalculationType: 1,
      chargePaymentMode: 0,
      active: true,
      penalty: false,
      chargeTimeType: 7,
      amount: 2,
      feeOnMonthDay: '01 January',
      monthDayFormat: 'dd MMMM',
      feeInterval: 1,
      locale: 'en',
    })
  ).resourceId;
  const sp = (
    await call('POST', '/v1/savingsproducts', {
      name: 'Cuenta Ahorro Online',
      shortName: 'CAON',
      description: 'Cuenta de ahorro sin comisiones con remuneración diaria',
      currencyCode: 'EUR',
      digitsAfterDecimal: 2,
      inMultiplesOf: 0,
      nominalAnnualInterestRate: 1.5,
      interestCompoundingPeriodType: 1,
      interestPostingPeriodType: 4,
      interestCalculationType: 1,
      interestCalculationDaysInYearType: 365,
      accountingRule: 1,
      locale: 'en',
    })
  ).resourceId;
  const sp2 = (
    await call('POST', '/v1/savingsproducts', {
      name: 'Cuenta Nómina',
      shortName: 'CNOM',
      description: 'Cuenta a la vista vinculada a nómina',
      currencyCode: 'EUR',
      digitsAfterDecimal: 2,
      inMultiplesOf: 0,
      nominalAnnualInterestRate: 0.25,
      interestCompoundingPeriodType: 4,
      interestPostingPeriodType: 4,
      interestCalculationType: 1,
      interestCalculationDaysInYearType: 365,
      accountingRule: 1,
      locale: 'en',
    })
  ).resourceId;
  const fd = (
    await call('POST', '/v1/fixeddepositproducts', {
      name: 'Depósito Plazo Fijo 12M',
      shortName: 'DPF12',
      description: 'Depósito a plazo con tipo por tramos',
      ...dep,
      depositAmount: 10000,
      charts: chart([
        [1, 6, 2.25],
        [7, 12, 3],
        [13, 60, 3.25],
      ]),
    })
  ).resourceId;
  const rd = (
    await call('POST', '/v1/recurringdepositproducts', {
      name: 'Ahorro Programado',
      shortName: 'APRG',
      description: 'Aportaciones mensuales con interés garantizado',
      ...dep,
      depositAmount: 100,
      isMandatoryDeposit: false,
      allowWithdrawal: false,
      adjustAdvanceTowardsFuturePayments: false,
      charts: chart([[1, 60, 2.5]]),
    })
  ).resourceId;
  const open = async (path: string, body: Record<string, unknown>, on: string, activate = true) => {
    const r = await call('POST', `/v1/${path}`, { submittedOnDate: on, ...DF, ...body });
    const id = r.savingsId ?? r.resourceId;
    await call('POST', `/v1/${path}/${id}?command=approve`, { approvedOnDate: on, ...DF });
    if (activate) await call('POST', `/v1/${path}/${id}?command=activate`, { activatedOnDate: on, ...DF });
    return id as number;
  };
  for (let i = 0; i < clients.length; i++) {
    const s = await open(
      'savingsaccounts',
      { clientId: clients[i], productId: i % 2 ? sp2 : sp },
      T(-300 + i * 10),
    );
    for (let m = 0; m < 8; m++) {
      await call('POST', `/v1/savingsaccounts/${s}/transactions?command=deposit`, {
        transactionDate: T(-290 + i * 10 + m * 30),
        transactionAmount: 800 + i * 350 + m * 40,
        paymentTypeId: 1,
        ...DF,
      });
      if (m % 2)
        await call('POST', `/v1/savingsaccounts/${s}/transactions?command=withdrawal`, {
          transactionDate: T(-285 + i * 10 + m * 30),
          transactionAmount: 250 + m * 20,
          paymentTypeId: 1,
          ...DF,
        });
    }
    if (i === 1)
      await call('POST', `/v1/savingsaccounts/${s}/charges`, {
        chargeId: monthly,
        amount: 2,
        feeOnMonthDay: '01 January',
        monthDayFormat: 'dd MMMM',
        feeInterval: 1,
        locale: 'en',
      });
    if (i === 2)
      await call('POST', `/v1/savingsaccounts/${s}/transactions?command=holdAmount`, {
        transactionDate: T(-5),
        transactionAmount: 300,
        reasonForBlock: 'Embargo judicial (sintético)',
        ...DF,
      });
    if (i === 3)
      await call('POST', `/v1/savingsaccounts/${s}?command=blockDebit`, {
        reasonForBlock: 'Revisión de cumplimiento',
      });
    await call('POST', `/v1/savingsaccounts/${s}?command=postInterest`, {});
  }
  await open('savingsaccounts', { clientId: clients[5], productId: sp }, T(-2), false);
  for (let i = 0; i < 4; i++)
    await open(
      'fixeddepositaccounts',
      {
        clientId: clients[i],
        productId: fd,
        depositAmount: 5000 + i * 7500,
        depositPeriod: [6, 12, 18, 24][i],
        depositPeriodFrequencyId: 2,
      },
      T(-200 + i * 40),
    );
  for (let i = 2; i < 5; i++) {
    const r = await open(
      'recurringdepositaccounts',
      {
        clientId: clients[i],
        productId: rd,
        mandatoryRecommendedDepositAmount: 100 + i * 50,
        depositPeriod: 24,
        depositPeriodFrequencyId: 2,
        recurringFrequency: 1,
        recurringFrequencyType: 2,
        isCalendarInherited: false,
        expectedFirstDepositOnDate: T(-179),
      },
      T(-180),
    );
    for (let m = 0; m < 5; m++)
      await call('POST', `/v1/recurringdepositaccounts/${r}/transactions?command=deposit`, {
        transactionDate: T(-179 + m * 30),
        transactionAmount: 100 + i * 50,
        paymentTypeId: 1,
        ...DF,
      });
  }
  app.log.info('Datos de demostración DOM-F04 cargados');
}
