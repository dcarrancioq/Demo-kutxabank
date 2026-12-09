import type { FastifyInstance } from 'fastify';
import { ChartSlabInput, InterestRateChartInput, PeriodFrequencyType } from '@f08/shared';
import { prisma } from '../db';
import { notFound, parse } from '../errors';
import { changesOf, idOf, route } from '../registry';

const R = 'interestRateChart';
const T = 'Tablas de tipos de interés';

export function chartRoutes(app: FastifyInstance) {
  const chart = async (id: number) =>
    (await prisma.interestRateChart.findUnique({
      where: { id },
      include: { slabs: { orderBy: [{ fromPeriod: 'asc' }, { amountRangeFrom: 'asc' }] } },
    })) ?? Promise.reject(notFound('error.msg.interest.rate.chart.id.invalid', 'Tabla de tipos', id));
  const slab = async (chartId: number, id: number) => {
    const s = await prisma.interestRateSlab.findFirst({ where: { id, chartId } });
    if (!s) throw notFound('error.msg.interest.rate.chart.slab.id.invalid', 'Tramo', id);
    return s;
  };
  const strip = <T extends { id: number; chartId: number }>({ id: _i, chartId: _c, ...rest }: T) => rest;

  route(
    app,
    {
      method: 'GET',
      url: '/v1/interestratecharts',
      operationId: 'retrieveAllInterestRateCharts',
      tag: T,
      summary: 'Listar tablas',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0011'],
      contractOperationId: 'retrieveAllInterestRateCharts',
      response: 'list',
    },
    async () =>
      prisma.interestRateChart.findMany({
        include: { slabs: { orderBy: { fromPeriod: 'asc' } } },
        orderBy: { id: 'asc' },
      }),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/interestratecharts/template',
      operationId: 'retrieveTemplateInterestRateChart',
      tag: T,
      summary: 'Plantilla de tabla',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0012'],
      contractOperationId: 'retrieveTemplateInterestRateChart',
      response: 'template',
    },
    async () => ({ periodTypes: PeriodFrequencyType }),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/interestratecharts',
      operationId: 'createInterestRateChart',
      tag: T,
      summary: 'Crear tabla con tramos',
      body: InterestRateChartInput,
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0091'],
      contractOperationId: 'createInterestRateChart',
      response: 'command',
    },
    async (req) => {
      const { chartSlabs, ...data } = parse(R, InterestRateChartInput, req.body);
      const c = await prisma.interestRateChart.create({ data: { ...data, slabs: { create: chartSlabs } } });
      return { resourceId: c.id, changes: { ...data, chartSlabs } };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/interestratecharts/{chartId}',
      operationId: 'retrieveOneInterestRateChart',
      tag: T,
      summary: 'Consultar tabla',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0013'],
      contractOperationId: 'retrieveOneInterestRateChart',
      response: 'object',
    },
    async (req) => chart(idOf(req, 'chartId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/interestratecharts/{chartId}',
      operationId: 'updateInterestRateChart',
      tag: T,
      summary: 'Modificar tabla',
      body: InterestRateChartInput,
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0096'],
      contractOperationId: 'updateInterestRateChart',
      response: 'command',
    },
    async (req) => {
      const { slabs, id, ...current } = await chart(idOf(req, 'chartId'));
      const body = req.body as Record<string, unknown>;
      const { chartSlabs, ...data } = parse(R, InterestRateChartInput, {
        ...current,
        chartSlabs: slabs.map(strip),
        ...body,
      });
      await prisma.$transaction(async (tx) => {
        await tx.interestRateChart.update({ where: { id }, data });
        if (body.chartSlabs) {
          await tx.interestRateSlab.deleteMany({ where: { chartId: id } });
          await tx.interestRateSlab.createMany({ data: chartSlabs.map((s) => ({ ...s, chartId: id })) });
        }
      });
      return { resourceId: id, changes: changesOf(current, body) };
    },
  );
  route(
    app,
    {
      method: 'DELETE',
      url: '/v1/interestratecharts/{chartId}',
      operationId: 'deleteInterestRateChart',
      tag: T,
      summary: 'Eliminar tabla',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0092'],
      contractOperationId: 'deleteInterestRateChart',
      response: 'command',
    },
    async (req) => {
      const c = await chart(idOf(req, 'chartId'));
      await prisma.interestRateChart.delete({ where: { id: c.id } });
      return { resourceId: c.id };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/interestratecharts/{chartId}/chartslabs',
      operationId: 'retrieveAllInterestRateChartSlabs',
      tag: T,
      summary: 'Listar tramos',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0014'],
      contractOperationId: 'retrieveAllInterestRateChartSlabs',
      response: 'list',
    },
    async (req) => (await chart(idOf(req, 'chartId'))).slabs,
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/interestratecharts/{chartId}/chartslabs/template',
      operationId: 'retrieveTemplateInterestRateChartSlab',
      tag: T,
      summary: 'Plantilla de tramo',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0015'],
      contractOperationId: 'retrieveTemplateInterestRateChartSlab',
      response: 'template',
    },
    async (req) => {
      await chart(idOf(req, 'chartId'));
      return { periodTypes: PeriodFrequencyType };
    },
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/interestratecharts/{chartId}/chartslabs',
      operationId: 'createInterestRateChartSlab',
      tag: T,
      summary: 'Crear tramo',
      body: ChartSlabInput,
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0093'],
      contractOperationId: 'createInterestRateChartSlab',
      response: 'command',
    },
    async (req) => {
      const c = await chart(idOf(req, 'chartId'));
      const data = parse(R, ChartSlabInput, req.body);
      const s = await prisma.interestRateSlab.create({ data: { ...data, chartId: c.id } });
      return { resourceId: s.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/interestratecharts/{chartId}/chartslabs/{chartSlabId}',
      operationId: 'retrieveOneInterestRateChartSlab',
      tag: T,
      summary: 'Consultar tramo',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0016'],
      contractOperationId: 'retrieveOneInterestRateChartSlab',
      response: 'object',
    },
    async (req) => slab((await chart(idOf(req, 'chartId'))).id, idOf(req, 'chartSlabId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/interestratecharts/{chartId}/chartslabs/{chartSlabId}',
      operationId: 'updateInterestRateChartSlab',
      tag: T,
      summary: 'Modificar tramo',
      body: ChartSlabInput,
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0095'],
      contractOperationId: 'updateInterestRateChartSlab',
      response: 'command',
    },
    async (req) => {
      const c = await chart(idOf(req, 'chartId'));
      const s = await slab(c.id, idOf(req, 'chartSlabId'));
      const data = parse(R, ChartSlabInput, { ...strip(s), ...(req.body as object) });
      await prisma.interestRateSlab.update({ where: { id: s.id }, data });
      return { resourceId: s.id, changes: changesOf(strip(s), data) };
    },
  );
  route(
    app,
    {
      method: 'DELETE',
      url: '/v1/interestratecharts/{chartId}/chartslabs/{chartSlabId}',
      operationId: 'deleteInterestRateChartSlab',
      tag: T,
      summary: 'Eliminar tramo',
      requirements: ['DOM-F08-FR-002', 'APP-009-FR-0094'],
      contractOperationId: 'deleteInterestRateChartSlab',
      response: 'command',
    },
    async (req) => {
      const c = await chart(idOf(req, 'chartId'));
      const s = await slab(c.id, idOf(req, 'chartSlabId'));
      await prisma.interestRateSlab.delete({ where: { id: s.id } });
      return { resourceId: s.id };
    },
  );
}
