import type { FastifyInstance } from 'fastify';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { buildApp } from '../src/app';
import { prisma } from '../src/db';

let app: FastifyInstance;
beforeAll(async () => {
  app = await buildApp();
  await app.ready();
});
afterAll(async () => {
  await app.close();
  await prisma.$disconnect();
});

const call = async (method: 'GET' | 'POST' | 'PUT' | 'DELETE', url: string, payload?: unknown) => {
  const r = await app.inject({ method, url, payload: payload as never });
  return { status: r.statusCode, body: r.body ? r.json() : null };
};

describe('Contrato OpenAPI 3.1', () => {
  it('publica OpenAPI 3.1 con trazabilidad en cada operación', async () => {
    const { body } = await call('GET', '/openapi.json');
    expect(body.openapi).toBe('3.1.0');
    const ops = Object.values(
      body.paths as Record<string, Record<string, { 'x-requirements': string[] }>>,
    ).flatMap((p) => Object.values(p));
    expect(ops.length).toBeGreaterThanOrEqual(79);
    ops.forEach((o) => expect(o['x-requirements'].length).toBeGreaterThan(0));
    expect(JSON.stringify(body)).not.toContain('#/$defs/');
  });
  it('implementa 71 de las 72 operaciones del contrato TO-BE y documenta la pendiente', async () => {
    const { body } = await call('GET', '/v1/catalog/traceability');
    expect(body.contract.total).toBe(72);
    expect(body.contract.implemented).toBe(71);
    const missing = body.contract.operations.filter((o: { implemented: boolean }) => !o.implemented);
    expect(missing[0].note).toBeTruthy();
    expect(body.functionalRequirements).toHaveLength(13);
  });
});

describe('Fondos (DOM-F08-FR-009)', () => {
  it('crea, consulta, modifica y rechaza duplicados', async () => {
    const c = await call('POST', '/v1/funds', { name: 'Fondo test', externalId: 'FT-1' });
    expect(c.status).toBe(200);
    const id = c.body.resourceId;
    expect((await call('GET', `/v1/funds/${id}`)).body.name).toBe('Fondo test');
    const dup = await call('POST', '/v1/funds', { name: 'Fondo test' });
    expect(dup.status).toBe(403);
    expect(dup.body.userMessageGlobalisationCode).toBe('error.msg.fund.duplicate.name');
    const u = await call('PUT', `/v1/funds/${id}`, { name: 'Fondo test 2' });
    expect(u.body.changes).toEqual({ name: 'Fondo test 2' });
  });
  it('responde 404 con el formato de error AS-IS', async () => {
    const r = await call('GET', '/v1/funds/99999');
    expect(r.status).toBe(404);
    expect(r.body.userMessageGlobalisationCode).toBe('error.msg.fund.id.invalid');
  });
  it('mapea errores de validación con su requisito heredado', async () => {
    const r = await call('POST', '/v1/funds', { name: '' });
    expect(r.status).toBe(400);
    expect(r.body.errors[0]).toMatchObject({ parameterName: 'name', requirementId: 'APP-013-VAL-0012' });
  });
});

describe('Cargos (DOM-F08-FR-006)', () => {
  it('no permite eliminar un cargo usado por un producto de préstamo (APP-013-BR-0004)', async () => {
    const charges = (await call('GET', '/v1/charges')).body;
    const used = charges.find((c: { _count: { loanProducts: number } }) => c._count.loanProducts > 0);
    const r = await call('DELETE', `/v1/charges/${used.id}`);
    expect(r.status).toBe(403);
    expect(r.body.userMessageGlobalisationCode).toBe(
      'error.msg.charge.cannot.be.deleted.it.is.already.used.in.loan',
    );
  });
  it('borrado lógico de un cargo no usado', async () => {
    const c = await call('POST', '/v1/charges', {
      name: 'Temporal',
      currencyCode: 'EUR',
      chargeAppliesTo: 3,
      chargeTimeType: 2,
      chargeCalculationType: 1,
      amount: 1,
    });
    expect((await call('DELETE', `/v1/charges/${c.body.resourceId}`)).status).toBe(200);
    expect((await call('GET', `/v1/charges/${c.body.resourceId}`)).status).toBe(404);
  });
});

describe('Impuestos (DOM-F08-FR-004)', () => {
  it('cambiar el porcentaje genera histórico con nueva vigencia', async () => {
    const c = await call('POST', '/v1/taxes/component', { name: 'Tasa test', percentage: 5 });
    const id = c.body.resourceId;
    const future = new Date(Date.now() + 5 * 864e5).toISOString().slice(0, 10);
    expect(
      (await call('PUT', `/v1/taxes/component/${id}`, { percentage: 6, startDate: future })).status,
    ).toBe(200);
    const after = (await call('GET', `/v1/taxes/component/${id}`)).body;
    expect(after.percentage).toBe(6);
    expect(after.history).toHaveLength(1);
    expect(after.history[0]).toMatchObject({ percentage: 5, endDate: future });
  });
  it('no permite fecha de inicio pasada', async () => {
    const r = await call('POST', '/v1/taxes/component', {
      name: 'Pasada',
      percentage: 5,
      startDate: '2000-01-01',
    });
    expect(r.status).toBe(400);
  });
});

describe('Productos de préstamo (DOM-F08-FR-001)', () => {
  const body = {
    name: 'Préstamo E2E',
    shortName: 'PE2E',
    externalId: 'LP-E2E',
    currencyCode: 'EUR',
    digitsAfterDecimal: 2,
    principal: 5000,
    numberOfRepayments: 12,
    repaymentEvery: 1,
    repaymentFrequencyType: 2,
    interestRatePerPeriod: 6,
    interestRateFrequencyType: 3,
    amortizationType: 1,
    interestType: 0,
    interestCalculationPeriodType: 1,
    transactionProcessingStrategyCode: 'mifos-standard-strategy',
    daysInYearType: 365,
    daysInMonthType: 30,
    accountingRule: 1,
  };
  it('crea, consulta por externalId y rechaza nombre corto duplicado', async () => {
    const c = await call('POST', '/v1/loanproducts', body);
    expect(c.status).toBe(200);
    const byExt = await call('GET', '/v1/loanproducts/external-id/LP-E2E');
    expect(byExt.body).toMatchObject({ id: c.body.resourceId, status: 'ACTIVE' });
    const dup = await call('POST', '/v1/loanproducts', { ...body, name: 'Otro', externalId: null });
    expect(dup.body.userMessageGlobalisationCode).toBe('error.msg.product.loan.duplicate.short.name');
  });
  it('rechaza asociar un cargo que no aplica a préstamos', async () => {
    const charges = (await call('GET', '/v1/charges')).body;
    const savings = charges.find((c: { chargeAppliesTo: number }) => c.chargeAppliesTo === 2);
    const r = await call('POST', '/v1/loanproducts', {
      ...body,
      name: 'X',
      shortName: 'X',
      externalId: null,
      charges: [savings.id],
    });
    expect(r.body.userMessageGlobalisationCode).toBe('error.msg.charge.cannot.be.applied.to.loan');
  });
  it('modificación parcial conserva el resto y revalida reglas', async () => {
    const id = (await call('GET', '/v1/loanproducts/external-id/LP-E2E')).body.id;
    expect(
      (await call('PUT', `/v1/loanproducts/${id}`, { interestRatePerPeriod: 6.5 })).body.changes,
    ).toEqual({ interestRatePerPeriod: 6.5 });
    const bad = await call('PUT', `/v1/loanproducts/${id}`, { isLinkedToFloatingInterestRates: true });
    expect(bad.status).toBe(400);
  });
  it('la mezcla de productos es bidireccional', async () => {
    const list = (await call('GET', '/v1/loanproducts')).body;
    const [a, b] = list;
    await call('PUT', `/v1/loanproducts/${a.id}/productmix`, { restrictedProducts: [b.id] });
    const mixB = (await call('GET', `/v1/loanproducts/${b.id}/productmix`)).body;
    expect(mixB.restrictedProducts.map((p: { id: number }) => p.id)).toContain(a.id);
  });
});

describe('Acciones y dividendos (DOM-F08-FR-005)', () => {
  it('sólo acepta type=share', async () => {
    expect((await call('GET', '/v1/products/loan')).status).toBe(404);
  });
  it('aprueba un dividendo una sola vez y no permite borrarlo aprobado', async () => {
    const share = (await call('GET', '/v1/products/share')).body.find(
      (s: { sharesIssued: number }) => s.sharesIssued > 0,
    );
    const c = await call('POST', `/v1/shareproduct/${share.id}/dividend`, {
      dividendPeriodStartDate: '2025-01-01',
      dividendPeriodEndDate: '2025-12-31',
      dividendAmount: 1000,
    });
    const url = `/v1/shareproduct/${share.id}/dividend/${c.body.resourceId}`;
    expect((await call('PUT', `${url}?command=approve`)).status).toBe(200);
    expect((await call('PUT', `${url}?command=approve`)).body.userMessageGlobalisationCode).toBe(
      'alreay.approved',
    );
    expect((await call('DELETE', url)).status).toBe(400);
  });
  it('sin acciones emitidas no hay acciones elegibles (APP-010-BR-0017)', async () => {
    const share = (await call('GET', '/v1/products/share')).body.find(
      (s: { sharesIssued: number }) => s.sharesIssued === 0,
    );
    const r = await call('POST', `/v1/shareproduct/${share.id}/dividend`, {
      dividendPeriodStartDate: '2025-01-01',
      dividendPeriodEndDate: '2025-12-31',
      dividendAmount: 10,
    });
    expect(r.body.userMessageGlobalisationCode).toBe('eligible.shares.not.found');
  });
});

describe('Persistencia SQLite', () => {
  it('los datos sobreviven a una nueva instancia de la aplicación', async () => {
    const other = await buildApp();
    const r = await other.inject({ method: 'GET', url: '/v1/loanproducts/external-id/LP-E2E' });
    expect(r.statusCode).toBe(200);
    await other.close();
  });
});
