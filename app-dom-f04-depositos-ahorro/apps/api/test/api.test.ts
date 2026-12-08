import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import type { FastifyInstance } from 'fastify';
import { buildApp } from '../src/app';
import { prisma } from '../src/db';
import { fdProductBody } from '../../../functional-tests/src/fixtures';

let app: FastifyInstance;
const AUTH = { authorization: `Basic ${Buffer.from('mifos:password').toString('base64')}` };
const DF = { dateFormat: 'dd MMMM yyyy', locale: 'en' };
const M = [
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
  return `${String(d.getUTCDate()).padStart(2, '0')} ${M[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
};
const call = async (
  method: 'GET' | 'POST' | 'PUT' | 'DELETE',
  url: string,
  payload?: unknown,
  headers: Record<string, string> = AUTH,
) => {
  const r = await app.inject({ method, url, payload: payload as never, headers });
  return { status: r.statusCode, json: r.body ? r.json() : null };
};
const codes = (j: {
  errors?: { userMessageGlobalisationCode: string }[];
  userMessageGlobalisationCode?: string;
}) => [j.userMessageGlobalisationCode, ...(j.errors ?? []).map((e) => e.userMessageGlobalisationCode)];

let clientId: number;
let productId: number;

beforeAll(async () => {
  app = await buildApp();
  clientId = (
    await call('POST', '/v1/clients', {
      officeId: 1,
      legalFormId: 1,
      firstname: 'Ane',
      lastname: 'Test',
      active: true,
      activationDate: T(-100),
      ...DF,
    })
  ).json.clientId;
  productId = (
    await call('POST', '/v1/savingsproducts', {
      name: 'Ahorro test',
      shortName: 'AT01',
      description: 'test',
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
    })
  ).json.resourceId;
});
afterAll(() => app.close());

const newAccount = async () => {
  const id = (
    await call('POST', '/v1/savingsaccounts', { clientId, productId, submittedOnDate: T(-30), ...DF })
  ).json.savingsId as number;
  await call('POST', `/v1/savingsaccounts/${id}?command=approve`, { approvedOnDate: T(-30), ...DF });
  await call('POST', `/v1/savingsaccounts/${id}?command=activate`, { activatedOnDate: T(-30), ...DF });
  return id;
};

describe('plataforma', () => {
  it('GET /health publica el dominio y su estado', async () => {
    expect((await call('GET', '/health', undefined, {})).json).toEqual({
      status: 'UP',
      domain: 'DOM-F04',
      domainStatus: 'PROPOSED',
    });
  });
  it('publica OpenAPI 3.1 con las 91 operaciones heredadas', async () => {
    const doc = (await call('GET', '/openapi.json', undefined, {})).json;
    expect(doc.openapi).toBe('3.1.0');
    const ops = Object.values(doc.paths as Record<string, Record<string, Record<string, unknown>>>).flatMap(
      (p) => Object.values(p),
    );
    expect(ops.filter((o) => o['x-inherited-operation']).length).toBe(91);
  });
  it('exige autenticación (401) y rechaza credenciales erróneas', async () => {
    expect((await call('GET', '/v1/savingsaccounts', undefined, {})).status).toBe(401);
    expect(
      (
        await call('GET', '/v1/savingsaccounts', undefined, {
          authorization: 'Basic ' + Buffer.from('mifos:x').toString('base64'),
        })
      ).status,
    ).toBe(401);
  });
});

describe('cuentas de ahorro', () => {
  it('recorre solicitud → aprobación → activación y emite eventos', async () => {
    const id = await newAccount();
    const a = (await call('GET', `/v1/savingsaccounts/${id}`)).json;
    expect(a.status.id).toBe(300);
    const ev = (await call('GET', '/v1/internal/externalevents')).json as {
      type: string;
      aggregateRootId: number;
    }[];
    const types = ev.filter((e) => e.aggregateRootId === id).map((e) => e.type);
    expect(types).toEqual(
      expect.arrayContaining([
        'SavingsCreateBusinessEvent',
        'SavingsApproveBusinessEvent',
        'SavingsActivateBusinessEvent',
      ]),
    );
  });
  it('rechaza parámetros no admitidos con error.msg.parameter.unsupported', async () => {
    const r = await call('POST', '/v1/savingsaccounts', {
      clientId,
      productId,
      submittedOnDate: T(0),
      foo: 1,
      ...DF,
    });
    expect(r.status).toBe(400);
    expect(codes(r.json)).toContain('error.msg.parameter.unsupported');
  });
  it('ingresa y reintegra con saldo y bloquea el reintegro por saldo insuficiente', async () => {
    const id = await newAccount();
    expect(
      (
        await call('POST', `/v1/savingsaccounts/${id}/transactions?command=deposit`, {
          transactionDate: T(-1),
          transactionAmount: 500,
          paymentTypeId: 1,
          ...DF,
        })
      ).status,
    ).toBe(200);
    expect(
      (
        await call('POST', `/v1/savingsaccounts/${id}/transactions?command=withdrawal`, {
          transactionDate: T(0),
          transactionAmount: 200,
          paymentTypeId: 1,
          ...DF,
        })
      ).status,
    ).toBe(200);
    expect((await call('GET', `/v1/savingsaccounts/${id}`)).json.summary.accountBalance).toBe(300);
    const r = await call('POST', `/v1/savingsaccounts/${id}/transactions?command=withdrawal`, {
      transactionDate: T(0),
      transactionAmount: 1000,
      paymentTypeId: 1,
      ...DF,
    });
    expect(r.status).toBe(403);
    expect(codes(r.json)).toContain('error.msg.savingsaccount.transaction.insufficient.account.balance');
  });
  it('la retención exige motivo (reasonForBlock)', async () => {
    const id = await newAccount();
    const r = await call('POST', `/v1/savingsaccounts/${id}/transactions?command=holdAmount`, {
      transactionDate: T(0),
      transactionAmount: 10,
      ...DF,
    });
    expect(codes(r.json)).toContain('validation.msg.savingsaccount.reasonForBlock.cannot.be.blank');
  });
});

describe('depósitos', () => {
  it('el simulador calcula el importe al vencimiento como el AS-IS', async () => {
    const r = await call(
      'GET',
      '/v1/fixeddepositaccounts/calculate-fd-interest?principalAmount=10000&annualInterestRate=3&tenureInMonths=12&interestCompoundingPeriodInMonths=3&interestPostingPeriodInMonths=3',
    );
    expect(r.status).toBe(200);
    expect(r.json.maturityAmount).toBeCloseTo(10303.39, 2);
  });
});

describe('autorización', () => {
  it('un usuario sin permisos recibe 403', async () => {
    const role = (await call('POST', '/v1/roles', { name: 'Sin permisos', description: 'test' })).json
      .resourceId;
    await call('POST', '/v1/users', {
      username: 'lector',
      firstname: 'L',
      lastname: 'T',
      email: 'l@example.test',
      officeId: 1,
      roles: [role],
      password: 'Fx7#kQ2!mP9@zL',
      repeatPassword: 'Fx7#kQ2!mP9@zL',
      sendPasswordToEmail: false,
    });
    const r = await call('GET', '/v1/savingsaccounts', undefined, {
      authorization: `Basic ${Buffer.from('lector:Fx7#kQ2!mP9@zL').toString('base64')}`,
    });
    expect(r.status).toBe(403);
  });
});

describe('correcciones de revisión', () => {
  it('el depósito de apertura cubre la comisión de activación', async () => {
    const chargeId = (
      await call('POST', '/v1/charges', {
        name: 'Apertura test',
        currencyCode: 'EUR',
        chargeAppliesTo: 2,
        chargeTimeType: 3,
        chargeCalculationType: 1,
        chargePaymentMode: 0,
        amount: 5,
        active: true,
        penalty: false,
        locale: 'en',
      })
    ).json.resourceId;
    const id = (
      await call('POST', '/v1/savingsaccounts', {
        clientId,
        productId,
        submittedOnDate: T(-10),
        minRequiredOpeningBalance: 100,
        charges: [{ chargeId, amount: 5 }],
        ...DF,
      })
    ).json.savingsId as number;
    await call('POST', `/v1/savingsaccounts/${id}?command=approve`, { approvedOnDate: T(-10), ...DF });
    const r = await call('POST', `/v1/savingsaccounts/${id}?command=activate`, {
      activatedOnDate: T(-10),
      ...DF,
    });
    expect(r.status).toBe(200);
    expect((await call('GET', `/v1/savingsaccounts/${id}`)).json.summary.accountBalance).toBe(95);
  });

  it('un plazo fijo vencido se liquida al cerrar y no es accesible por las rutas de ahorro', async () => {
    const fdProduct = (await call('POST', '/v1/fixeddepositproducts', fdProductBody('rv1'))).json.resourceId;
    const id = (
      await call('POST', '/v1/fixeddepositaccounts', {
        clientId,
        productId: fdProduct,
        submittedOnDate: T(-60),
        depositAmount: 1000,
        depositPeriod: 12,
        depositPeriodFrequencyId: 2,
        externalId: 'fd-ext-rv1',
        ...DF,
      })
    ).json.savingsId as number;
    await call('POST', `/v1/fixeddepositaccounts/${id}?command=approve`, { approvedOnDate: T(-60), ...DF });
    await call('POST', `/v1/fixeddepositaccounts/${id}?command=activate`, { activatedOnDate: T(-60), ...DF });
    expect((await call('GET', '/v1/savingsaccounts/external-id/fd-ext-rv1')).status).toBe(404);
    // Vencimiento simulado: el job de vencimientos marca la cuenta como vencida (800) en su fecha de vencimiento.
    const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
    await prisma.depositAccountTermAndPreclosure.updateMany({
      where: { savings_account_id: id },
      data: { maturity_date: yesterday },
    });
    await prisma.savingsAccount.update({ where: { id }, data: { status_enum: 800 } });
    const r = await call('POST', `/v1/fixeddepositaccounts/${id}?command=close`, {
      closedOnDate: T(0),
      onAccountClosureId: 100,
      ...DF,
    });
    expect(r.status).toBe(200);
    expect((await prisma.savingsAccount.findUnique({ where: { id } }))!.account_balance_derived).toBe(0);
  });

  it('un usuario dado de alta sin contraseña (envío por correo) no entra con una contraseña predecible', async () => {
    const r = await call('POST', '/v1/users', {
      username: 'correo',
      firstname: 'C',
      lastname: 'T',
      email: 'c@example.test',
      officeId: 1,
      roles: [1],
      sendPasswordToEmail: true,
    });
    expect(r.status).toBe(200);
    const login = await call('GET', '/v1/savingsaccounts', undefined, {
      authorization: `Basic ${Buffer.from('correo:undefined').toString('base64')}`,
    });
    expect(login.status).toBe(401);
  });
});
