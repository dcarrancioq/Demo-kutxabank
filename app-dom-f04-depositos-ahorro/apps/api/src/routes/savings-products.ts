/** Catálogo de productos de ahorro: SavingsProductsApiResource (APP-009). */
import type { FastifyInstance } from 'fastify';
import { prisma } from '../db';
import { dataIntegrity } from '../errors';
import { body, op, pathId, route } from '../registry';
import { validate, type ValidateOptions } from '../validation';
import { loadProduct, KIND_TYPE } from '../domain/common';
import { assign, SAVINGS_PRODUCT_FIELDS } from '../domain/fields';
import { assertUniqueNames, linkCharges, productTemplate } from '../domain/products';
import { productJson } from '../domain/serialize';

const RES = 'savingsproduct';
const TAG = 'Productos de ahorro';
const EXTRA = [
  'SavingsProductDataValidator.validateOverdraftParams',
  'SavingsProductDataValidator.validateLienParams',
  'SavingsProductDataValidator.validateTaxWithHoldingParams',
];
export const SAVINGS_PRODUCT_CREATE: ValidateOptions = {
  resource: RES,
  validators: [
    'SavingsProductDataValidator.validateForCreate',
    ...EXTRA,
    'SavingsProductValidator.validateLockinDetails',
  ],
  required: [
    'name',
    'shortName',
    'currencyCode',
    'digitsAfterDecimal',
    'nominalAnnualInterestRate',
    'interestCompoundingPeriodType',
    'interestPostingPeriodType',
    'interestCalculationType',
    'interestCalculationDaysInYearType',
    'accountingRule',
  ],
};
export const SAVINGS_PRODUCT_UPDATE: ValidateOptions = {
  resource: RES,
  validators: ['SavingsProductDataValidator.validateForUpdate', ...EXTRA],
};

export function registerSavingsProducts(app: FastifyInstance) {
  route(
    app,
    op('GET', '/v1/savingsproducts', { tag: TAG, permission: 'READ_SAVINGSPRODUCT', response: 'list' }),
    async () => {
      const list = await prisma.savingsProduct.findMany({
        where: { deposit_type_enum: KIND_TYPE.savings },
        orderBy: { id: 'asc' },
      });
      return Promise.all(list.map((p) => productJson(prisma, p)));
    },
  );
  route(
    app,
    op('GET', '/v1/savingsproducts/template', { tag: TAG, permission: 'READ_SAVINGSPRODUCT' }),
    async () => productTemplate(prisma, 'savings'),
  );
  route(
    app,
    op('GET', '/v1/savingsproducts/{productId}', { tag: TAG, permission: 'READ_SAVINGSPRODUCT' }),
    async (req) => productJson(prisma, await loadProduct(prisma, pathId(req, 'productId'), 'savings')),
  );

  route(
    app,
    op('POST', '/v1/savingsproducts', { tag: TAG, permission: 'CREATE_SAVINGSPRODUCT', response: 'command' }),
    async (req) => {
      const b = body(req);
      validate(b, SAVINGS_PRODUCT_CREATE);
      return prisma.$transaction(async (db) => {
        await assertUniqueNames(db, 'savings', b);
        const { data } = assign(b, SAVINGS_PRODUCT_FIELDS);
        const p = await db.savingsProduct.create({
          data: { currency_multiplesof: 0, ...data, deposit_type_enum: KIND_TYPE.savings } as never,
        });
        await linkCharges(db, p.id, b.charges);
        return { resourceId: p.id };
      });
    },
  );
  route(
    app,
    op('PUT', '/v1/savingsproducts/{productId}', {
      tag: TAG,
      permission: 'UPDATE_SAVINGSPRODUCT',
      response: 'command',
    }),
    async (req) => {
      const b = body(req);
      const id = pathId(req, 'productId');
      validate(b, SAVINGS_PRODUCT_UPDATE);
      return prisma.$transaction(async (db) => {
        const p = await loadProduct(db, id, 'savings');
        await assertUniqueNames(db, 'savings', b, id);
        const { data, changes } = assign(b, SAVINGS_PRODUCT_FIELDS, p);
        await db.savingsProduct.update({ where: { id }, data: data as never });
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
    op('DELETE', '/v1/savingsproducts/{productId}', {
      tag: TAG,
      permission: 'DELETE_SAVINGSPRODUCT',
      response: 'command',
    }),
    async (req) => {
      const id = pathId(req, 'productId');
      return prisma.$transaction(async (db) => {
        await loadProduct(db, id, 'savings');
        if (await db.savingsAccount.count({ where: { product_id: id } }))
          throw dataIntegrity(
            'error.msg.product.savings.unknown.data.integrity.issue',
            'Unknown data integrity issue with resource: the product has accounts',
            'id',
          );
        await db.savingsProductCharge.deleteMany({ where: { savings_product_id: id } });
        await db.savingsProduct.delete({ where: { id } });
        return { resourceId: id };
      });
    },
  );
}
