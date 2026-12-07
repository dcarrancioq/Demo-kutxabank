import type { FastifyInstance } from 'fastify';
import { GLAccountType, TaxComponentInput, TaxComponentUpdate, TaxGroupInput } from '@f08/shared';
import { prisma } from '../db';
import { integrity, invalid, notFound, parse } from '../errors';
import { changesOf, idOf, route } from '../registry';
import { today } from './reference';

const R = 'taxComponent';

export function taxRoutes(app: FastifyInstance) {
  const component = async (id: number) =>
    (await prisma.taxComponent.findUnique({
      where: { id },
      include: { history: { orderBy: { startDate: 'asc' } }, mappings: true },
    })) ?? Promise.reject(notFound('error.msg.tax.component.id.invalid', 'Componente de impuesto', id));
  const group = async (id: number) =>
    (await prisma.taxGroup.findUnique({
      where: { id },
      include: { mappings: { include: { taxComponent: true }, orderBy: { id: 'asc' } } },
    })) ?? Promise.reject(notFound('error.msg.tax.group.id.invalid', 'Grupo de impuestos', id));

  route(
    app,
    {
      method: 'GET',
      url: '/v1/taxes/component',
      operationId: 'retrieveAllTaxComponents',
      tag: 'Impuestos',
      summary: 'Listar componentes',
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0012'],
      contractOperationId: 'retrieveAllTaxComponents',
      response: 'list',
    },
    async () =>
      prisma.taxComponent.findMany({
        include: { history: { orderBy: { startDate: 'asc' } } },
        orderBy: { id: 'asc' },
      }),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/taxes/component/template',
      operationId: 'retrieveTemplateTaxComponent',
      tag: 'Impuestos',
      summary: 'Plantilla de componente',
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0013'],
      contractOperationId: 'retrieveTemplateTaxComponent',
      response: 'template',
    },
    async () => ({ glAccountTypeOptions: GLAccountType }),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/taxes/component',
      operationId: 'createTaxComponent',
      tag: 'Impuestos',
      summary: 'Crear componente',
      body: TaxComponentInput,
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0030', 'APP-013-VAL-0048'],
      contractOperationId: 'createTaxComponent',
      response: 'command',
    },
    async (req) => {
      const data = parse(R, TaxComponentInput, req.body);
      const startDate = data.startDate ?? today();
      if (startDate < today())
        throw invalid(
          R,
          'startDate',
          'must.be.on.or.after.today',
          'La fecha de inicio debe ser hoy o posterior',
        );
      const c = await prisma.taxComponent.create({ data: { ...data, startDate } });
      return { resourceId: c.id, changes: { ...data, startDate } };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/taxes/component/{taxComponentId}',
      operationId: 'retrieveOneTaxComponent',
      tag: 'Impuestos',
      summary: 'Consultar componente',
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0014'],
      contractOperationId: 'retrieveOneTaxComponent',
      response: 'object',
    },
    async (req) => component(idOf(req, 'taxComponentId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/taxes/component/{taxComponentId}',
      operationId: 'updateTaxComponent',
      tag: 'Impuestos',
      summary: 'Modificar componente (con histórico de porcentajes)',
      body: TaxComponentUpdate,
      requirements: [
        'DOM-F08-FR-004',
        'APP-013-FR-0032',
        'APP-013-VAL-0044',
        'APP-013-VAL-0046',
        'APP-013-VAL-0059',
      ],
      contractOperationId: 'updateTaxComponent',
      response: 'command',
    },
    async (req) => {
      const current = await component(idOf(req, 'taxComponentId'));
      const patch = parse(R, TaxComponentUpdate, req.body);
      const percentageChanged = patch.percentage != null && patch.percentage !== current.percentage;
      if (patch.startDate && !percentageChanged) {
        if (current.mappings.length)
          throw invalid(
            R,
            'startDate',
            'cannot.be.modified.for.linked.tax.group',
            'No se puede modificar: el componente está en un grupo de impuestos',
          );
        if (current.startDate <= today())
          throw invalid(
            R,
            'startDate',
            'cannot.be.modified.after.activation',
            'No se puede modificar tras la activación',
          );
      }
      if (percentageChanged) {
        const newStart = patch.startDate ?? today();
        if (newStart <= current.startDate)
          throw invalid(
            R,
            'startDate',
            'must.be.after.current.start.date',
            'La nueva vigencia debe ser posterior a la actual',
          );
        if (newStart < today())
          throw invalid(
            R,
            'startDate',
            'must.be.on.or.after.today',
            'La nueva vigencia no puede ser anterior a hoy',
          );
        await prisma.$transaction([
          prisma.taxComponentHistory.create({
            data: {
              taxComponentId: current.id,
              percentage: current.percentage,
              startDate: current.startDate,
              endDate: newStart,
            },
          }),
          prisma.taxComponent.update({
            where: { id: current.id },
            data: { name: patch.name ?? current.name, percentage: patch.percentage, startDate: newStart },
          }),
        ]);
      } else {
        await prisma.taxComponent.update({
          where: { id: current.id },
          data: { name: patch.name ?? current.name, startDate: patch.startDate ?? current.startDate },
        });
      }
      return { resourceId: current.id, changes: changesOf(current, patch) };
    },
  );

  route(
    app,
    {
      method: 'GET',
      url: '/v1/taxes/group',
      operationId: 'retrieveAllTaxGroups',
      tag: 'Impuestos',
      summary: 'Listar grupos',
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0015'],
      contractOperationId: 'retrieveAllTaxGroups',
      response: 'list',
    },
    async () =>
      prisma.taxGroup.findMany({
        include: { mappings: { include: { taxComponent: true } } },
        orderBy: { id: 'asc' },
      }),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/taxes/group/template',
      operationId: 'retrieveTemplateTaxGroup',
      tag: 'Impuestos',
      summary: 'Plantilla de grupo',
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0016'],
      contractOperationId: 'retrieveTemplateTaxGroup',
      response: 'template',
    },
    async () => ({
      taxComponents: await prisma.taxComponent.findMany({
        select: { id: true, name: true, percentage: true },
      }),
    }),
  );
  const checkComponents = async (ids: number[]) => {
    for (const id of ids)
      if (!(await prisma.taxComponent.findUnique({ where: { id } })))
        throw notFound('error.msg.tax.component.id.invalid', 'Componente de impuesto', id);
  };
  route(
    app,
    {
      method: 'POST',
      url: '/v1/taxes/group',
      operationId: 'createTaxGroup',
      tag: 'Impuestos',
      summary: 'Crear grupo',
      body: TaxGroupInput,
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0031'],
      contractOperationId: 'createTaxGroup',
      response: 'command',
    },
    async (req) => {
      const data = parse('taxGroup', TaxGroupInput, req.body);
      await checkComponents(data.taxComponents.map((m) => m.taxComponentId));
      const g = await prisma.taxGroup.create({
        data: {
          name: data.name,
          mappings: {
            create: data.taxComponents.map((m) => ({
              taxComponentId: m.taxComponentId,
              startDate: m.startDate ?? today(),
            })),
          },
        },
      });
      return { resourceId: g.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/taxes/group/{taxGroupId}',
      operationId: 'retrieveOneTaxGroup',
      tag: 'Impuestos',
      summary: 'Consultar grupo',
      requirements: ['DOM-F08-FR-004', 'APP-013-FR-0017'],
      contractOperationId: 'retrieveOneTaxGroup',
      response: 'object',
    },
    async (req) => group(idOf(req, 'taxGroupId')),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/taxes/group/{taxGroupId}',
      operationId: 'updateTaxGroup',
      tag: 'Impuestos',
      summary: 'Modificar grupo',
      body: TaxGroupInput,
      requirements: [
        'DOM-F08-FR-004',
        'APP-013-FR-0033',
        'APP-013-VAL-0042',
        'APP-013-VAL-0052',
        'APP-013-VAL-0054',
      ],
      contractOperationId: 'updateTaxGroup',
      response: 'command',
    },
    async (req) => {
      const current = await group(idOf(req, 'taxGroupId'));
      const data = parse('taxGroup', TaxGroupInput, { name: current.name, ...(req.body as object) });
      await checkComponents(data.taxComponents.map((m) => m.taxComponentId));
      const ops = [];
      for (const m of data.taxComponents) {
        if (m.id == null) {
          ops.push(
            prisma.taxGroupMapping.create({
              data: {
                taxGroupId: current.id,
                taxComponentId: m.taxComponentId,
                startDate: m.startDate ?? today(),
              },
            }),
          );
          continue;
        }
        const existing = current.mappings.find((x) => x.id === m.id);
        if (!existing)
          throw integrity(
            'error.msg.tax.group.mapping.id.invalid',
            `Asociación ${m.id} no existe`,
            'taxComponents',
          );
        if (existing.taxComponentId !== m.taxComponentId)
          throw invalid(
            'taxGroup',
            'taxComponentId',
            'update.not.supported',
            'No se puede cambiar el componente de una asociación existente',
          );
        if (m.startDate && m.endDate)
          throw invalid(
            'taxGroup',
            'taxComponents',
            'start.date.end.date.both.should.not.be.present',
            'No se pueden informar inicio y fin a la vez',
          );
        if (m.endDate) {
          if (m.endDate <= existing.startDate)
            throw invalid(
              'taxGroup',
              'endDate',
              'must.be.after.start.date',
              'La fecha de fin debe ser posterior al inicio',
            );
          ops.push(
            prisma.taxGroupMapping.update({ where: { id: existing.id }, data: { endDate: m.endDate } }),
          );
        }
      }
      ops.push(prisma.taxGroup.update({ where: { id: current.id }, data: { name: data.name } }));
      await prisma.$transaction(ops);
      return { resourceId: current.id, changes: changesOf({ name: current.name }, data) };
    },
  );
}
