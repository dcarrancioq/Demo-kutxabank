/**
 * Casos VAL/FLD generados a partir de las restricciones DataValidatorBuilder observadas en el código AS-IS
 * (campo `constraints` del requisito). Cada restricción produce una mutación inválida sobre una petición
 * válida de referencia; el resultado esperado es HTTP 400 con el código de error del parámetro.
 */
import { brief, errorCodes, errorParams, Resp } from './http.js';
import { DF, T } from './dates.js';
import { chart, fdProductBody, rdProductBody, savingsProductBody } from './fixtures.js';
import type { Case, Ctx, Outcome, Req } from './types.js';
import { fail, pass } from './types.js';

type Mode = 'create' | 'update';
type OpDef = {
  label: string;
  mode: Mode;
  /** Los parámetros se validan dentro del primer elemento de este array (p. ej. charges[0]). */
  nested?: string;
  base: (c: Ctx) => Promise<Record<string, unknown>> | Record<string, unknown>;
  send: (c: Ctx, body: Record<string, unknown>) => Promise<Resp>;
};

const uniq = () => Math.random().toString(36).slice(2, 8);
const txBase = (c: Ctx) => ({
  transactionDate: T(-1),
  transactionAmount: 10,
  paymentTypeId: c.w.paymentTypeId,
  ...DF,
});

const pendingSavings = (c: Ctx) => c.lazy('val.pendingSavings', () => c.ops.submitSavings());
const activeSavings = (c: Ctx) => c.lazy('val.activeSavings', () => c.ops.activeSavings(1000));
const approvedSavings = (c: Ctx) => c.lazy('val.approvedSavings', () => c.ops.approvedSavings());
const pendingFd = (c: Ctx) => c.lazy('val.pendingFd', () => c.ops.submitFd());
const pendingRd = (c: Ctx) => c.lazy('val.pendingRd', () => c.ops.submitRd());
const activeFd = (c: Ctx) => c.lazy('val.activeFd', () => c.ops.activeFd());
const activeRd = (c: Ctx) => c.lazy('val.activeRd', () => c.ops.activeRd());
const dueCharge = (c: Ctx) =>
  c.lazy('val.dueCharge', async () => {
    const id = await activeSavings(c);
    const r = await c.h.post(`/v1/savingsaccounts/${id}/charges`, {
      chargeId: c.w.charges.due,
      amount: 10,
      dueDate: T(-1),
      ...DF,
      locale: 'en',
    });
    return { account: id, charge: r.json?.resourceId as number };
  });

const savingsSubmit: OpDef = {
  label: 'POST /v1/savingsaccounts',
  mode: 'create',
  base: (c) => ({ clientId: c.w.clientId, productId: c.w.savingsProductId, submittedOnDate: T(-5), ...DF }),
  send: (c, b) => c.h.post('/v1/savingsaccounts', b),
};
const savingsProductCreate: OpDef = {
  label: 'POST /v1/savingsproducts',
  mode: 'create',
  base: () => savingsProductBody(uniq()),
  send: (c, b) => c.h.post('/v1/savingsproducts', b),
};
const fdProductCreate: OpDef = {
  label: 'POST /v1/fixeddepositproducts',
  mode: 'create',
  base: () => fdProductBody(uniq()),
  send: (c, b) => c.h.post('/v1/fixeddepositproducts', b),
};
const rdProductCreate: OpDef = {
  label: 'POST /v1/recurringdepositproducts',
  mode: 'create',
  base: () => rdProductBody(uniq()),
  send: (c, b) => c.h.post('/v1/recurringdepositproducts', b),
};
const fdSubmit: OpDef = {
  label: 'POST /v1/fixeddepositaccounts',
  mode: 'create',
  base: (c) => ({
    clientId: c.w.clientId,
    productId: c.w.fdProductId,
    submittedOnDate: T(-5),
    depositAmount: 5000,
    depositPeriod: 12,
    depositPeriodFrequencyId: 2,
    ...DF,
  }),
  send: (c, b) => c.h.post('/v1/fixeddepositaccounts', b),
};
const rdSubmit: OpDef = {
  label: 'POST /v1/recurringdepositaccounts',
  mode: 'create',
  base: (c) => ({
    clientId: c.w.clientId,
    productId: c.w.rdProductId,
    submittedOnDate: T(-5),
    depositPeriod: 12,
    depositPeriodFrequencyId: 2,
    mandatoryRecommendedDepositAmount: 100,
    recurringFrequency: 1,
    recurringFrequencyType: 2,
    isCalendarInherited: false,
    expectedFirstDepositOnDate: T(-4),
    ...DF,
  }),
  send: (c, b) => c.h.post('/v1/recurringdepositaccounts', b),
};
const update = (
  label: string,
  path: (c: Ctx) => Promise<string>,
  base: Record<string, unknown> = { locale: 'en' },
): OpDef => ({
  label,
  mode: 'update',
  base: () => ({ ...base }),
  send: async (c, b) => c.h.put(await path(c), b),
});
const command = (
  label: string,
  path: (c: Ctx) => Promise<string>,
  cmd: string,
  base: (c: Ctx) => Record<string, unknown>,
): OpDef => ({
  label,
  mode: 'create',
  base,
  send: async (c, b) => c.h.post(await path(c), b, { command: cmd }),
});

const OPS: Record<string, OpDef> = {
  'SavingsProductDataValidator.validateForCreate': savingsProductCreate,
  'SavingsProductDataValidator.validateOverdraftParams': savingsProductCreate,
  'SavingsProductDataValidator.validateTaxWithHoldingParams': savingsProductCreate,
  'SavingsProductDataValidator.validateLienParams': savingsProductCreate,
  'SavingsProductValidator.validateLockinDetails': savingsProductCreate,
  'SavingsProductDataValidator.validateForUpdate': update(
    'PUT /v1/savingsproducts/{id}',
    async (c) => `/v1/savingsproducts/${c.w.savingsProductId}`,
  ),
  'SavingsAccountDataValidator.validateForSubmit': savingsSubmit,
  'SavingsAccountDataValidator.validateSavingsCharges': {
    ...savingsSubmit,
    nested: 'charges',
    base: (c) => ({
      ...(savingsSubmit.base(c) as object),
      charges: [
        {
          chargeId: c.w.charges.annualFee,
          amount: 25,
          feeOnMonthDay: '01 December',
          monthDayFormat: 'dd MMMM',
        },
      ],
    }),
  },
  'SavingsAccountDataValidator.validateOverdraftParams': savingsSubmit,
  'SavingsAccountDataValidator.validateLienParams': savingsSubmit,
  'SavingsAccountDataValidator.validateForUpdate': update(
    'PUT /v1/savingsaccounts/{id}',
    async (c) => `/v1/savingsaccounts/${await pendingSavings(c)}`,
  ),
  'SavingsAccountDataValidator.validateForAssignSavingsOfficer': command(
    'POST /v1/savingsaccounts/{id}?command=assignSavingsOfficer',
    async (c) => `/v1/savingsaccounts/${await activeSavings(c)}`,
    'assignSavingsOfficer',
    (c) => ({ toSavingsOfficerId: c.w.staffId, assignmentDate: T(-1), ...DF }),
  ),
  'SavingsAccountDataValidator.validateForUnAssignSavingsOfficer': command(
    'POST /v1/savingsaccounts/{id}?command=unassignSavingsOfficer',
    async (c) => `/v1/savingsaccounts/${await activeSavings(c)}`,
    'unassignSavingsOfficer',
    () => ({ unassignedDate: T(-1), ...DF }),
  ),
  'DepositProductDataValidator.validateDepositDetailForCreate': fdProductCreate,
  'DepositProductDataValidator.validateDepositTermDeatilForCreate': fdProductCreate,
  'DepositProductDataValidator.validateDepositAmountForCreate': fdProductCreate,
  'DepositProductDataValidator.validatePreClosureDetailForCreate': fdProductCreate,
  'DepositProductDataValidator.validateTaxWithHoldingParams': fdProductCreate,
  'DepositProductDataValidator.validateChartsData': fdProductCreate,
  'DepositProductDataValidator.validateRecurringDetailForCreate': rdProductCreate,
  'DepositProductDataValidator.validateDepositDetailForUpdate': update(
    'PUT /v1/fixeddepositproducts/{id}',
    async (c) => `/v1/fixeddepositproducts/${c.w.fdProductId}`,
    { ...DF },
  ),
  'DepositProductDataValidator.validateDepositTermDetailForUpdate': update(
    'PUT /v1/fixeddepositproducts/{id}',
    async (c) => `/v1/fixeddepositproducts/${c.w.fdProductId}`,
    { ...DF },
  ),
  'DepositProductDataValidator.validateDepositAmountForUpdate': update(
    'PUT /v1/fixeddepositproducts/{id}',
    async (c) => `/v1/fixeddepositproducts/${c.w.fdProductId}`,
    { ...DF },
  ),
  'DepositProductDataValidator.validatePreClosureDetailForUpdate': update(
    'PUT /v1/fixeddepositproducts/{id}',
    async (c) => `/v1/fixeddepositproducts/${c.w.fdProductId}`,
    { ...DF },
  ),
  'DepositProductDataValidator.validateRecurringDepositUpdate': update(
    'PUT /v1/recurringdepositproducts/{id}',
    async (c) => `/v1/recurringdepositproducts/${c.w.rdProductId}`,
    { ...DF },
  ),
  'DepositAccountDataValidator.validateDepositDetailsForSubmit': fdSubmit,
  'DepositAccountDataValidator.validateDepositTermDeatilForSubmit': fdSubmit,
  'DepositAccountDataValidator.validateSavingsCharges': {
    ...fdSubmit,
    nested: 'charges',
    base: (c) => ({
      ...(fdSubmit.base(c) as object),
      charges: [
        {
          chargeId: c.w.charges.annualFee,
          amount: 25,
          feeOnMonthDay: '01 December',
          monthDayFormat: 'dd MMMM',
        },
      ],
    }),
  },
  'DepositAccountDataValidator.validatePreClosureDetailForSubmit': fdSubmit,
  'DepositAccountDataValidator.validateRateChartOverride': fdSubmit,
  'DepositAccountDataValidator.validateWithHoldTax': fdSubmit,
  'DepositAccountDataValidator.validateRecurringDetailForSubmit': rdSubmit,
  'DepositAccountDataValidator.validateDepositDetailsForUpdate': update(
    'PUT /v1/fixeddepositaccounts/{id}',
    async (c) => `/v1/fixeddepositaccounts/${await pendingFd(c)}`,
    { ...DF },
  ),
  'DepositAccountDataValidator.validateDepositTermDeatilForUpdate': update(
    'PUT /v1/fixeddepositaccounts/{id}',
    async (c) => `/v1/fixeddepositaccounts/${await pendingFd(c)}`,
    { ...DF },
  ),
  'DepositAccountDataValidator.validateRecurringDetailForUpdate': update(
    'PUT /v1/recurringdepositaccounts/{id}',
    async (c) => `/v1/recurringdepositaccounts/${await pendingRd(c)}`,
    { ...DF },
  ),
  'DepositAccountDataValidator.validateForInterestCalc': {
    label: 'GET /v1/fixeddepositaccounts/calculate-fd-interest',
    mode: 'create',
    base: () => ({
      principalAmount: 10000,
      annualInterestRate: 3,
      tenureInMonths: 12,
      interestCompoundingPeriodInMonths: 3,
      interestPostingPeriodInMonths: 3,
    }),
    send: (c, b) =>
      c.h.get(
        '/v1/fixeddepositaccounts/calculate-fd-interest',
        Object.fromEntries(Object.entries(b).filter(([, v]) => v !== null)),
      ),
  },
  'SavingsAccountTransactionDataValidator.validate': command(
    'POST /v1/savingsaccounts/{id}/transactions?command=deposit',
    async (c) => `/v1/savingsaccounts/${await activeSavings(c)}/transactions`,
    'deposit',
    txBase,
  ),
  'SavingsAccountTransactionDataValidator.validatePaymentTypeDetails': command(
    'POST /v1/savingsaccounts/{id}/transactions?command=deposit',
    async (c) => `/v1/savingsaccounts/${await activeSavings(c)}/transactions`,
    'deposit',
    txBase,
  ),
  'SavingsAccountTransactionDataValidator.validateHoldAndAssembleForm': command(
    'POST /v1/savingsaccounts/{id}/transactions?command=holdAmount',
    async (c) => `/v1/savingsaccounts/${await activeSavings(c)}/transactions`,
    'holdAmount',
    () => ({
      transactionDate: T(-1),
      transactionAmount: 10,
      reasonForBlock: 'Retención judicial sintética',
      ...DF,
      locale: 'en',
    }),
  ),
  'SavingsAccountTransactionDataValidator.validateClosing': command(
    'POST /v1/savingsaccounts/{id}?command=close',
    async (c) => `/v1/savingsaccounts/${await activeSavings(c)}`,
    'close',
    () => ({ closedOnDate: T(0), ...DF }),
  ),
  'SavingsAccountTransactionDataValidator.validatePostInterest': command(
    'POST /v1/savingsaccounts/{id}?command=postInterest',
    async (c) => `/v1/savingsaccounts/${await activeSavings(c)}`,
    'postInterest',
    () => ({ isPostInterestAsOn: true, transactionDate: T(-1), ...DF }),
  ),
  'SavingsAccountTransactionDataValidator.validateActivation': command(
    'POST /v1/savingsaccounts/{id}?command=activate',
    async (c) => `/v1/savingsaccounts/${await approvedSavings(c)}`,
    'activate',
    () => ({ activatedOnDate: T(0), ...DF }),
  ),
  'DepositAccountTransactionDataValidator.validate': command(
    'POST /v1/recurringdepositaccounts/{id}/transactions?command=deposit',
    async (c) => `/v1/recurringdepositaccounts/${await activeRd(c)}/transactions`,
    'deposit',
    txBase,
  ),
  'DepositAccountTransactionDataValidator.validateClosing': command(
    'POST /v1/fixeddepositaccounts/{id}?command=prematureClose',
    async (c) => `/v1/fixeddepositaccounts/${await activeFd(c)}`,
    'prematureClose',
    () => ({ closedOnDate: T(0), onAccountClosureId: 100, ...DF }),
  ),
  'DepositAccountTransactionDataValidator.validatePreMatureAmountCalculation': command(
    'POST /v1/fixeddepositaccounts/{id}?command=calculatePrematureAmount',
    async (c) => `/v1/fixeddepositaccounts/${await activeFd(c)}`,
    'calculatePrematureAmount',
    () => ({ closedOnDate: T(0), ...DF }),
  ),
  'DepositAccountTransactionDataValidator.validateActivation': command(
    'POST /v1/fixeddepositaccounts/{id}?command=activate',
    async (c) => `/v1/fixeddepositaccounts/${await pendingFd(c)}`,
    'activate',
    () => ({ activatedOnDate: T(0), ...DF }),
  ),
  'SavingsAccountChargeDataValidator.validateAdd': {
    label: 'POST /v1/savingsaccounts/{id}/charges',
    mode: 'create',
    base: (c) => ({ chargeId: c.w.charges.due, amount: 10, dueDate: T(-1), ...DF, locale: 'en' }),
    send: async (c, b) => c.h.post(`/v1/savingsaccounts/${await activeSavings(c)}/charges`, b),
  },
  'SavingsAccountChargeDataValidator.validateUpdate': update(
    'PUT /v1/savingsaccounts/{id}/charges/{chargeId}',
    async (c) => {
      const d = await dueCharge(c);
      return `/v1/savingsaccounts/${d.account}/charges/${d.charge}`;
    },
    { ...DF },
  ),
  'SavingsAccountChargeDataValidator.validatePayCharge': {
    label: 'POST /v1/savingsaccounts/{id}/charges/{chargeId}?command=paycharge',
    mode: 'create',
    base: () => ({ amount: 10, dueDate: T(-1), ...DF, locale: 'en' }),
    send: async (c, b) => {
      const d = await dueCharge(c);
      return c.h.post(`/v1/savingsaccounts/${d.account}/charges/${d.charge}`, b, { command: 'paycharge' });
    },
  },
  'SavingsAccountApplicationTransitionApiJsonValidator.validateApproval': command(
    'POST /v1/savingsaccounts/{id}?command=approve',
    async (c) => `/v1/savingsaccounts/${await pendingSavings(c)}`,
    'approve',
    () => ({ approvedOnDate: T(0), ...DF }),
  ),
  'SavingsAccountApplicationTransitionApiJsonValidator.validateRejection': command(
    'POST /v1/savingsaccounts/{id}?command=reject',
    async (c) => `/v1/savingsaccounts/${await pendingSavings(c)}`,
    'reject',
    () => ({ rejectedOnDate: T(0), ...DF }),
  ),
  'SavingsAccountApplicationTransitionApiJsonValidator.validateApplicantWithdrawal': command(
    'POST /v1/savingsaccounts/{id}?command=withdrawnByApplicant',
    async (c) => `/v1/savingsaccounts/${await pendingSavings(c)}`,
    'withdrawnByApplicant',
    () => ({ withdrawnOnDate: T(0), ...DF }),
  ),
};

/** Restricción del DataValidatorBuilder → mutación inválida y sufijo de código esperado. */
type Mutation = {
  label: string;
  apply: (b: Record<string, unknown>, p: string, mode: Mode, optional: boolean) => void;
  suffix: string | null;
};
const mutationFor = (constraint: string, p: string, strLike: boolean): Mutation | null => {
  const num = (re: RegExp) => Number(constraint.match(re)?.[1]);
  if (/^notNull\(\)/.test(constraint))
    return {
      label: 'ausente',
      suffix: 'cannot.be.blank',
      // Se envía el parámetro con valor nulo: así también se alcanzan las validaciones condicionadas a parameterExists.
      apply: (b, k) => (b[k] = null),
    };
  if (/^notBlank\(\)/.test(constraint))
    return { label: 'vacío', suffix: 'cannot.be.blank', apply: (b, k) => (b[k] = strLike ? '' : null) };
  if (/^notExceedingLengthOf\((\d+)\)/.test(constraint)) {
    const n = num(/\((\d+)\)/);
    return {
      label: `longitud ${n + 1}`,
      suffix: 'exceeds.max.length',
      apply: (b, k) => (b[k] = 'X'.repeat(n + 1)),
    };
  }
  if (/^inMinMaxRange\((-?\d+),\s*(-?\d+)\)/.test(constraint)) {
    const max = Number(constraint.match(/,\s*(-?\d+)\)/)![1]);
    return {
      label: `valor ${max + 1}`,
      suffix: 'is.not.within.expected.range',
      apply: (b, k) => (b[k] = max + 1),
    };
  }
  if (/^isOneOfTheseValues\(.*true/.test(constraint))
    return { label: 'valor no booleano', suffix: null, apply: (b, k) => (b[k] = 'quizá') };
  if (/^isOneOfTheseValues\(/.test(constraint))
    return {
      label: 'valor 9999 fuera de enumeración',
      suffix: 'is.not.one.of.expected.enumerations',
      apply: (b, k) => (b[k] = 9999),
    };
  if (/^(positiveAmount|integerGreaterThanZero|longGreaterThanZero)\(\)/.test(constraint))
    return { label: 'valor 0', suffix: 'not.greater.than.zero', apply: (b, k) => (b[k] = 0) };
  if (/^(zeroOrPositiveAmount|integerZeroOrGreater)\(\)/.test(constraint))
    return { label: 'valor -1', suffix: 'not.zero.or.greater', apply: (b, k) => (b[k] = -1) };
  if (/^validateForBooleanValue\(\)/.test(constraint))
    return { label: 'valor no booleano', suffix: null, apply: (b, k) => (b[k] = 'quizá') };
  void p;
  return null;
};

const paramOf = (r: Req) => r.title.match(/«([^»]+)»/)?.[1] ?? null;

const checkMutation = async (c: Ctx, op: OpDef, p: string, m: Mutation, optional: boolean) => {
  const body = structuredClone(await op.base(c)) as Record<string, any>;
  m.apply(op.nested ? body[op.nested][0] : body, p, op.mode, optional);
  const r = await op.send(c, body);
  const codes = errorCodes(r);
  const params = errorParams(r);
  if (r.status === 400 && codes.includes('error.msg.parameter.unsupported') && params.includes(p))
    return { ok: false, unsupported: true, line: `«${p}» ${m.label}: ${brief(r)}` };
  const hitParam = params.includes(p) || codes.some((x) => x.includes(`.${p}.`));
  const hitCode =
    m.suffix === null ? hitParam : codes.some((x) => x.includes(`.${p}.`) && x.endsWith(m.suffix!));
  const ok = r.status === 400 && hitCode;
  return {
    ok,
    unsupported: false,
    line: `«${p}» ${m.label}: ${brief(r)}${ok ? '' : hitParam ? ' (código distinto)' : ''}`,
  };
};

export const buildValCases = (reqs: Req[]): Case[] => {
  const cases: Case[] = [];
  const byMethodParam = new Map<string, Req[]>();
  for (const r of reqs) {
    if (!['VAL', 'FLD'].includes(r.type)) continue;
    const p = paramOf(r);
    if (!p) continue;
    if (r.type === 'VAL' && !r.title.startsWith('Validar «')) continue;
    if (r.type === 'VAL') {
      const key = `${r.component}|${p}`;
      byMethodParam.set(key, [...(byMethodParam.get(key) ?? []), r]);
    }
  }
  // VAL: un caso por requisito con todas sus restricciones mutables.
  for (const r of reqs) {
    if (r.type !== 'VAL' || !r.title.startsWith('Validar «')) continue;
    const p = paramOf(r)!;
    const op = OPS[r.component];
    const constraints = r.constraints ?? [];
    const optional = constraints.some((x) => x.startsWith('ignoreIfNull'));
    const strLike = constraints.some((x) => /notBlank|notExceedingLengthOf/.test(x));
    const muts = constraints
      .filter((x) => !(optional && x.startsWith('notNull')))
      .map((x) => mutationFor(x, p, strLike))
      .filter((m): m is Mutation => !!m);
    const base: Omit<Case, 'run' | 'notExecutable'> = {
      id: `TC-${r.id}`,
      family: 'Validación de datos de entrada',
      title: r.title,
      reqs: [r.id],
      actor: 'Usuario back-office autenticado (rol con permisos sobre ahorro y depósitos)',
      precondition: op ? `Datos de referencia válidos para ${op.label}` : 'Operación de origen identificada',
      data:
        muts.map((m) => `«${p}» ${m.label}`).join('; ') ||
        constraints.join(', ') ||
        'Restricción condicional',
      action: op
        ? `${op.label} con la mutación inválida (el resto de la petición es válida)`
        : `Invocar ${r.component}`,
      expected: muts.length
        ? `HTTP 400 y error de validación «${p}» con sufijo ${muts.map((m) => m.suffix ?? 'booleano').join(' / ')}`
        : 'Rechazo de la petición',
    };
    if (
      /\.getValue\(\)|SavingProductAccountingParams/.test(p) ||
      r.component.startsWith('SavingsProductAccountingDataValidator')
    ) {
      cases.push({
        ...base,
        notExecutable:
          'Requiere reglas contables cash/accrual con cuentas del plan contable (DOM-F07, fuera del alcance de DOM-F04); no se crean cuentas contables en ninguno de los dos entornos.',
      });
      continue;
    }
    if (!op) {
      cases.push({
        ...base,
        notExecutable: `Sin operación HTTP de referencia automatizable para ${r.component} (validación interna o de un flujo no expuesto por la API de DOM-F04).`,
      });
      continue;
    }
    if (!muts.length) {
      cases.push({
        ...base,
        notExecutable: `La restricción (${constraints.join(', ') || 'condición compuesta'}) no admite una mutación genérica; se cubre, cuando procede, en los casos de regla de negocio.`,
      });
      continue;
    }
    cases.push({
      ...base,
      run: async (c): Promise<Outcome> => {
        const lines: string[] = [];
        let ok = true;
        let unsupported = false;
        for (const m of muts) {
          const res = await checkMutation(c, op, p, m, optional);
          ok &&= res.ok;
          unsupported ||= res.unsupported;
          lines.push(res.line);
        }
        if (unsupported)
          return {
            verdict: 'NOT_EXECUTABLE',
            observed: `El parámetro no es admitido por la operación de referencia (${lines.join(' · ')}); la validación pertenece a otro flujo.`,
          };
        return ok ? pass(lines.join(' · ')) : fail(lines.join(' · '));
      },
    });
  }
  // FLD: el campo se verifica con los casos VAL del mismo validador y parámetro.
  for (const r of reqs) {
    if (r.type !== 'FLD') continue;
    const p = paramOf(r);
    const cls = r.component.split('.')[0];
    const linked = p
      ? [...byMethodParam.entries()]
          .filter(([k]) => k.startsWith(cls + '.') && k.endsWith('|' + p))
          .flatMap(([, v]) => v)
      : [];
    for (const v of linked) {
      const tc = cases.find((x) => x.id === `TC-${v.id}`);
      if (tc && !tc.reqs.includes(r.id)) tc.reqs.push(r.id);
    }
    if (!linked.length)
      cases.push({
        id: `TC-${r.id}`,
        family: 'Validación de datos de entrada',
        title: r.title,
        reqs: [r.id],
        actor: 'Usuario back-office autenticado',
        precondition: '—',
        data: p ?? '—',
        action: `Campo ${p} de ${cls}`,
        expected: 'Validación del campo',
        notExecutable: `No hay requisito VAL atómico para «${p}» en ${cls} que permita construir la mutación.`,
      });
  }
  return cases;
};

export { chart };
