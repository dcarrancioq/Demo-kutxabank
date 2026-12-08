/** Catálogo de productos de depósito a plazo fijo y recurrente: FixedDepositProductsApiResource y RecurringDepositProductsApiResource. */
import type { FastifyInstance } from 'fastify';
import { prisma } from '../db';
import { dataIntegrity } from '../errors';
import { body, op, pathId, route, type Method, type RouteDoc } from '../registry';
import { validate, type ValidateOptions } from '../validation';
import { has, int, KIND_TYPE, loadProduct, num, PRODUCT_RESOURCE, type Kind } from '../domain/common';
import { assign, PRODUCT_FIELDS, PRODUCT_TERM_FIELDS, RECURRING_FIELDS } from '../domain/fields';
import {
  assertUniqueNames,
  depositAmountRules,
  depositProductRules,
  linkCharges,
  productTemplate,
  saveCharts,
} from '../domain/products';
import { productJson } from '../domain/serialize';

const V = 'DepositProductDataValidator';
const chartsNested = (): ValidateOptions['nested'] => ({
  charts: {
    resource: 'interestratechart',
    validators: ['InterestRateChartDataValidator.validateForCreate'],
    supported: 'InterestRateChartDataValidator.validateForCreate',
    extraSupported: ['locale', 'dateFormat', 'chartSlabs', 'isPrimaryGroupingByAmount'],
    required: ['fromDate'],
    nested: {
      chartSlabs: {
        resource: 'interestratechart.slab',
        validators: ['InterestRateChartSlabDataValidator.validateChartSlabsCreate'],
        supported: 'InterestRateChartSlabDataValidator.validateCreate',
        extraSupported: ['locale', 'incentives'],
        required: ['annualInterestRate'],
      },
    },
  },
});
export const depositProductValidation = (kind: Kind, mode: 'create' | 'update'): ValidateOptions => {
  const rd = kind === 'recurring';
  const label = rd ? 'RecurringDeposit' : 'FixedDeposit';
  if (mode === 'create')
    return {
      resource: PRODUCT_RESOURCE[kind],
      validators: [
        `${V}.validateDepositDetailForCreate`,
        `${V}.validatePreClosureDetailForCreate`,
        `${V}.validateDepositTermDeatilForCreate`,
        `${V}.validateChartsData`,
        `${V}.validateDepositAmountForCreate`,
        `${V}.validateTaxWithHoldingParams`,
        ...(rd ? [`${V}.validateRecurringDetailForCreate`] : []),
      ],
      supported: `${V}.validateFor${label}Create`,
      required: [
        'name',
        'shortName',
        'description',
        'currencyCode',
        'digitsAfterDecimal',
        'interestCompoundingPeriodType',
        'interestPostingPeriodType',
        'interestCalculationType',
        'interestCalculationDaysInYearType',
        'accountingRule',
        'minDepositTerm',
        'charts',
      ],
      nested: chartsNested(),
    };
  return {
    resource: PRODUCT_RESOURCE[kind],
    validators: [
      `${V}.validateDepositDetailForUpdate`,
      `${V}.validatePreClosureDetailForUpdate`,
      `${V}.validateDepositTermDetailForUpdate`,
      `${V}.validateDepositAmountForUpdate`,
      `${V}.validateTaxWithHoldingParams`,
      ...(rd ? [`${V}.validateRecurringDepositUpdate`] : []),
    ],
    supported: `${V}.validateFor${label}Update`,
    nested: chartsNested(),
  };
};

function register(app: FastifyInstance, kind: 'fixed' | 'recurring') {
  const base = kind === 'fixed' ? '/v1/fixeddepositproducts' : '/v1/recurringdepositproducts';
  const P = kind === 'fixed' ? 'FIXEDDEPOSITPRODUCT' : 'RECURRINGDEPOSITPRODUCT';
  const tag = kind === 'fixed' ? 'Productos de depósito a plazo fijo' : 'Productos de depósito recurrente';
  const fields = [...PRODUCT_FIELDS];
  // Los productos de plazo fijo no están en el contrato heredado de DOM-F04 (su propietario es DOM-F08): se publican como adaptador.
  const mk = (m: Method, u: string, e: Parameters<typeof op>[2]): RouteDoc =>
    kind === 'fixed'
      ? {
          ...e,
          method: m,
          url: u,
          operationId: `ext_fixedDepositProduct_${m.toLowerCase()}${u.includes('template') ? 'Template' : u.includes('{') ? 'One' : ''}`,
          summary: e.summary ?? `${m} ${u}`,
          extension: 'Adaptador DOM-F08 Catálogo de productos y precios (FixedDepositProductsApiResource)',
        }
      : op(m, u, e);

  route(app, mk('GET', base, { tag, permission: `READ_${P}`, response: 'list' }), async () => {
    const list = await prisma.savingsProduct.findMany({
      where: { deposit_type_enum: KIND_TYPE[kind] },
      orderBy: { id: 'asc' },
    });
    return Promise.all(list.map((p) => productJson(prisma, p)));
  });
  route(app, mk('GET', `${base}/template`, { tag, permission: `READ_${P}` }), async () =>
    productTemplate(prisma, kind),
  );
  route(app, mk('GET', `${base}/{productId}`, { tag, permission: `READ_${P}` }), async (req) =>
    productJson(prisma, await loadProduct(prisma, pathId(req, 'productId'), kind)),
  );

  route(app, mk('POST', base, { tag, permission: `CREATE_${P}`, response: 'command' }), async (req) => {
    const b = body(req);
    validate(b, depositProductValidation(kind, 'create'));
    depositProductRules(
      kind,
      {
        min: int(b, 'minDepositTerm'),
        minType: int(b, 'minDepositTermTypeId'),
        max: int(b, 'maxDepositTerm'),
        maxType: int(b, 'maxDepositTermTypeId'),
      },
      Array.isArray(b.charts) && b.charts.length > 0,
      num(b, 'nominalAnnualInterestRate'),
    );
    depositAmountRules(kind, b);
    return prisma.$transaction(async (db) => {
      await assertUniqueNames(db, kind, b);
      const { data } = assign(b, fields);
      const p = await db.savingsProduct.create({
        data: { currency_multiplesof: 0, ...data, deposit_type_enum: KIND_TYPE[kind] } as never,
      });
      const term = assign(b, PRODUCT_TERM_FIELDS).data;
      await db.depositProductTermAndPreclosure.create({
        data: { pre_closure_penal_applicable: false, ...term, savings_product_id: p.id } as never,
      });
      if (kind === 'recurring')
        await db.depositProductRecurringDetail.create({
          data: {
            is_mandatory: false,
            allow_withdrawal: false,
            adjust_advance_towards_future_payments: false,
            ...assign(b, RECURRING_FIELDS).data,
            savings_product_id: p.id,
          } as never,
        });
      await saveCharts(db, p.id, b.charts, p.currency_code ?? 'EUR', b);
      await linkCharges(db, p.id, b.charges);
      return { resourceId: p.id };
    });
  });

  route(
    app,
    mk('PUT', `${base}/{productId}`, { tag, permission: `UPDATE_${P}`, response: 'command' }),
    async (req) => {
      const b = body(req);
      const id = pathId(req, 'productId');
      validate(b, depositProductValidation(kind, 'update'));
      return prisma.$transaction(async (db) => {
        const p = await loadProduct(db, id, kind);
        const t = await db.depositProductTermAndPreclosure.findFirst({ where: { savings_product_id: id } });
        depositProductRules(
          kind,
          {
            min: has(b, 'minDepositTerm') ? int(b, 'minDepositTerm') : (t?.min_deposit_term ?? null),
            minType: has(b, 'minDepositTermTypeId')
              ? int(b, 'minDepositTermTypeId')
              : (t?.min_deposit_term_type_enum ?? null),
            max: has(b, 'maxDepositTerm') ? int(b, 'maxDepositTerm') : (t?.max_deposit_term ?? null),
            maxType: has(b, 'maxDepositTermTypeId')
              ? int(b, 'maxDepositTermTypeId')
              : (t?.max_deposit_term_type_enum ?? null),
          },
          true,
          p.nominal_annual_interest_rate,
        );
        depositAmountRules(kind, {
          minDepositAmount: t?.min_deposit_amount,
          maxDepositAmount: t?.max_deposit_amount,
          depositAmount: t?.deposit_amount,
          ...b,
        });
        await assertUniqueNames(db, kind, b, id);
        const main = assign(b, fields, p);
        await db.savingsProduct.update({ where: { id }, data: main.data as never });
        const term = assign(b, PRODUCT_TERM_FIELDS, (t ?? {}) as Record<string, unknown>);
        if (t)
          await db.depositProductTermAndPreclosure.update({ where: { id: t.id }, data: term.data as never });
        const changes: Record<string, unknown> = { ...main.changes, ...term.changes };
        if (kind === 'recurring') {
          const r = await db.depositProductRecurringDetail.findFirst({ where: { savings_product_id: id } });
          const rec = assign(b, RECURRING_FIELDS, (r ?? {}) as Record<string, unknown>);
          if (r)
            await db.depositProductRecurringDetail.update({ where: { id: r.id }, data: rec.data as never });
          Object.assign(changes, rec.changes);
        }
        if (Array.isArray(b.charts)) {
          await saveCharts(db, id, b.charts, p.currency_code ?? 'EUR', b);
          changes.charts = b.charts;
        }
        if (Array.isArray(b.charges)) {
          await linkCharges(db, id, b.charges);
          changes.charges = b.charges;
        }
        return { resourceId: id, changes };
      });
    },
  );

  route(
    app,
    mk('DELETE', `${base}/{productId}`, { tag, permission: `DELETE_${P}`, response: 'command' }),
    async (req) => {
      const id = pathId(req, 'productId');
      return prisma.$transaction(async (db) => {
        await loadProduct(db, id, kind);
        if (await db.savingsAccount.count({ where: { product_id: id } }))
          throw dataIntegrity(
            `error.msg.${PRODUCT_RESOURCE[kind]}.unknown.data.integrity.issue`,
            'Unknown data integrity issue with resource: the product has accounts',
            'id',
          );
        await saveCharts(db, id, [], '', {});
        await db.depositProductTermAndPreclosure.deleteMany({ where: { savings_product_id: id } });
        await db.depositProductRecurringDetail.deleteMany({ where: { savings_product_id: id } });
        await db.savingsProductCharge.deleteMany({ where: { savings_product_id: id } });
        await db.savingsProduct.delete({ where: { id } });
        return { resourceId: id };
      });
    },
  );
}

export function registerDepositProducts(app: FastifyInstance) {
  register(app, 'fixed');
  register(app, 'recurring');
}
