import type { FastifyInstance, FastifyRequest } from 'fastify';
import {
  AccountingRuleType,
  DividendStatus,
  PeriodFrequencyType,
  ShareDividendInput,
  ShareProductInput,
  ShareProductUpdate,
} from '@f08/shared';
import { prisma } from '../db';
import { ApiFailure, integrity, invalid, notFound, parse } from '../errors';
import { changesOf, idOf, route } from '../registry';

const T = 'Productos de acciones';
const D = 'Dividendos de acciones';

export function shareRoutes(app: FastifyInstance) {
  const checkType = (req: FastifyRequest) => {
    const type = (req.params as { type: string }).type;
    if (type !== 'share') throw notFound('error.msg.product.type.invalid', 'Tipo de producto', type);
  };
  const product = async (id: number) =>
    (await prisma.shareProduct.findUnique({
      where: { id },
      include: { marketPrices: { orderBy: { fromDate: 'asc' } }, dividends: true },
    })) ?? Promise.reject(notFound('error.msg.shareproduct.id.invalid', 'Producto de acciones', id));
  const unique = async (name: string, self?: number) => {
    if (await prisma.shareProduct.findFirst({ where: { name, NOT: { id: self } } }))
      throw integrity(
        'error.msg.shareproduct.duplicate.name',
        `Ya existe un producto de acciones con nombre ${name}`,
        'name',
      );
  };

  route(
    app,
    {
      method: 'GET',
      url: '/v1/products/{type}',
      operationId: 'retrieveAllShareProducts',
      tag: T,
      summary: 'Listar productos de acciones (type=share)',
      requirements: ['DOM-F08-FR-005'],
      contractOperationId: 'retrieveAllShareProducts',
      response: 'list',
    },
    async (req) => {
      checkType(req);
      return prisma.shareProduct.findMany({
        include: { marketPrices: { orderBy: { fromDate: 'asc' } }, dividends: true },
        orderBy: { id: 'asc' },
      });
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/products/{type}/template',
      operationId: 'retrieveTemplateShareProduct',
      tag: T,
      summary: 'Plantilla',
      requirements: ['DOM-F08-FR-005'],
      contractOperationId: 'retrieveTemplateShareProduct',
      response: 'template',
    },
    async (req) => {
      checkType(req);
      return {
        accountingRuleOptions: AccountingRuleType.filter((a) => a.id <= 2),
        lockinPeriodFrequencyTypeOptions: PeriodFrequencyType,
      };
    },
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/products/{type}',
      operationId: 'createShareProduct',
      tag: T,
      summary: 'Crear producto de acciones',
      body: ShareProductInput,
      requirements: ['DOM-F08-FR-005', 'APP-010-FR-0019', 'APP-010-VAL-0061'],
      contractOperationId: 'createShareProduct',
      response: 'command',
    },
    async (req) => {
      checkType(req);
      const { marketPrices, ...data } = parse('shareProduct', ShareProductInput, req.body);
      await unique(data.name);
      const p = await prisma.shareProduct.create({
        data: {
          ...data,
          capitalAmount: data.sharesIssued * data.unitPrice,
          marketPrices: { create: marketPrices },
        },
      });
      return { resourceId: p.id, changes: { ...data, marketPrices } };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/products/{type}/{productId}',
      operationId: 'retrieveOneShareProduct',
      tag: T,
      summary: 'Consultar producto de acciones',
      requirements: ['DOM-F08-FR-005'],
      contractOperationId: 'retrieveOneShareProduct',
      response: 'object',
    },
    async (req) => {
      checkType(req);
      return product(idOf(req, 'productId'));
    },
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/products/{type}/{productId}',
      operationId: 'updateShareProduct',
      tag: T,
      summary: 'Modificar producto de acciones',
      body: ShareProductUpdate,
      requirements: ['DOM-F08-FR-005', 'APP-010-FR-0022'],
      contractOperationId: 'updateShareProduct',
      response: 'command',
    },
    async (req) => {
      checkType(req);
      const {
        id,
        marketPrices: mp,
        dividends: _d,
        capitalAmount: _c,
        ...current
      } = await product(idOf(req, 'productId'));
      const patch = parse('shareProduct', ShareProductUpdate, req.body);
      const { marketPrices, ...data } = parse('shareProduct', ShareProductInput, {
        ...current,
        marketPrices: mp.map(({ fromDate, shareValue }) => ({ fromDate, shareValue })),
        ...patch,
      });
      await unique(data.name, id);
      await prisma.$transaction(async (tx) => {
        await tx.shareProduct.update({
          where: { id },
          data: { ...data, capitalAmount: data.sharesIssued * data.unitPrice },
        });
        if (patch.marketPrices) {
          await tx.shareMarketPrice.deleteMany({ where: { productId: id } });
          await tx.shareMarketPrice.createMany({ data: marketPrices.map((m) => ({ ...m, productId: id })) });
        }
      });
      return { resourceId: id, changes: changesOf(current, patch) };
    },
  );

  // ------------------------------------------------------------ Dividendos
  const dividend = async (productId: number, id: number) => {
    const d = await prisma.shareDividend.findFirst({ where: { id, productId } });
    if (!d) throw notFound('error.msg.shareproduct.dividend.id.invalid', 'Dividendo', id);
    return d;
  };
  route(
    app,
    {
      method: 'GET',
      url: '/v1/shareproduct/{productId}/dividend',
      operationId: 'retrieveAllShareDividends',
      tag: D,
      summary: 'Listar dividendos',
      requirements: ['DOM-F08-FR-005', 'APP-010-FR-0005'],
      contractOperationId: 'retrieveAllShareDividends',
      response: 'list',
    },
    async (req) => {
      const p = await product(idOf(req, 'productId'));
      return p.dividends.map((d) => ({
        ...d,
        statusLabel: DividendStatus.find((s) => s.id === d.status)?.label,
      }));
    },
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/shareproduct/{productId}/dividend',
      operationId: 'createShareDividend',
      tag: D,
      summary: 'Iniciar dividendo',
      body: ShareDividendInput,
      requirements: ['DOM-F08-FR-005', 'APP-010-FR-0020', 'APP-010-BR-0017', 'APP-010-VAL-0054'],
      contractOperationId: 'createShareDividend',
      response: 'command',
    },
    async (req) => {
      const p = await product(idOf(req, 'productId'));
      const data = parse('shareDividend', ShareDividendInput, req.body);
      // Las cuentas de acciones pertenecen a DOM-F05; aquí se usa sharesIssued como indicador de acciones elegibles.
      if (p.sharesIssued <= 0)
        throw new ApiFailure(400, 'eligible.shares.not.found', 'No hay acciones elegibles para el dividendo');
      const multiple = p.inMultiplesOf ?? 0;
      if (multiple > 0 && Math.round(data.dividendAmount * 1e6) % Math.round(multiple * 1e6) !== 0)
        throw invalid(
          'shareDividend',
          'dividendAmount',
          'not.in.multiples.of',
          `El importe debe ser múltiplo de ${multiple}`,
        );
      const d = await prisma.shareDividend.create({
        data: {
          productId: p.id,
          amount: data.dividendAmount,
          dividendPeriodStartDate: data.dividendPeriodStartDate,
          dividendPeriodEndDate: data.dividendPeriodEndDate,
        },
      });
      return { resourceId: d.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/shareproduct/{productId}/dividend/{dividendId}',
      operationId: 'retrieveOneShareDividend',
      tag: D,
      summary: 'Consultar dividendo',
      requirements: ['DOM-F08-FR-005', 'APP-010-FR-0006'],
      contractOperationId: 'retrieveOneShareDividend',
      response: 'object',
    },
    async (req) => dividend(idOf(req, 'productId'), idOf(req, 'dividendId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/shareproduct/{productId}/dividend/{dividendId}',
      operationId: 'updateShareDividend',
      tag: D,
      summary: 'Aprobar dividendo (command=approve)',
      query: { command: { description: 'Comando', enum: ['approve'] } },
      requirements: ['DOM-F08-FR-005', 'APP-010-FR-0018', 'APP-010-BR-0018'],
      contractOperationId: 'updateShareDividend',
      response: 'command',
    },
    async (req) => {
      const d = await dividend(idOf(req, 'productId'), idOf(req, 'dividendId'));
      const command = (req.query as { command?: string }).command;
      if (command !== 'approve')
        throw new ApiFailure(
          400,
          'error.msg.unrecognized.query.param',
          `Comando no reconocido: ${command ?? ''}`,
        );
      if (d.status === 2) throw new ApiFailure(400, 'alreay.approved', 'El dividendo ya está aprobado');
      await prisma.shareDividend.update({ where: { id: d.id }, data: { status: 2 } });
      return { resourceId: d.id, changes: { status: 2 } };
    },
  );
  route(
    app,
    {
      method: 'DELETE',
      url: '/v1/shareproduct/{productId}/dividend/{dividendId}',
      operationId: 'deleteShareDividend',
      tag: D,
      summary: 'Eliminar dividendo',
      requirements: ['DOM-F08-FR-005', 'APP-010-FR-0021', 'APP-010-BR-0019'],
      contractOperationId: 'deleteShareDividend',
      response: 'command',
    },
    async (req) => {
      const d = await dividend(idOf(req, 'productId'), idOf(req, 'dividendId'));
      if (d.status === 2)
        throw new ApiFailure(400, 'alreay.approved', 'Un dividendo aprobado no se puede eliminar');
      await prisma.shareDividend.delete({ where: { id: d.id } });
      return { resourceId: d.id };
    },
  );
}
