import type { FastifyInstance, FastifyRequest } from 'fastify';
import {
  AccountingRuleType,
  AmortizationMethod,
  DaysInMonthType,
  DaysInYearType,
  deploymentStatus,
  InterestCalculationPeriodMethod,
  InterestMethod,
  LoanProductInput,
  LoanProductUpdate,
  PeriodFrequencyType,
  ProductMixInput,
  TransactionProcessingStrategy,
  WorkingCapitalAmortizationType,
  WorkingCapitalLoanProductInput,
  WorkingCapitalLoanProductUpdate,
} from '@f08/shared';
import { prisma } from '../db';
import { integrity, notFound, parse } from '../errors';
import { changesOf, idOf, route } from '../registry';

const L = 'Productos de préstamo';
const W = 'Productos de capital circulante';
const loanInclude = { charges: { include: { charge: true } }, fund: true, floatingRate: true } as const;

type LoanRow = NonNullable<
  Awaited<
    ReturnType<typeof prisma.loanProduct.findUnique<{ where: { id: number }; include: typeof loanInclude }>>
  >
>;
const presentLoan = (p: LoanRow) => ({
  ...p,
  charges: p.charges.map((c) => c.charge),
  status: deploymentStatus(p.startDate, p.closeDate),
});

export function productRoutes(app: FastifyInstance) {
  // ------------------------------------------------------------ Préstamo (DOM-F08-FR-001)
  const loan = async (id: number) => {
    const p = await prisma.loanProduct.findUnique({ where: { id }, include: loanInclude });
    if (!p) throw notFound('error.msg.loanproduct.id.invalid', 'Producto de préstamo', id);
    return p;
  };
  const loanByExternal = async (req: FastifyRequest) => {
    const externalId = (req.params as { externalProductId: string }).externalProductId;
    const p = await prisma.loanProduct.findUnique({ where: { externalId }, include: loanInclude });
    if (!p) throw notFound('error.msg.loanproduct.external.id.invalid', 'Producto de préstamo', externalId);
    return p;
  };
  const loanRefs = async (
    d: {
      name: string;
      shortName: string;
      externalId?: string | null;
      fundId?: number | null;
      floatingRatesId?: number | null;
      charges: number[];
    },
    self?: number,
  ) => {
    const not = { NOT: { id: self } };
    if (await prisma.loanProduct.findFirst({ where: { name: d.name, ...not } }))
      throw integrity(
        'error.msg.product.loan.duplicate.name',
        `Ya existe un producto de préstamo con nombre ${d.name}`,
        'name',
      );
    if (await prisma.loanProduct.findFirst({ where: { shortName: d.shortName, ...not } }))
      throw integrity(
        'error.msg.product.loan.duplicate.short.name',
        `Ya existe un producto con nombre corto ${d.shortName}`,
        'shortName',
      );
    if (d.externalId && (await prisma.loanProduct.findFirst({ where: { externalId: d.externalId, ...not } })))
      throw integrity(
        'error.msg.product.loan.duplicate.externalId',
        `Ya existe un producto con externalId ${d.externalId}`,
        'externalId',
      );
    if (d.fundId && !(await prisma.fund.findUnique({ where: { id: d.fundId } })))
      throw notFound('error.msg.fund.id.invalid', 'Fondo', d.fundId);
    if (d.floatingRatesId && !(await prisma.floatingRate.findUnique({ where: { id: d.floatingRatesId } })))
      throw notFound('error.msg.floatingrate.id.invalid', 'Tipo flotante', d.floatingRatesId);
    if (new Set(d.charges).size !== d.charges.length)
      throw integrity('error.msg.product.loan.duplicate.charge', 'Cargo duplicado en el producto', 'charges');
    for (const id of d.charges) {
      const c = await prisma.charge.findUnique({ where: { id } });
      if (!c || c.deleted) throw notFound('error.msg.charge.id.invalid', 'Cargo', id);
      if (!c.active)
        throw integrity('error.msg.charge.is.not.active', `El cargo ${c.name} no está activo`, 'charges');
      if (c.chargeAppliesTo !== 1)
        throw integrity(
          'error.msg.charge.cannot.be.applied.to.loan',
          `El cargo ${c.name} no aplica a préstamos`,
          'charges',
        );
    }
  };
  const saveLoan = async (data: ReturnType<typeof LoanProductInput.parse>, id?: number) => {
    const { charges, ...rest } = data;
    const nulls = Object.fromEntries(Object.entries(rest).map(([k, v]) => [k, v ?? null])) as typeof rest;
    if (id == null)
      return prisma.loanProduct.create({
        data: { ...nulls, charges: { create: charges.map((chargeId) => ({ chargeId })) } },
      });
    return prisma.$transaction(async (tx) => {
      await tx.loanProductCharge.deleteMany({ where: { productId: id } });
      return tx.loanProduct.update({
        where: { id },
        data: { ...nulls, charges: { create: charges.map((chargeId) => ({ chargeId })) } },
      });
    });
  };
  const updateLoan = async (current: LoanRow, body: unknown) => {
    const patch = parse('loanProduct', LoanProductUpdate, body);
    const { charges, fund: _f, floatingRate: _r, id, ...base } = current;
    const merged = { ...base, charges: charges.map((c) => c.chargeId), ...patch };
    const data = parse('loanProduct', LoanProductInput, merged);
    await loanRefs(data, id);
    await saveLoan(data, id);
    return {
      resourceId: id,
      changes: changesOf({ ...base, charges: charges.map((c) => c.chargeId) }, patch),
    };
  };

  route(
    app,
    {
      method: 'GET',
      url: '/v1/loanproducts',
      operationId: 'retrieveAllLoanProducts',
      tag: L,
      summary: 'Listar productos de préstamo',
      requirements: ['DOM-F08-FR-001'],
      contractOperationId: 'retrieveAllLoanProducts',
      response: 'list',
    },
    async () =>
      (await prisma.loanProduct.findMany({ include: loanInclude, orderBy: { id: 'asc' } })).map(presentLoan),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/loanproducts/basic-details',
      operationId: 'retrieveAllLoanProductsDetails',
      tag: L,
      summary: 'Listado básico',
      requirements: ['DOM-F08-FR-001'],
      contractOperationId: 'retrieveAllLoanProductsDetails',
      response: 'list',
    },
    async () =>
      (
        await prisma.loanProduct.findMany({
          select: {
            id: true,
            name: true,
            shortName: true,
            externalId: true,
            currencyCode: true,
            startDate: true,
            closeDate: true,
          },
        })
      ).map((p) => ({
        ...p,
        status: deploymentStatus(p.startDate, p.closeDate),
      })),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/loanproducts/template',
      operationId: 'retrieveTemplateLoanProduct',
      tag: L,
      summary: 'Plantilla de producto de préstamo',
      requirements: ['DOM-F08-FR-001'],
      contractOperationId: 'retrieveTemplateLoanProduct',
      response: 'template',
    },
    async () => ({
      amortizationTypeOptions: AmortizationMethod,
      interestTypeOptions: InterestMethod,
      interestCalculationPeriodTypeOptions: InterestCalculationPeriodMethod,
      repaymentFrequencyTypeOptions: PeriodFrequencyType.filter((p) => p.id <= 2),
      interestRateFrequencyTypeOptions: PeriodFrequencyType.filter((p) => p.id >= 2),
      daysInYearTypeOptions: DaysInYearType,
      daysInMonthTypeOptions: DaysInMonthType,
      accountingRuleOptions: AccountingRuleType,
      transactionProcessingStrategyOptions: TransactionProcessingStrategy,
      fundOptions: await prisma.fund.findMany(),
      floatingRateOptions: await prisma.floatingRate.findMany({ where: { isActive: true } }),
      chargeOptions: await prisma.charge.findMany({
        where: { deleted: false, active: true, chargeAppliesTo: 1 },
      }),
    }),
  );
  route(
    app,
    {
      method: 'POST',
      url: '/v1/loanproducts',
      operationId: 'createLoanProduct',
      tag: L,
      summary: 'Crear producto de préstamo',
      body: LoanProductInput,
      requirements: [
        'DOM-F08-FR-001',
        'APP-006-VAL-0152',
        'APP-006-VAL-0184',
        'APP-006-VAL-0188',
        'APP-006-BR-0423',
      ],
      contractOperationId: 'createLoanProduct',
      response: 'command',
    },
    async (req) => {
      const data = parse('loanProduct', LoanProductInput, req.body);
      await loanRefs(data);
      const p = await saveLoan(data);
      return { resourceId: p.id, changes: data };
    },
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/loanproducts/{productId}',
      operationId: 'retrieveOneLoanProduct',
      tag: L,
      summary: 'Consultar producto de préstamo',
      requirements: ['DOM-F08-FR-001'],
      contractOperationId: 'retrieveOneLoanProduct',
      response: 'object',
    },
    async (req) => presentLoan(await loan(idOf(req, 'productId'))),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/loanproducts/{productId}',
      operationId: 'updateLoanProduct',
      tag: L,
      summary: 'Modificar producto de préstamo',
      body: LoanProductUpdate,
      requirements: ['DOM-F08-FR-001'],
      contractOperationId: 'updateLoanProduct',
      response: 'command',
    },
    async (req) => updateLoan(await loan(idOf(req, 'productId')), req.body),
  );
  route(
    app,
    {
      method: 'GET',
      url: '/v1/loanproducts/external-id/{externalProductId}',
      operationId: 'retrieveLoanProductDetailsByExternalId',
      tag: L,
      summary: 'Consultar por identificador externo',
      requirements: ['DOM-F08-FR-001'],
      contractOperationId: 'retrieveLoanProductDetailsByExternalId',
      response: 'object',
    },
    async (req) => presentLoan(await loanByExternal(req)),
  );
  route(
    app,
    {
      method: 'PUT',
      url: '/v1/loanproducts/external-id/{externalProductId}',
      operationId: 'updateLoanProductByExternalId',
      tag: L,
      summary: 'Modificar por identificador externo',
      body: LoanProductUpdate,
      requirements: ['DOM-F08-FR-001'],
      contractOperationId: 'updateLoanProductByExternalId',
      response: 'command',
    },
    async (req) => updateLoan(await loanByExternal(req), req.body),
  );

  // ------------------------------------------------------------ Mezcla de productos (m_product_mix)
  const mixView = async (productId: number) => {
    const p = await loan(productId);
    const restricted = await prisma.productMix.findMany({
      where: { productId },
      include: { restrictedProduct: { select: { id: true, name: true } } },
    });
    const all = await prisma.loanProduct.findMany({
      where: { NOT: { id: productId } },
      select: { id: true, name: true },
    });
    const rIds = new Set(restricted.map((r) => r.restrictedProductId));
    return {
      productId,
      productName: p.name,
      restrictedProducts: restricted.map((r) => r.restrictedProduct),
      allowedProducts: all.filter((a) => !rIds.has(a.id)),
    };
  };
  const setMix = async (productId: number, ids: number[]) => {
    await loan(productId);
    for (const id of ids) {
      if (id === productId)
        throw integrity(
          'error.msg.product.mix.self.restriction',
          'Un producto no puede restringirse a sí mismo',
          'restrictedProducts',
        );
      await loan(id);
    }
    await prisma.$transaction(async (tx) => {
      await tx.productMix.deleteMany({ where: { OR: [{ productId }, { restrictedProductId: productId }] } });
      for (const id of ids) {
        await tx.productMix.create({ data: { productId, restrictedProductId: id } });
        await tx.productMix.create({ data: { productId: id, restrictedProductId: productId } });
      }
    });
    return { resourceId: productId, changes: { restrictedProducts: ids } };
  };
  const mixDoc = { tag: 'Mezcla de productos', requirements: ['DOM-F08-FR-001'] };
  route(
    app,
    {
      ...mixDoc,
      method: 'GET',
      url: '/v1/loanproducts/{productId}/productmix',
      operationId: 'retrieveTemplateProductMix',
      summary: 'Consultar mezcla',
      contractOperationId: 'retrieveTemplateProductMix',
      response: 'object',
    },
    async (req) => mixView(idOf(req, 'productId')),
  );
  route(
    app,
    {
      ...mixDoc,
      method: 'POST',
      url: '/v1/loanproducts/{productId}/productmix',
      operationId: 'createProductMix',
      summary: 'Crear mezcla (restricción bidireccional)',
      body: ProductMixInput,
      contractOperationId: 'createProductMix',
      response: 'command',
    },
    async (req) =>
      setMix(idOf(req, 'productId'), parse('productMix', ProductMixInput, req.body).restrictedProducts),
  );
  route(
    app,
    {
      ...mixDoc,
      method: 'PUT',
      url: '/v1/loanproducts/{productId}/productmix',
      operationId: 'updateProductMix',
      summary: 'Modificar mezcla',
      body: ProductMixInput,
      contractOperationId: 'updateProductMix',
      response: 'command',
    },
    async (req) =>
      setMix(idOf(req, 'productId'), parse('productMix', ProductMixInput, req.body).restrictedProducts),
  );
  route(
    app,
    {
      ...mixDoc,
      method: 'DELETE',
      url: '/v1/loanproducts/{productId}/productmix',
      operationId: 'deleteProductMix',
      summary: 'Eliminar mezcla',
      contractOperationId: 'deleteProductMix',
      response: 'command',
    },
    async (req) => setMix(idOf(req, 'productId'), []),
  );

  // ------------------------------------------------------------ Capital circulante (DOM-F08-FR-003)
  const wcNotFound = (id: unknown) =>
    notFound('error.msg.wc.product.id.invalid', 'Producto de capital circulante', id);
  const wc = async (id: number) =>
    (await prisma.workingCapitalLoanProduct.findUnique({ where: { id } })) ?? Promise.reject(wcNotFound(id));
  const wcByExternal = async (req: FastifyRequest) => {
    const externalId = (req.params as { externalProductId: string }).externalProductId;
    return (
      (await prisma.workingCapitalLoanProduct.findUnique({ where: { externalId } })) ??
      Promise.reject(wcNotFound(externalId))
    );
  };
  const wcRefs = async (
    d: { name: string; shortName: string; externalId?: string | null; fundId?: number | null },
    self?: number,
  ) => {
    const not = { NOT: { id: self } };
    if (await prisma.workingCapitalLoanProduct.findFirst({ where: { name: d.name, ...not } }))
      throw integrity(
        'error.msg.wc.product.duplicate.name',
        `Ya existe un producto de capital circulante con nombre ${d.name}`,
        'name',
      );
    if (await prisma.workingCapitalLoanProduct.findFirst({ where: { shortName: d.shortName, ...not } }))
      throw integrity(
        'error.msg.wc.product.duplicate.short.name',
        `Nombre corto ${d.shortName} duplicado`,
        'shortName',
      );
    if (
      d.externalId &&
      (await prisma.workingCapitalLoanProduct.findFirst({ where: { externalId: d.externalId, ...not } }))
    )
      throw integrity(
        'error.msg.wc.product.duplicate.externalId',
        `externalId ${d.externalId} duplicado`,
        'externalId',
      );
    if (d.fundId && !(await prisma.fund.findUnique({ where: { id: d.fundId } })))
      throw notFound('error.msg.fund.id.invalid', 'Fondo', d.fundId);
  };
  const present = <T extends { startDate: string | null; closeDate: string | null }>(p: T) => ({
    ...p,
    status: deploymentStatus(p.startDate, p.closeDate),
  });
  const updateWc = async (current: Awaited<ReturnType<typeof wc>>, body: unknown) => {
    const patch = parse('workingCapitalLoanProduct', WorkingCapitalLoanProductUpdate, body);
    const { id, ...base } = current;
    const data = parse('workingCapitalLoanProduct', WorkingCapitalLoanProductInput, { ...base, ...patch });
    await wcRefs(data, id);
    await prisma.workingCapitalLoanProduct.update({ where: { id }, data });
    return { resourceId: id, changes: changesOf(base, patch) };
  };
  const deleteWc = async (current: Awaited<ReturnType<typeof wc>>) => {
    await prisma.workingCapitalLoanProduct.delete({ where: { id: current.id } });
    return { resourceId: current.id };
  };
  const wcDoc = { tag: W, requirements: ['DOM-F08-FR-003'] };
  route(
    app,
    {
      ...wcDoc,
      method: 'GET',
      url: '/v1/working-capital-loan-products',
      operationId: 'retrieveAllWorkingCapitalLoanProducts',
      summary: 'Listar productos de capital circulante',
      contractOperationId: 'retrieveAllWorkingCapitalLoanProducts',
      response: 'list',
    },
    async () =>
      (
        await prisma.workingCapitalLoanProduct.findMany({ include: { fund: true }, orderBy: { id: 'asc' } })
      ).map(present),
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'GET',
      url: '/v1/working-capital-loan-products/template',
      operationId: 'retrieveTemplateWorkingCapitalLoanProduct',
      summary: 'Plantilla',
      contractOperationId: 'retrieveTemplateWorkingCapitalLoanProduct',
      response: 'template',
    },
    async () => ({
      amortizationTypeOptions: WorkingCapitalAmortizationType,
      repaymentFrequencyTypeOptions: PeriodFrequencyType.filter((p) => p.id === 0 || p.id === 2),
      accountingRuleOptions: AccountingRuleType,
      fundOptions: await prisma.fund.findMany(),
    }),
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'POST',
      url: '/v1/working-capital-loan-products',
      operationId: 'createWorkingCapitalLoanProduct',
      summary: 'Crear producto de capital circulante',
      body: WorkingCapitalLoanProductInput,
      contractOperationId: 'createWorkingCapitalLoanProduct',
      response: 'command',
    },
    async (req) => {
      const data = parse('workingCapitalLoanProduct', WorkingCapitalLoanProductInput, req.body);
      await wcRefs(data);
      const p = await prisma.workingCapitalLoanProduct.create({ data });
      return { resourceId: p.id, changes: data };
    },
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'GET',
      url: '/v1/working-capital-loan-products/{productId}',
      operationId: 'retrieveOneWorkingCapitalLoanProduct',
      summary: 'Consultar',
      contractOperationId: 'retrieveOneWorkingCapitalLoanProduct',
      response: 'object',
    },
    async (req) => present(await wc(idOf(req, 'productId'))),
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'PUT',
      url: '/v1/working-capital-loan-products/{productId}',
      operationId: 'updateWorkingCapitalLoanProduct',
      summary: 'Modificar',
      body: WorkingCapitalLoanProductUpdate,
      contractOperationId: 'updateWorkingCapitalLoanProduct',
      response: 'command',
    },
    async (req) => updateWc(await wc(idOf(req, 'productId')), req.body),
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'DELETE',
      url: '/v1/working-capital-loan-products/{productId}',
      operationId: 'deleteWorkingCapitalLoanProduct',
      summary: 'Eliminar',
      contractOperationId: 'deleteWorkingCapitalLoanProduct',
      response: 'command',
    },
    async (req) => deleteWc(await wc(idOf(req, 'productId'))),
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'GET',
      url: '/v1/working-capital-loan-products/external-id/{externalProductId}',
      operationId: 'retrieveOneWorkingCapitalLoanProductByExternalId',
      summary: 'Consultar por identificador externo',
      contractOperationId: 'retrieveOneWorkingCapitalLoanProductByExternalId',
      response: 'object',
    },
    async (req) => present(await wcByExternal(req)),
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'PUT',
      url: '/v1/working-capital-loan-products/external-id/{externalProductId}',
      operationId: 'updateWorkingCapitalLoanProductByExternalId',
      summary: 'Modificar por identificador externo',
      body: WorkingCapitalLoanProductUpdate,
      contractOperationId: 'updateWorkingCapitalLoanProductByExternalId',
      response: 'command',
    },
    async (req) => updateWc(await wcByExternal(req), req.body),
  );
  route(
    app,
    {
      ...wcDoc,
      method: 'DELETE',
      url: '/v1/working-capital-loan-products/external-id/{externalProductId}',
      operationId: 'deleteWorkingCapitalLoanProductByExternalId',
      summary: 'Eliminar por identificador externo',
      contractOperationId: 'deleteWorkingCapitalLoanProductByExternalId',
      response: 'command',
    },
    async (req) => deleteWc(await wcByExternal(req)),
  );
}
