import type { FastifyInstance } from 'fastify';
import {
  AccountNumberFormatInput,
  AccountNumberFormatUpdate,
  AccountNumberPrefixType,
  EntityAccountType,
  FloatingRateInput,
  FundInput,
  PREFIXES_BY_ACCOUNT_TYPE,
  RateAppliesTo,
  RateInput,
} from '@f08/shared';
import { prisma } from '../db';
import { integrity, notFound, parse } from '../errors';
import { changesOf, idOf, route } from '../registry';

const today = () => new Date().toISOString().slice(0, 10);

export function referenceRoutes(app: FastifyInstance) {
  // ------------------------------------------------------------ Fondos (DOM-F08-FR-009)
  const fundUnique = async (name?: string, externalId?: string | null, self?: number) => {
    if (name && (await prisma.fund.findFirst({ where: { name, NOT: { id: self } } })))
      throw integrity('error.msg.fund.duplicate.name', `Ya existe un fondo con nombre ${name}`, 'name');
    if (externalId && (await prisma.fund.findFirst({ where: { externalId, NOT: { id: self } } })))
      throw integrity(
        'error.msg.fund.duplicate.externalId',
        `Ya existe un fondo con externalId ${externalId}`,
        'externalId',
      );
  };
  const fund = async (id: number) =>
    (await prisma.fund.findUnique({ where: { id } })) ??
    Promise.reject(notFound('error.msg.fund.id.invalid', 'Fondo', id));

  route(
    app,
    {
      method: 'GET',
      url: '/v1/funds',
      operationId: 'retrieveFunds',
      tag: 'Fondos',
      summary: 'Listar fondos',
      requirements: ['DOM-F08-FR-009', 'APP-013-FR-0003'],
      contractOperationId: 'retrieveFunds',
      response: 'list',
    },
    async () => prisma.fund.findMany({ orderBy: { id: 'asc' } }),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/funds',
      operationId: 'createFund',
      tag: 'Fondos',
      summary: 'Crear fondo',
      body: FundInput,
      requirements: ['DOM-F08-FR-009', 'APP-013-FR-0024'],
      contractOperationId: 'createFund',
      response: 'command',
    },
    async (req) => {
      const data = parse('fund', FundInput, req.body);
      await fundUnique(data.name, data.externalId);
      const f = await prisma.fund.create({ data });
      return { resourceId: f.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/funds/{fundId}',
      operationId: 'retrieveFund',
      tag: 'Fondos',
      summary: 'Consultar fondo',
      requirements: ['DOM-F08-FR-009', 'APP-013-FR-0004'],
      contractOperationId: 'retrieveFund',
      response: 'object',
    },
    async (req) => fund(idOf(req, 'fundId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/funds/{fundId}',
      operationId: 'updateFund',
      tag: 'Fondos',
      summary: 'Modificar fondo',
      body: FundInput.partial(),
      requirements: ['DOM-F08-FR-009', 'APP-013-FR-0025'],
      contractOperationId: 'updateFund',
      response: 'command',
    },
    async (req) => {
      const current = await fund(idOf(req, 'fundId'));
      const data = parse('fund', FundInput, { ...current, ...(req.body as object) });
      await fundUnique(data.name, data.externalId, current.id);
      await prisma.fund.update({ where: { id: current.id }, data });
      return { resourceId: current.id, changes: changesOf(current, data) };
    },
  );

  // ------------------------------------------------------------ Tipos (DOM-F08-FR-007)
  const rate = async (id: number) =>
    (await prisma.rate.findUnique({ where: { id } })) ??
    Promise.reject(notFound('error.msg.rate.id.invalid', 'Tipo', id));
  route(
    app,
    {
      method: 'GET',
      url: '/v1/rates',
      operationId: 'retrieveAllRates',
      tag: 'Tipos',
      summary: 'Listar tipos',
      requirements: ['DOM-F08-FR-007', 'APP-013-FR-0010'],
      contractOperationId: 'retrieveAllRates',
      response: 'list',
    },
    async () =>
      (await prisma.rate.findMany({ orderBy: { id: 'asc' } })).map((r) => ({
        ...r,
        productApplyOptions: RateAppliesTo,
      })),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/rates',
      operationId: 'createRate',
      tag: 'Tipos',
      summary: 'Crear tipo',
      body: RateInput,
      requirements: ['DOM-F08-FR-007', 'APP-013-FR-0026'],
      contractOperationId: 'createRate',
      response: 'command',
    },
    async (req) => {
      const data = parse('rate', RateInput, req.body);
      const r = await prisma.rate.create({ data });
      return { resourceId: r.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/rates/{rateId}',
      operationId: 'retrieveOneRate',
      tag: 'Tipos',
      summary: 'Consultar tipo',
      requirements: ['DOM-F08-FR-007', 'APP-013-FR-0011'],
      contractOperationId: 'retrieveOneRate',
      response: 'object',
    },
    async (req) => rate(idOf(req, 'rateId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/rates/{rateId}',
      operationId: 'updateRate',
      tag: 'Tipos',
      summary: 'Modificar tipo',
      body: RateInput.partial(),
      requirements: ['DOM-F08-FR-007', 'APP-013-FR-0027'],
      contractOperationId: 'updateRate',
      response: 'command',
    },
    async (req) => {
      const current = await rate(idOf(req, 'rateId'));
      const data = parse('rate', RateInput, { ...current, ...(req.body as object) });
      await prisma.rate.update({ where: { id: current.id }, data });
      return { resourceId: current.id, changes: changesOf(current, data) };
    },
  );

  // ------------------------------------------------------------ Tipos flotantes (DOM-F08-FR-011)
  const floating = async (id: number) =>
    (await prisma.floatingRate.findUnique({
      where: { id },
      include: { periods: { orderBy: { fromDate: 'asc' } } },
    })) ?? Promise.reject(notFound('error.msg.floatingrate.id.invalid', 'Tipo flotante', id));
  const floatingRules = async (
    data: {
      name: string;
      isBaseLendingRate: boolean;
      ratePeriods: { isDifferentialToBaseLendingRate: boolean }[];
    },
    self?: number,
  ) => {
    if (await prisma.floatingRate.findFirst({ where: { name: data.name, NOT: { id: self } } }))
      throw integrity(
        'error.msg.floatingrates.duplicate.name',
        `Ya existe un tipo flotante con nombre ${data.name}`,
        'name',
      );
    if (data.ratePeriods.some((p) => p.isDifferentialToBaseLendingRate)) {
      const blr = await prisma.floatingRate.findFirst({
        where: { isBaseLendingRate: true, isActive: true, NOT: { id: self } },
      });
      if (!blr && !data.isBaseLendingRate)
        throw integrity(
          'error.msg.floatingrate.base.lending.rate.not.found',
          'No existe tipo de referencia (base lending rate) activo',
          'ratePeriods',
        );
    }
  };
  route(
    app,
    {
      method: 'GET',
      url: '/v1/floatingrates',
      operationId: 'retrieveAllFloatingRates',
      tag: 'Tipos flotantes',
      summary: 'Listar tipos flotantes',
      requirements: ['DOM-F08-FR-011', 'APP-013-FR-0001'],
      contractOperationId: 'retrieveAllFloatingRates',
      response: 'list',
    },
    async () =>
      prisma.floatingRate.findMany({
        include: { periods: { orderBy: { fromDate: 'asc' } } },
        orderBy: { id: 'asc' },
      }),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/floatingrates',
      operationId: 'createFloatingRate',
      tag: 'Tipos flotantes',
      summary: 'Crear tipo flotante',
      body: FloatingRateInput,
      requirements: ['DOM-F08-FR-011', 'APP-013-FR-0028'],
      contractOperationId: 'createFloatingRate',
      response: 'command',
    },
    async (req) => {
      const data = parse('floatingRate', FloatingRateInput, req.body);
      await floatingRules(data);
      const { ratePeriods, ...rest } = data;
      const r = await prisma.floatingRate.create({ data: { ...rest, periods: { create: ratePeriods } } });
      return { resourceId: r.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/floatingrates/{floatingRateId}',
      operationId: 'retrieveOneFloatingRate',
      tag: 'Tipos flotantes',
      summary: 'Consultar tipo flotante',
      requirements: ['DOM-F08-FR-011', 'APP-013-FR-0002'],
      contractOperationId: 'retrieveOneFloatingRate',
      response: 'object',
    },
    async (req) => floating(idOf(req, 'floatingRateId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/floatingrates/{floatingRateId}',
      operationId: 'updateFloatingRate',
      tag: 'Tipos flotantes',
      summary: 'Modificar tipo flotante',
      body: FloatingRateInput,
      requirements: ['DOM-F08-FR-011', 'APP-013-FR-0029'],
      contractOperationId: 'updateFloatingRate',
      response: 'command',
    },
    async (req) => {
      const current = await floating(idOf(req, 'floatingRateId'));
      const body = req.body as Record<string, unknown>;
      const data = parse('floatingRate', FloatingRateInput, {
        name: current.name,
        isBaseLendingRate: current.isBaseLendingRate,
        isActive: current.isActive,
        ratePeriods: current.periods.map(({ fromDate, interestRate, isDifferentialToBaseLendingRate }) => ({
          fromDate,
          interestRate,
          isDifferentialToBaseLendingRate,
        })),
        ...body,
      });
      await floatingRules(data, current.id);
      const { ratePeriods, ...rest } = data;
      await prisma.$transaction([
        prisma.floatingRatePeriod.deleteMany({ where: { floatingRateId: current.id } }),
        prisma.floatingRate.update({
          where: { id: current.id },
          data: { ...rest, periods: { create: ratePeriods } },
        }),
      ]);
      return { resourceId: current.id, changes: changesOf({ ...current, ratePeriods: undefined }, body) };
    },
  );

  // ------------------------------------------------------------ Formatos de número de cuenta (DOM-F08-FR-008)
  const anf = async (id: number) =>
    (await prisma.accountNumberFormat.findUnique({ where: { id } })) ??
    Promise.reject(notFound('error.msg.accountnumberformat.id.invalid', 'Formato de número de cuenta', id));
  route(
    app,
    {
      method: 'GET',
      url: '/v1/accountnumberformats',
      operationId: 'retrieveAllAccountNumberFormats',
      tag: 'Formatos de número de cuenta',
      summary: 'Listar formatos',
      requirements: ['DOM-F08-FR-008', 'APP-001-FR-0001'],
      contractOperationId: 'retrieveAllAccountNumberFormats',
      response: 'list',
    },
    async () => prisma.accountNumberFormat.findMany({ orderBy: { accountType: 'asc' } }),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/accountnumberformats/template',
      operationId: 'retrieveTemplateAccountNumberFormat',
      tag: 'Formatos de número de cuenta',
      summary: 'Plantilla',
      requirements: ['DOM-F08-FR-008', 'APP-001-FR-0002'],
      contractOperationId: 'retrieveTemplateAccountNumberFormat',
      response: 'template',
    },
    async () => ({
      accountTypeOptions: EntityAccountType,
      prefixTypeOptions: Object.fromEntries(
        Object.entries(PREFIXES_BY_ACCOUNT_TYPE).map(([k, v]) => [
          k,
          AccountNumberPrefixType.filter((p) => v.includes(p.id)),
        ]),
      ),
    }),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/accountnumberformats',
      operationId: 'createAccountNumberFormat',
      tag: 'Formatos de número de cuenta',
      summary: 'Crear formato',
      body: AccountNumberFormatInput,
      requirements: ['DOM-F08-FR-008', 'APP-001-FR-0026'],
      contractOperationId: 'createAccountNumberFormat',
      response: 'command',
    },
    async (req) => {
      const data = parse('accountNumberFormat', AccountNumberFormatInput, req.body);
      if (await prisma.accountNumberFormat.findUnique({ where: { accountType: data.accountType } }))
        throw integrity(
          'error.msg.accountnumberformat.duplicate.accounttype',
          `Ya existen preferencias de formato para el tipo de cuenta ${data.accountType}`,
          'accountType',
        );
      const r = await prisma.accountNumberFormat.create({ data });
      return { resourceId: r.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/accountnumberformats/{accountNumberFormatId}',
      operationId: 'retrieveOneAccountNumberFormat',
      tag: 'Formatos de número de cuenta',
      summary: 'Consultar formato',
      requirements: ['DOM-F08-FR-008', 'APP-001-FR-0003'],
      contractOperationId: 'retrieveOneAccountNumberFormat',
      response: 'object',
    },
    async (req) => anf(idOf(req, 'accountNumberFormatId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/accountnumberformats/{accountNumberFormatId}',
      operationId: 'updateAccountNumberFormat',
      tag: 'Formatos de número de cuenta',
      summary: 'Modificar formato',
      body: AccountNumberFormatUpdate,
      requirements: ['DOM-F08-FR-008', 'APP-001-FR-0028'],
      contractOperationId: 'updateAccountNumberFormat',
      response: 'command',
    },
    async (req) => {
      const current = await anf(idOf(req, 'accountNumberFormatId'));
      const patch = parse('accountNumberFormat', AccountNumberFormatUpdate, req.body);
      const data = parse('accountNumberFormat', AccountNumberFormatInput, { ...current, ...patch });
      await prisma.accountNumberFormat.update({
        where: { id: current.id },
        data: { prefixType: data.prefixType, prefixCharacter: data.prefixCharacter ?? null },
      });
      return { resourceId: current.id, changes: changesOf(current, patch) };
    },
  );
  route(
    app,
    {
      method: 'DELETE',
      url: '/v1/accountnumberformats/{accountNumberFormatId}',
      operationId: 'deleteAccountNumberFormat',
      tag: 'Formatos de número de cuenta',
      summary: 'Eliminar formato',
      requirements: ['DOM-F08-FR-008', 'APP-001-FR-0027'],
      contractOperationId: 'deleteAccountNumberFormat',
      response: 'command',
    },
    async (req) => {
      const current = await anf(idOf(req, 'accountNumberFormatId'));
      await prisma.accountNumberFormat.delete({ where: { id: current.id } });
      return { resourceId: current.id };
    },
  );
}

export { today };
