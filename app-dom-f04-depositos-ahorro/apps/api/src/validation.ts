/**
 * Motor de validación DOM-F04: ejecuta, con Zod, las restricciones DataValidatorBuilder heredadas del AS-IS
 * (requisitos VAL de APP-009 sincronizados en validation-rules.json) y la comprobación de parámetros admitidos
 * (supported-params.json, extraído de checkForUnsupportedParameters).
 */
import { z } from 'zod';
import {
  VALIDATION_RULES,
  SUPPORTED_PARAMS,
  compounding,
  posting,
  calcType,
  periodFrequency,
  onClosure,
  preClosurePenalOn,
  type ApiParamError,
} from '@f04/shared';
import { unsupportedParam, validationErrors } from './errors';

const ENUMS: Record<string, unknown[]> = {
  'SavingsPeriodFrequencyType.integerValues()': periodFrequency.ids,
  'SavingsCompoundingInterestPeriodType.integerValues()': compounding.ids,
  'SavingsPostingInterestPeriodType.integerValues()': [1, ...posting.ids, 8, 9, 10, 11],
  'SavingsInterestCalculationType.integerValues()': calcType.ids,
  'SavingsInterestCalculationDaysInYearType.integerValues()': [360, 365],
  'DepositAccountOnClosureType.integerValues()': onClosure.ids,
  'PreClosurePenalInterestOnType.integerValues()': preClosurePenalOn.ids,
  'PeriodFrequencyType.integerValues()': [0, 1, 2, 3, 4, 5],
  'true, false': [true, false],
  '360, 365': [360, 365],
};

const num = (v: unknown): number | null => {
  if (v === null || v === undefined || v === '') return null;
  const n = typeof v === 'number' ? v : Number(String(v).replace(/,/g, ''));
  return Number.isFinite(n) ? n : NaN;
};

type Check = (v: unknown, all: Record<string, unknown>) => string | null | 'STOP';

const CHECKS: { re: RegExp; make: (m: RegExpMatchArray) => Check }[] = [
  { re: /^ignoreIfNull\(\)/, make: () => (v) => (v === null || v === undefined ? 'STOP' : null) },
  { re: /^notNull\(\)/, make: () => (v) => (v === null || v === undefined ? 'cannot.be.blank' : null) },
  {
    re: /^notBlank\(\)/,
    make: () => (v) => (v === null || v === undefined || String(v).trim() === '' ? 'cannot.be.blank' : null),
  },
  {
    re: /^notExceedingLengthOf\((\d+)\)/,
    make: (m) => (v) => (v != null && String(v).length > Number(m[1]) ? 'exceeds.max.length' : null),
  },
  {
    re: /^inMinMaxRange\((-?\d+),\s*(-?\d+)\)/,
    make: (m) => (v) => {
      const n = num(v);
      return n !== null && (Number.isNaN(n) || n < Number(m[1]) || n > Number(m[2]))
        ? 'is.not.within.expected.range'
        : null;
    },
  },
  {
    re: /^isOneOfTheseValues\((.*)\)$/,
    make: (m) => {
      const allowed = ENUMS[m[1]];
      if (!allowed) return () => null;
      return (v) => {
        if (v === null || v === undefined) return null;
        const val =
          typeof allowed[0] === 'boolean'
            ? v === true || v === 'true'
              ? true
              : v === false || v === 'false'
                ? false
                : v
            : num(v);
        return allowed.includes(val as never) ? null : 'is.not.one.of.expected.enumerations';
      };
    },
  },
  {
    re: /^(positiveAmount|integerGreaterThanZero|longGreaterThanZero)\(\)/,
    make: () => (v) => {
      const n = num(v);
      return n !== null && (Number.isNaN(n) || n <= 0) ? 'not.greater.than.zero' : null;
    },
  },
  {
    re: /^(zeroOrPositiveAmount|integerZeroOrGreater)\(\)/,
    make: () => (v) => {
      const n = num(v);
      return n !== null && (Number.isNaN(n) || n < 0) ? 'not.zero.or.greater' : null;
    },
  },
  {
    re: /^validateForBooleanValue\(\)/,
    make: () => (v) =>
      v === null || v === undefined || typeof v === 'boolean' || v === 'true' || v === 'false'
        ? null
        : 'is.not.one.of.expected.enumerations',
  },
  {
    re: /^jsonArrayNotEmpty\(\)/,
    make: () => (v) => (Array.isArray(v) && v.length === 0 ? 'cannot.be.empty' : null),
  },
  {
    re: /^notLessThanMin\(BigDecimal\.valueOf\((-?\d+)\)\)/,
    make: (m) => (v) => {
      const n = num(v);
      return n !== null && n < Number(m[1]) ? 'is.less.than.min' : null;
    },
  },
];

type FieldRule = { id: string; param: string; checks: Check[] };
const compiled = new Map<string, FieldRule[]>();
const compile = (key: string): FieldRule[] => {
  if (!compiled.has(key)) {
    const out: FieldRule[] = [];
    for (const r of VALIDATION_RULES[key] ?? []) {
      if (!r.param || /[().]/.test(r.param)) continue;
      const checks = r.constraints
        .map((c) => CHECKS.find((x) => x.re.test(c))?.make(c.match(CHECKS.find((x) => x.re.test(c))!.re)!))
        .filter((c): c is Check => !!c);
      if (checks.length) out.push({ id: r.id, param: r.param, checks });
    }
    compiled.set(key, out);
  }
  return compiled.get(key)!;
};

/** Esquema Zod de un método validador AS-IS: las restricciones se aplican a los parámetros presentes o declarados obligatorios. */
export function validatorSchema(resource: string, keys: string[], required: string[] = []) {
  return z.record(z.string(), z.unknown()).superRefine((data, ctx) => {
    const seen = new Set<string>();
    for (const key of keys)
      for (const rule of compile(key)) {
        if (!(rule.param in data) && !required.includes(rule.param)) continue;
        const v = data[rule.param];
        for (const check of rule.checks) {
          const res = check(v, data);
          if (res === 'STOP') break;
          if (res) {
            const code = `validation.msg.${resource}.${rule.param}.${res}`;
            if (!seen.has(code)) {
              seen.add(code);
              ctx.addIssue({
                code: 'custom',
                path: [rule.param],
                message: `The parameter \`${rule.param}\` ${res.replaceAll('.', ' ')}.`,
                params: { code, requirementId: rule.id },
              });
            }
            break;
          }
        }
      }
  });
}

export type ValidateOptions = {
  resource: string;
  /** Métodos validadores AS-IS (Clase.método) cuyas restricciones aplican. */
  validators: string[];
  /** Método cuyo conjunto de parámetros admitidos se aplica; por defecto el primero de `validators`. */
  supported?: string | string[] | null;
  required?: string[];
  nested?: Record<string, ValidateOptions>;
  extraSupported?: string[];
};

export function validate(data: Record<string, unknown>, o: ValidateOptions): void {
  const sup = o.supported === null ? null : [o.supported ?? o.validators[0]].flat();
  if (sup) {
    const allowed = new Set([...sup.flatMap((k) => SUPPORTED_PARAMS[k] ?? []), ...(o.extraSupported ?? [])]);
    if (allowed.size) {
      const bad = Object.keys(data).filter((k) => !allowed.has(k));
      if (bad.length) throw unsupportedParam(bad);
    }
  }
  const errors: ApiParamError[] = [];
  const res = validatorSchema(o.resource, o.validators, o.required).safeParse(data);
  if (!res.success)
    for (const i of res.error.issues) {
      const params = (i as { params?: { code: string; requirementId: string } }).params;
      errors.push({
        parameterName: String(i.path[0]),
        userMessageGlobalisationCode: params?.code ?? 'validation.msg.invalid',
        defaultUserMessage: i.message,
        requirementId: params?.requirementId,
      });
    }
  for (const [field, nested] of Object.entries(o.nested ?? {})) {
    const arr = data[field];
    if (!Array.isArray(arr)) continue;
    for (const item of arr) {
      try {
        validate((item ?? {}) as Record<string, unknown>, nested);
      } catch (e) {
        errors.push(...((e as { errors?: ApiParamError[] }).errors ?? []));
      }
    }
  }
  if (errors.length) throw validationErrors(errors);
}
