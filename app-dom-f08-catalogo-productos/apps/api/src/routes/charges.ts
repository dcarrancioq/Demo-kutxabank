import type { FastifyInstance } from 'fastify';
import {
  ChargeAppliesTo,
  ChargeCalculationType,
  ChargeInput,
  ChargePaymentMode,
  ChargeTimeType,
  CHARGE_TIME_BY_APPLIES_TO,
  PeriodFrequencyType,
} from '@f08/shared';
import { prisma } from '../db';
import { integrity, notFound, parse } from '../errors';
import { changesOf, idOf, route } from '../registry';

const EXT =
  'Capacidad DOM-F08-FR-006 (Cargos y comisiones, 68 requisitos heredados de APP-013). El contrato TO-BE propuesto no incluye operaciones /v1/charges; se exponen con la ruta AS-IS de ChargesApiResource.';

export function chargeRoutes(app: FastifyInstance) {
  const charge = async (id: number) => {
    const c = await prisma.charge.findUnique({
      where: { id },
      include: { taxGroup: true, loanProducts: true },
    });
    if (!c || c.deleted) throw notFound('error.msg.charge.id.invalid', 'Cargo', id);
    return c;
  };
  const checkRefs = async (name: string, taxGroupId: number | null | undefined, self?: number) => {
    if (await prisma.charge.findFirst({ where: { name, deleted: false, NOT: { id: self } } }))
      throw integrity('error.msg.charge.duplicate.name', `Ya existe un cargo con nombre ${name}`, 'name');
    if (taxGroupId && !(await prisma.taxGroup.findUnique({ where: { id: taxGroupId } })))
      throw notFound('error.msg.tax.group.id.invalid', 'Grupo de impuestos', taxGroupId);
  };

  route(
    app,
    {
      method: 'GET',
      url: '/v1/charges',
      operationId: 'retrieveAllCharges',
      tag: 'Cargos',
      summary: 'Listar cargos',
      requirements: ['DOM-F08-FR-006'],
      extension: EXT,
      response: 'list',
    },
    async () =>
      prisma.charge.findMany({
        where: { deleted: false },
        include: { taxGroup: true, _count: { select: { loanProducts: true } } },
        orderBy: { id: 'asc' },
      }),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/charges/template',
      operationId: 'retrieveNewChargeDetails',
      tag: 'Cargos',
      summary: 'Plantilla de cargo',
      requirements: ['DOM-F08-FR-006'],
      extension: EXT,
      response: 'template',
    },
    async () => ({
      chargeAppliesToOptions: ChargeAppliesTo,
      chargeTimeTypeOptions: ChargeTimeType,
      chargeTimeTypeByAppliesTo: CHARGE_TIME_BY_APPLIES_TO,
      chargeCalculationTypeOptions: ChargeCalculationType,
      chargePaymentModeOptions: ChargePaymentMode,
      feeFrequencyOptions: PeriodFrequencyType,
      taxGroupOptions: await prisma.taxGroup.findMany({ select: { id: true, name: true } }),
    }),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/charges',
      operationId: 'createCharge',
      tag: 'Cargos',
      summary: 'Crear cargo',
      body: ChargeInput,
      requirements: [
        'DOM-F08-FR-006',
        'APP-013-FR-0018',
        'APP-013-BR-0010',
        'APP-013-BR-0011',
        'APP-013-VAL-0011',
      ],
      extension: EXT,
      response: 'command',
    },
    async (req) => {
      const data = parse('charge', ChargeInput, req.body);
      await checkRefs(data.name, data.taxGroupId);
      const c = await prisma.charge.create({ data });
      return { resourceId: c.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/charges/{chargeId}',
      operationId: 'retrieveCharge',
      tag: 'Cargos',
      summary: 'Consultar cargo',
      requirements: ['DOM-F08-FR-006'],
      extension: EXT,
      response: 'object',
    },
    async (req) => charge(idOf(req, 'chargeId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/charges/{chargeId}',
      operationId: 'updateCharge',
      tag: 'Cargos',
      summary: 'Modificar cargo',
      body: ChargeInput,
      requirements: ['DOM-F08-FR-006', 'APP-013-FR-0020', 'APP-013-BR-0002'],
      extension: EXT,
      response: 'command',
    },
    async (req) => {
      const { taxGroup: _t, loanProducts, deleted: _d, id, ...current } = await charge(idOf(req, 'chargeId'));
      const data = parse('charge', ChargeInput, { ...current, ...(req.body as object) });
      if (
        loanProducts.length &&
        (data.chargeAppliesTo !== current.chargeAppliesTo || data.chargeTimeType !== current.chargeTimeType)
      )
        throw integrity(
          'error.msg.charge.cannot.be.updated.it.is.used.in.loan',
          'El cargo está asociado a productos y no se puede modificar su ámbito ni momento de cobro',
          'chargeAppliesTo',
        );
      await checkRefs(data.name, data.taxGroupId, id);
      await prisma.charge.update({ where: { id }, data });
      return { resourceId: id, changes: changesOf(current, data) };
    },
  );
  route(
    app,
    {
      method: 'DELETE',
      url: '/v1/charges/{chargeId}',
      operationId: 'deleteCharge',
      tag: 'Cargos',
      summary: 'Eliminar cargo (borrado lógico)',
      requirements: ['DOM-F08-FR-006', 'APP-013-FR-0019', 'APP-013-BR-0004'],
      extension: EXT,
      response: 'command',
    },
    async (req) => {
      const c = await charge(idOf(req, 'chargeId'));
      if (c.loanProducts.length)
        throw integrity(
          'error.msg.charge.cannot.be.deleted.it.is.already.used.in.loan',
          'El cargo está asociado a productos de préstamo y no se puede eliminar',
          'id',
        );
      await prisma.charge.update({
        where: { id: c.id },
        data: { deleted: true, active: false, name: `${c.name}_${c.id}_deleted` },
      });
      return { resourceId: c.id };
    },
  );
}
