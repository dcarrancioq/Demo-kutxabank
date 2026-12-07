// Datos de demostración SINTÉTICOS (no proceden de ningún entorno real) para explorar el catálogo.
import { prisma } from './db';

const day = (offset: number) => {
  const d = new Date();
  d.setUTCDate(d.getUTCDate() + offset);
  return d.toISOString().slice(0, 10);
};

async function main() {
  await prisma.$transaction([
    prisma.shareDividend.deleteMany(),
    prisma.shareMarketPrice.deleteMany(),
    prisma.shareProduct.deleteMany(),
    prisma.productMix.deleteMany(),
    prisma.loanProductCharge.deleteMany(),
    prisma.loanProduct.deleteMany(),
    prisma.workingCapitalLoanProduct.deleteMany(),
    prisma.charge.deleteMany(),
    prisma.taxGroupMapping.deleteMany(),
    prisma.taxGroup.deleteMany(),
    prisma.taxComponentHistory.deleteMany(),
    prisma.taxComponent.deleteMany(),
    prisma.interestRateSlab.deleteMany(),
    prisma.interestRateChart.deleteMany(),
    prisma.floatingRatePeriod.deleteMany(),
    prisma.floatingRate.deleteMany(),
    prisma.rate.deleteMany(),
    prisma.accountNumberFormat.deleteMany(),
    prisma.fund.deleteMany(),
  ]);

  const fundOwn = await prisma.fund.create({ data: { name: 'Fondos propios', externalId: 'FND-PROPIOS' } });
  const fundBei = await prisma.fund.create({ data: { name: 'Línea BEI pymes', externalId: 'FND-BEI-2026' } });
  await prisma.fund.create({ data: { name: 'Fondo de microfinanzas', externalId: 'FND-MICRO' } });

  await prisma.rate.createMany({
    data: [
      { name: 'Bonificación nómina domiciliada', percentage: 0.5, productApply: 1, active: true },
      { name: 'Recargo sin seguro vinculado', percentage: 0.75, productApply: 1, active: true },
      { name: 'Tipo campaña verano (retirado)', percentage: 1.25, productApply: 1, active: false },
    ],
  });

  const blr = await prisma.floatingRate.create({
    data: {
      name: 'Euríbor 12M (referencia demo)',
      isBaseLendingRate: true,
      periods: {
        create: [
          { fromDate: day(-540), interestRate: 3.68 },
          { fromDate: day(-450), interestRate: 3.45 },
          { fromDate: day(-360), interestRate: 3.16 },
          { fromDate: day(-270), interestRate: 2.71 },
          { fromDate: day(-180), interestRate: 2.47 },
          { fromDate: day(-90), interestRate: 2.21 },
          { fromDate: day(-10), interestRate: 2.18 },
        ],
      },
    },
  });
  const diff = await prisma.floatingRate.create({
    data: {
      name: 'Euríbor + diferencial hipotecario',
      periods: {
        create: [
          { fromDate: day(-360), interestRate: 0.99, isDifferentialToBaseLendingRate: true },
          { fromDate: day(-120), interestRate: 0.89, isDifferentialToBaseLendingRate: true },
        ],
      },
    },
  });

  const iva = await prisma.taxComponent.create({
    data: {
      name: 'IVA general',
      percentage: 21,
      creditAccountType: 2,
      creditAccountId: 2472,
      startDate: day(-730),
      history: { create: [{ percentage: 18, startDate: day(-1460), endDate: day(-730) }] },
    },
  });
  const ajd = await prisma.taxComponent.create({
    data: {
      name: 'AJD (documentado)',
      percentage: 1.5,
      creditAccountType: 2,
      creditAccountId: 4751,
      startDate: day(-400),
    },
  });
  const igic = await prisma.taxComponent.create({
    data: {
      name: 'IGIC Canarias',
      percentage: 7,
      creditAccountType: 2,
      creditAccountId: 4773,
      startDate: day(-600),
      history: { create: [{ percentage: 6.5, startDate: day(-1200), endDate: day(-600) }] },
    },
  });
  await prisma.taxComponent.create({
    data: {
      name: 'Retención IRPF capital',
      percentage: 19,
      debitAccountType: 2,
      debitAccountId: 4751,
      startDate: day(-300),
    },
  });

  const grpGeneral = await prisma.taxGroup.create({
    data: {
      name: 'Comisiones peninsulares',
      mappings: {
        create: [
          { taxComponentId: iva.id, startDate: day(-700) },
          { taxComponentId: ajd.id, startDate: day(-390) },
        ],
      },
    },
  });
  await prisma.taxGroup.create({
    data: {
      name: 'Comisiones Canarias',
      mappings: { create: [{ taxComponentId: igic.id, startDate: day(-590) }] },
    },
  });

  const ch = (data: Parameters<typeof prisma.charge.create>[0]['data']) => prisma.charge.create({ data });
  const apertura = await ch({
    name: 'Comisión de apertura',
    currencyCode: 'EUR',
    chargeAppliesTo: 1,
    chargeTimeType: 1,
    chargeCalculationType: 2,
    amount: 1,
    minCap: 150,
    maxCap: 1500,
    taxGroupId: grpGeneral.id,
  });
  const estudio = await ch({
    name: 'Gastos de estudio',
    currencyCode: 'EUR',
    chargeAppliesTo: 1,
    chargeTimeType: 1,
    chargeCalculationType: 1,
    amount: 120,
  });
  const cuota = await ch({
    name: 'Gestión de cuota',
    currencyCode: 'EUR',
    chargeAppliesTo: 1,
    chargeTimeType: 8,
    chargeCalculationType: 1,
    amount: 2.5,
  });
  const impago = await ch({
    name: 'Penalización por impago',
    currencyCode: 'EUR',
    chargeAppliesTo: 1,
    chargeTimeType: 9,
    chargeCalculationType: 2,
    amount: 2,
    penalty: true,
  });
  await ch({
    name: 'Comisión por tramo',
    currencyCode: 'EUR',
    chargeAppliesTo: 1,
    chargeTimeType: 12,
    chargeCalculationType: 5,
    amount: 0.25,
  });
  await ch({
    name: 'Mantenimiento mensual',
    currencyCode: 'EUR',
    chargeAppliesTo: 2,
    chargeTimeType: 7,
    chargeCalculationType: 1,
    amount: 3,
    feeInterval: 1,
    taxGroupId: grpGeneral.id,
  });
  await ch({
    name: 'Retirada en cajero ajeno',
    currencyCode: 'EUR',
    chargeAppliesTo: 2,
    chargeTimeType: 5,
    chargeCalculationType: 2,
    amount: 0.5,
    minCap: 2,
  });
  await ch({
    name: 'Cuenta inactiva',
    currencyCode: 'EUR',
    chargeAppliesTo: 2,
    chargeTimeType: 16,
    chargeCalculationType: 1,
    amount: 5,
  });
  await ch({
    name: 'Descubierto',
    currencyCode: 'EUR',
    chargeAppliesTo: 2,
    chargeTimeType: 10,
    chargeCalculationType: 1,
    amount: 15,
    penalty: true,
  });
  await ch({
    name: 'Emisión de certificado',
    currencyCode: 'EUR',
    chargeAppliesTo: 3,
    chargeTimeType: 2,
    chargeCalculationType: 1,
    amount: 10,
  });
  await ch({
    name: 'Alta de socio',
    currencyCode: 'EUR',
    chargeAppliesTo: 4,
    chargeTimeType: 13,
    chargeCalculationType: 1,
    amount: 25,
  });
  await ch({
    name: 'Compra de participaciones',
    currencyCode: 'EUR',
    chargeAppliesTo: 4,
    chargeTimeType: 14,
    chargeCalculationType: 2,
    amount: 0.3,
  });
  await ch({
    name: 'Formalización circulante',
    currencyCode: 'EUR',
    chargeAppliesTo: 5,
    chargeTimeType: 1,
    chargeCalculationType: 1,
    amount: 90,
  });

  await prisma.accountNumberFormat.createMany({
    data: [
      { accountType: 1, prefixType: 1 },
      { accountType: 2, prefixType: 201 },
      { accountType: 3, prefixType: 301 },
      { accountType: 7, prefixType: 401, prefixCharacter: 'WC' },
    ],
  });

  await prisma.interestRateChart.create({
    data: {
      name: 'Depósito a plazo fijo 2026',
      description: 'Tramos por plazo',
      fromDate: day(-60),
      slabs: {
        create: [
          {
            periodType: 2,
            fromPeriod: 1,
            toPeriod: 3,
            annualInterestRate: 1.25,
            currencyCode: 'EUR',
            description: '1-3 meses',
          },
          {
            periodType: 2,
            fromPeriod: 4,
            toPeriod: 6,
            annualInterestRate: 1.75,
            currencyCode: 'EUR',
            description: '4-6 meses',
          },
          {
            periodType: 2,
            fromPeriod: 7,
            toPeriod: 12,
            annualInterestRate: 2.1,
            currencyCode: 'EUR',
            description: '7-12 meses',
          },
          {
            periodType: 2,
            fromPeriod: 13,
            toPeriod: 24,
            annualInterestRate: 2.4,
            currencyCode: 'EUR',
            description: '13-24 meses',
          },
          {
            periodType: 2,
            fromPeriod: 25,
            toPeriod: 60,
            annualInterestRate: 2.65,
            currencyCode: 'EUR',
            description: '25-60 meses',
          },
        ],
      },
    },
  });
  await prisma.interestRateChart.create({
    data: {
      name: 'Cuenta remunerada por saldo',
      fromDate: day(-30),
      endDate: day(335),
      isPrimaryGroupingByAmount: true,
      slabs: {
        create: [
          { amountRangeFrom: 0, amountRangeTo: 10000, annualInterestRate: 0.5, currencyCode: 'EUR' },
          { amountRangeFrom: 10000, amountRangeTo: 50000, annualInterestRate: 1.1, currencyCode: 'EUR' },
          { amountRangeFrom: 50000, amountRangeTo: 250000, annualInterestRate: 1.6, currencyCode: 'EUR' },
        ],
      },
    },
  });

  const base = {
    currencyCode: 'EUR',
    digitsAfterDecimal: 2,
    inMultiplesOf: 1,
    repaymentEvery: 1,
    repaymentFrequencyType: 2,
    amortizationType: 1,
    interestType: 0,
    interestCalculationPeriodType: 1,
    transactionProcessingStrategyCode: 'mifos-standard-strategy',
    daysInYearType: 365,
    daysInMonthType: 30,
    accountingRule: 3,
  };
  const loan = (data: Record<string, unknown>, charges: number[] = []) =>
    prisma.loanProduct.create({
      data: { ...base, ...data, charges: { create: charges.map((chargeId) => ({ chargeId })) } } as never,
    });

  const hipoteca = await loan(
    {
      name: 'Hipoteca Vivienda Variable',
      shortName: 'HIPV',
      externalId: 'LP-HIPV',
      description: 'Hipoteca a tipo variable referenciada a Euríbor',
      fundId: fundOwn.id,
      startDate: day(-500),
      principal: 180000,
      minPrincipal: 30000,
      maxPrincipal: 600000,
      numberOfRepayments: 300,
      minNumberOfRepayments: 60,
      maxNumberOfRepayments: 360,
      isLinkedToFloatingInterestRates: true,
      floatingRatesId: diff.id,
      interestRateDifferential: 0.89,
      minDifferentialLendingRate: 0.5,
      defaultDifferentialLendingRate: 0.89,
      maxDifferentialLendingRate: 2,
      isFloatingInterestRateCalculationAllowed: true,
      isInterestRecalculationEnabled: true,
    },
    [apertura.id, estudio.id, impago.id],
  );
  const personal = await loan(
    {
      name: 'Préstamo Personal Consumo',
      shortName: 'PPC',
      externalId: 'LP-PPC',
      fundId: fundOwn.id,
      startDate: day(-300),
      principal: 12000,
      minPrincipal: 1000,
      maxPrincipal: 60000,
      numberOfRepayments: 48,
      minNumberOfRepayments: 6,
      maxNumberOfRepayments: 96,
      interestRatePerPeriod: 7.95,
      minInterestRatePerPeriod: 5.5,
      maxInterestRatePerPeriod: 11.5,
      interestRateFrequencyType: 3,
    },
    [apertura.id, cuota.id, impago.id],
  );
  const auto = await loan(
    {
      name: 'Préstamo Vehículo Eco',
      shortName: 'PVE',
      externalId: 'LP-PVE',
      fundId: fundBei.id,
      startDate: day(-120),
      principal: 25000,
      minPrincipal: 5000,
      maxPrincipal: 75000,
      numberOfRepayments: 84,
      minNumberOfRepayments: 12,
      maxNumberOfRepayments: 96,
      interestRatePerPeriod: 5.25,
      minInterestRatePerPeriod: 4.25,
      maxInterestRatePerPeriod: 8,
      interestRateFrequencyType: 3,
      amortizationType: 0,
    },
    [apertura.id, impago.id],
  );
  await loan(
    {
      name: 'Microcrédito Grupo Solidario',
      shortName: 'MGS',
      externalId: 'LP-MGS',
      fundId: fundBei.id,
      startDate: day(-700),
      principal: 1500,
      minPrincipal: 300,
      maxPrincipal: 5000,
      numberOfRepayments: 26,
      minNumberOfRepayments: 12,
      maxNumberOfRepayments: 52,
      repaymentFrequencyType: 1,
      interestRatePerPeriod: 18,
      minInterestRatePerPeriod: 12,
      maxInterestRatePerPeriod: 24,
      interestRateFrequencyType: 3,
      interestType: 1,
      includeInBorrowerCycle: true,
    },
    [cuota.id],
  );
  await loan(
    {
      name: 'Préstamo Estudios Máster',
      shortName: 'PEM',
      externalId: 'LP-PEM',
      startDate: day(30),
      principal: 20000,
      minPrincipal: 3000,
      maxPrincipal: 40000,
      numberOfRepayments: 72,
      interestRatePerPeriod: 3.9,
      minInterestRatePerPeriod: 2.9,
      maxInterestRatePerPeriod: 5.9,
      interestRateFrequencyType: 3,
    },
    [estudio.id],
  );
  await loan(
    {
      name: 'Préstamo Campaña Renove 2024',
      shortName: 'PCR24',
      externalId: 'LP-PCR24',
      startDate: day(-900),
      closeDate: day(-200),
      principal: 8000,
      minPrincipal: 1000,
      maxPrincipal: 15000,
      numberOfRepayments: 36,
      interestRatePerPeriod: 6.5,
      minInterestRatePerPeriod: 6.5,
      maxInterestRatePerPeriod: 6.5,
      interestRateFrequencyType: 3,
    },
    [],
  );
  await prisma.productMix.createMany({
    data: [
      { productId: hipoteca.id, restrictedProductId: auto.id },
      { productId: auto.id, restrictedProductId: hipoteca.id },
    ],
  });
  void personal;

  await prisma.workingCapitalLoanProduct.createMany({
    data: [
      {
        name: 'Circulante Pyme Facturas',
        shortName: 'CPF',
        externalId: 'WC-CPF',
        fundId: fundBei.id,
        startDate: day(-200),
        currencyCode: 'EUR',
        digitsAfterDecimal: 2,
        inMultiplesOf: 1,
        amortizationType: 1,
        npvDayCount: 360,
        principal: 50000,
        minPrincipal: 10000,
        maxPrincipal: 250000,
        periodPaymentRate: 12,
        minPeriodPaymentRate: 5,
        maxPeriodPaymentRate: 25,
        discount: 1.5,
        repaymentEvery: 1,
        repaymentFrequencyType: 2,
        delinquencyGraceDays: 5,
        accountingRule: 1,
      },
      {
        name: 'Circulante Agro Campaña',
        shortName: 'CAC',
        externalId: 'WC-CAC',
        fundId: fundOwn.id,
        startDate: day(15),
        currencyCode: 'EUR',
        digitsAfterDecimal: 2,
        amortizationType: 1,
        npvDayCount: 365,
        principal: 30000,
        minPrincipal: 5000,
        maxPrincipal: 120000,
        periodPaymentRate: 8,
        minPeriodPaymentRate: 4,
        maxPeriodPaymentRate: 15,
        repaymentEvery: 30,
        repaymentFrequencyType: 0,
        accountingRule: 1,
      },
    ],
  });

  await prisma.shareProduct.create({
    data: {
      name: 'Aportaciones Cooperativas',
      shortName: 'APC',
      externalId: 'SP-APC',
      description: 'Capital social de socios cooperativistas',
      currencyCode: 'EUR',
      digitsAfterDecimal: 2,
      inMultiplesOf: 1,
      totalShares: 1000000,
      sharesIssued: 640000,
      unitPrice: 10,
      capitalAmount: 6400000,
      minimumShares: 5,
      nominalShares: 10,
      maximumShares: 5000,
      lockinPeriodFrequency: 12,
      lockinPeriodFrequencyType: 2,
      accountingRule: 2,
      marketPrices: {
        create: [
          { fromDate: day(-720), shareValue: 9.4 },
          { fromDate: day(-540), shareValue: 9.7 },
          { fromDate: day(-360), shareValue: 9.85 },
          { fromDate: day(-180), shareValue: 10 },
          { fromDate: day(-30), shareValue: 10.2 },
        ],
      },
      dividends: {
        create: [
          { amount: 128000, dividendPeriodStartDate: day(-730), dividendPeriodEndDate: day(-366), status: 2 },
          { amount: 141000, dividendPeriodStartDate: day(-365), dividendPeriodEndDate: day(-1), status: 1 },
        ],
      },
    },
  });
  await prisma.shareProduct.create({
    data: {
      name: 'Participaciones Empleados',
      shortName: 'PEM',
      externalId: 'SP-PEM',
      description: 'Plan de participación de empleados',
      currencyCode: 'EUR',
      digitsAfterDecimal: 2,
      totalShares: 200000,
      sharesIssued: 0,
      unitPrice: 25,
      capitalAmount: 0,
      nominalShares: 4,
      maximumShares: 2000,
      accountingRule: 2,
    },
  });
  void blr;
  console.log('Semilla de demostración cargada');
}

await main();
await prisma.$disconnect();
