import type { FastifyInstance } from 'fastify';
import { BUSINESS_RULES, ChargeAppliesTo, deploymentStatus, FIELD_REQ, SPEC as spec } from '@f08/shared';
import { prisma } from '../db';
import { ROUTES, route } from '../registry';

/** Operaciones del contrato TO-BE propuesto que esta implementación no expone, con su motivo. */
export const NOT_IMPLEMENTED: Record<string, string> = {
  handleCommandsShareProduct:
    'POST /v1/products/{type}/{productId}?command=… delega en CommandWrapperBuilder.createProductCommand; los comandos concretos no se han verificado estáticamente.',
};

export function catalogRoutes(app: FastifyInstance) {
  route(
    app,
    {
      method: 'GET',
      url: '/v1/catalog/summary',
      operationId: 'retrieveCatalogSummary',
      tag: 'Catálogo',
      summary: 'Resumen del catálogo para el cuadro de mando',
      requirements: ['DOM-F08-FR-001', 'DOM-F08-FR-013'],
      extension: 'Operación de lectura agregada para el cuadro de mando de la aplicación.',
      response: 'object',
    },
    async () => {
      const [loans, wcs, shares, charges, components, groups, floating, charts, funds, rates, formats] =
        await Promise.all([
          prisma.loanProduct.findMany({ include: { charges: true } }),
          prisma.workingCapitalLoanProduct.findMany(),
          prisma.shareProduct.findMany({
            include: { marketPrices: { orderBy: { fromDate: 'asc' } }, dividends: true },
          }),
          prisma.charge.findMany({ where: { deleted: false } }),
          prisma.taxComponent.findMany({ include: { history: { orderBy: { startDate: 'asc' } } } }),
          prisma.taxGroup.count(),
          prisma.floatingRate.findMany({ include: { periods: { orderBy: { fromDate: 'asc' } } } }),
          prisma.interestRateChart.findMany({ include: { slabs: { orderBy: { fromPeriod: 'asc' } } } }),
          prisma.fund.count(),
          prisma.rate.count(),
          prisma.accountNumberFormat.count(),
        ]);
      const statusCount = (rows: { startDate: string | null; closeDate: string | null }[]) => {
        const out = { SCHEDULED: 0, ACTIVE: 0, CLOSED: 0 };
        rows.forEach((r) => out[deploymentStatus(r.startDate, r.closeDate)]++);
        return out;
      };
      const byApplies = ChargeAppliesTo.map((a) => ({
        name: a.label,
        fees: charges.filter((c) => c.chargeAppliesTo === a.id && !c.penalty).length,
        penalties: charges.filter((c) => c.chargeAppliesTo === a.id && c.penalty).length,
      }));
      return {
        counts: {
          loanProducts: loans.length,
          workingCapitalProducts: wcs.length,
          shareProducts: shares.length,
          charges: charges.length,
          taxComponents: components.length,
          taxGroups: groups,
          floatingRates: floating.length,
          interestRateCharts: charts.length,
          funds,
          rates,
          accountNumberFormats: formats,
        },
        deployment: [
          { family: 'Préstamo', ...statusCount(loans) },
          { family: 'Capital circulante', ...statusCount(wcs) },
          { family: 'Acciones', ACTIVE: shares.length, SCHEDULED: 0, CLOSED: 0 },
        ],
        chargesByAppliesTo: byApplies,
        loanPricing: loans.map((l) => ({
          name: l.shortName,
          fullName: l.name,
          rate: l.interestRatePerPeriod ?? l.defaultDifferentialLendingRate ?? 0,
          minRate: l.minInterestRatePerPeriod ?? l.minDifferentialLendingRate ?? 0,
          maxRate: l.maxInterestRatePerPeriod ?? l.maxDifferentialLendingRate ?? 0,
          floating: l.isLinkedToFloatingInterestRates,
          principal: l.principal,
          maxPrincipal: l.maxPrincipal ?? l.principal,
          charges: l.charges.length,
        })),
        taxes: components.map((c) => ({ name: c.name, percentage: c.percentage, history: c.history.length })),
        floatingRates: floating.map((f) => ({
          name: f.name,
          base: f.isBaseLendingRate,
          periods: f.periods.map((p) => ({
            fromDate: p.fromDate,
            rate: p.interestRate,
            differential: p.isDifferentialToBaseLendingRate,
          })),
        })),
        charts: charts.map((c) => ({
          name: c.name,
          slabs: c.slabs.map((s) => ({
            label:
              s.fromPeriod != null
                ? `${s.fromPeriod}-${s.toPeriod ?? '∞'}`
                : `${s.amountRangeFrom}-${s.amountRangeTo ?? '∞'}`,
            rate: s.annualInterestRate,
          })),
        })),
        shares: shares.map((s) => ({
          name: s.name,
          issued: s.sharesIssued,
          total: s.totalShares,
          capital: s.capitalAmount,
          prices: s.marketPrices.map((m) => ({ fromDate: m.fromDate, value: m.shareValue })),
        })),
      };
    },
  );

  route(
    app,
    {
      method: 'GET',
      url: '/v1/catalog/traceability',
      operationId: 'retrieveTraceability',
      tag: 'Catálogo',
      summary: 'Trazabilidad requisito → operación → regla',
      requirements: ['DOM-F08-FR-013'],
      extension: 'Trazabilidad de la implementación respecto a la especificación TO-BE.',
      response: 'object',
    },
    async () => {
      const implemented = new Set(ROUTES.map((r) => r.contractOperationId).filter(Boolean));
      return {
        domain: { id: spec.domainId, name: spec.domainName, status: spec.status, source: spec.source },
        functionalRequirements: spec.functionalRequirements.map((fr) => ({
          ...fr,
          operations: ROUTES.filter((r) => r.requirements.includes(fr.id)).map((r) => `${r.method} ${r.url}`),
        })),
        inherited: spec.inherited,
        contract: {
          openapi: spec.contract.openapi,
          total: spec.contract.operations.length,
          implemented: spec.contract.operations.filter((o) => implemented.has(o.operationId)).length,
          operations: spec.contract.operations.map((o) => ({
            ...o,
            implemented: implemented.has(o.operationId),
            note: NOT_IMPLEMENTED[o.operationId] ?? null,
          })),
          extensions: ROUTES.filter((r) => r.extension).map((r) => ({
            method: r.method,
            url: r.url,
            operationId: r.operationId,
            note: r.extension,
          })),
        },
        tables: spec.tables,
        fieldRules: Object.entries(FIELD_REQ).flatMap(([resource, fields]) =>
          Object.entries(fields).map(([field, requirement]) => ({ resource, field, requirement })),
        ),
        businessRules: BUSINESS_RULES,
      };
    },
  );
}
