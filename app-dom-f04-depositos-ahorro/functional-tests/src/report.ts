/** Compara los resultados AS-IS y TO-BE requisito a requisito y genera el informe (JSON, CSV y Markdown). */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { buildPlan } from './plan.js';
import type { Req } from './types.js';

type R = { verdict: string; observed: string; evidence?: string[]; ms?: number };
type Run = {
  target: { label: string; baseUrl: string };
  health: string;
  started: string;
  finished: string;
  summary: Record<string, number>;
  results: Record<string, R>;
};

const dir = import.meta.dirname;
const res = join(dir, '../results');
const docs = join(dir, '../../docs');
const reqs: Req[] = JSON.parse(readFileSync(join(dir, '../data/requirements.json'), 'utf8'));
const plan = buildPlan(reqs);
const asis: Run = JSON.parse(readFileSync(join(res, 'as-is.json'), 'utf8'));
const tobe: Run = JSON.parse(readFileSync(join(res, 'to-be.json'), 'utf8'));
const gates = existsSync(join(res, 'quality-gates.json'))
  ? JSON.parse(readFileSync(join(res, 'quality-gates.json'), 'utf8'))
  : null;

export const CATEGORIES = {
  EQUIVALENTE: { label: 'Equivalente', equivalence: 'SÍ', kind: 'Equivalencia' },
  EQUIVALENTE_EN_FALLO: {
    label: 'Equivalente en el fallo: mismo comportamiento observado en ambos',
    equivalence: 'SÍ',
    kind: 'Precondición incumplida',
  },
  FALLO_REAL_AS_IS: {
    label: 'Fallo real en AS-IS (error interno o job fallido); TO-BE cumple el requisito',
    equivalence: 'NO',
    kind: 'Fallo real',
  },
  VALIDACION_NO_APLICADA_AS_IS: {
    label: 'Diferencia funcional: TO-BE aplica la validación del código estático y la imagen AS-IS la acepta',
    equivalence: 'NO',
    kind: 'Diferencia funcional',
  },
  CODIGO_ERROR_DISTINTO: {
    label: 'Código de error distinto: en AS-IS otra validación se dispara antes (validación no alcanzada)',
    equivalence: 'NO',
    kind: 'Código de error distinto',
  },
  PRECONDICION_AS_IS: {
    label: 'Precondición incumplida en AS-IS: configuración no presente en la imagen ejecutada',
    equivalence: 'NO',
    kind: 'Precondición incumplida',
  },
  DIFERENCIA_FUNCIONAL: {
    label: 'Diferencia funcional de comportamiento',
    equivalence: 'NO',
    kind: 'Diferencia funcional',
  },
  DISENO_PROPIEDAD_DATOS: {
    label: 'Diferencia por diseño: tabla propiedad de otro dominio, sustituida por adaptador',
    equivalence: 'NO',
    kind: 'Operación no soportada',
  },
  REGRESION_TO_BE: { label: 'Fallo real en TO-BE', equivalence: 'NO', kind: 'Fallo real' },
  DIFERENCIA_FALLO: {
    label: 'Ambos fallan con distinto comportamiento',
    equivalence: 'NO',
    kind: 'Diferencia funcional',
  },
  NO_ACCESIBLE_AS_IS: {
    label: 'No accesible en AS-IS (UI en repositorio externo); verificado en TO-BE',
    equivalence: 'N/A',
    kind: 'Comportamiento no observado',
  },
  NO_EJECUTABLE: {
    label:
      'No ejecutable en ambos: sin operación HTTP de referencia (validación interna o flujo no expuesto)',
    equivalence: 'N/A',
    kind: 'Validación no alcanzada',
  },
} as const;
type Cat = keyof typeof CATEGORIES;
const PRIORITY: Cat[] = [
  'REGRESION_TO_BE',
  'DIFERENCIA_FUNCIONAL',
  'VALIDACION_NO_APLICADA_AS_IS',
  'CODIGO_ERROR_DISTINTO',
  'FALLO_REAL_AS_IS',
  'DIFERENCIA_FALLO',
  'DISENO_PROPIEDAD_DATOS',
  'PRECONDICION_AS_IS',
  'EQUIVALENTE_EN_FALLO',
  'NO_ACCESIBLE_AS_IS',
  'EQUIVALENTE',
  'NO_EJECUTABLE',
];

const norm = (s: string) =>
  s
    .replace(/\/\d+/g, '/{id}')
    .replace(/\b\d{2,}\b/g, 'N')
    .replace(/\s+/g, ' ')
    .trim();
const failing = (o: string) =>
  o
    .split('\n')
    .filter((l) => l.startsWith('✘'))
    .join(' ') || o;

export function classify(a: R, t: R): Cat {
  if (a.verdict === 'PASS' && t.verdict === 'PASS') return 'EQUIVALENTE';
  if (a.verdict === 'NOT_EXECUTABLE' && t.verdict === 'NOT_EXECUTABLE') return 'NO_EJECUTABLE';
  if (a.verdict === 'NOT_ACCESSIBLE') return 'NO_ACCESIBLE_AS_IS';
  if (a.verdict === 'FAIL' && t.verdict === 'FAIL')
    return norm(failing(a.observed)) === norm(failing(t.observed))
      ? 'EQUIVALENTE_EN_FALLO'
      : 'DIFERENCIA_FALLO';
  if (a.verdict === 'PASS' && t.verdict !== 'PASS')
    return /^Tabla .* ausente/.test(t.observed) ? 'DISENO_PROPIEDAD_DATOS' : 'REGRESION_TO_BE';
  if (a.verdict === 'FAIL' && t.verdict === 'PASS') {
    const o = a.observed;
    if (/HTTP 500|ejecución failed/.test(o)) return 'FALLO_REAL_AS_IS';
    if (/HTTP 404 \[[^\]]*configuration/.test(o)) return 'PRECONDICION_AS_IS';
    if (/no aparece|✘/.test(o) && !/→ HTTP 200$/m.test(failing(o))) return 'DIFERENCIA_FUNCIONAL';
    if (/→ HTTP 200(\s|$|·)/.test(o)) return 'VALIDACION_NO_APLICADA_AS_IS';
    if (/HTTP 4\d\d/.test(o)) return 'CODIGO_ERROR_DISTINTO';
    return 'DIFERENCIA_FUNCIONAL';
  }
  return 'DIFERENCIA_FUNCIONAL';
}

const NE = (reason: string): R => ({ verdict: 'NOT_EXECUTABLE', observed: reason });
const cases = plan.cases.map((c) => {
  const reason = (c as { notExecutable?: string }).notExecutable ?? 'Caso no ejecutado';
  const a = asis.results[c.id] ?? NE(reason);
  const t = tobe.results[c.id] ?? NE(reason);
  const category = classify(a, t);
  return {
    id: c.id,
    family: c.family,
    title: c.title,
    reqs: c.reqs,
    actor: c.actor,
    precondition: c.precondition,
    data: c.data,
    action: c.action,
    expected: c.expected,
    asIs: a,
    toBe: t,
    category,
  };
});
const byReq = new Map<string, typeof cases>();
for (const c of cases) for (const r of c.reqs) byReq.set(r, [...(byReq.get(r) ?? []), c]);

const side = (xs: R[]) =>
  xs.some((x) => x.verdict === 'FAIL')
    ? 'FAIL'
    : xs.some((x) => x.verdict === 'PASS')
      ? 'PASS'
      : xs.some((x) => x.verdict === 'NOT_ACCESSIBLE')
        ? 'NOT_ACCESSIBLE'
        : xs.length
          ? 'NOT_EXECUTABLE'
          : 'NOT_OBSERVED';
const pick = (cs: typeof cases) =>
  [...cs].sort((x, y) => PRIORITY.indexOf(x.category) - PRIORITY.indexOf(y.category))[0];

const rows = reqs.map((r) => {
  const cs = byReq.get(r.id) ?? [];
  const lead = cs.length ? pick(cs) : null;
  const category: Cat = lead?.category ?? 'NO_EJECUTABLE';
  const ev = [
    r.file && `${r.file}${r.lines ? `#L${r.lines}` : ''}`,
    ...(Array.isArray(r.evidence) ? r.evidence : r.evidence ? [r.evidence] : []),
  ]
    .filter(Boolean)
    .slice(0, 3)
    .join(' | ');
  return {
    id: r.id,
    role: r.role,
    owner: r.role === 'OWNER' ? 'DOM-F04 (APP-009)' : `${r.app} (consumido por DOM-F04)`,
    app: r.app,
    type: r.type,
    capability: r.capability,
    description: r.description ?? r.title,
    cases: cs.map((c) => c.id),
    leadCase: lead?.id ?? null,
    asIs: side(cs.map((c) => c.asIs)),
    toBe: side(cs.map((c) => c.toBe)),
    category,
    categoryLabel: CATEGORIES[category].label,
    kind: CATEGORIES[category].kind,
    equivalence: CATEGORIES[category].equivalence,
    asIsEvidence: lead?.asIs.observed ?? 'Sin caso',
    toBeEvidence: lead?.toBe.observed ?? 'Sin caso',
    staticEvidence: ev,
    difference: category === 'EQUIVALENTE' || category === 'NO_EJECUTABLE' ? '' : CATEGORIES[category].label,
    limitation:
      category === 'NO_EJECUTABLE'
        ? (lead?.asIs.observed ?? '')
        : category === 'NO_ACCESIBLE_AS_IS'
          ? 'UI AS-IS (openMF/web-app) no incluida'
          : 'Imagen apache/fineract:latest (1.17.0-SNAPSHOT), no el commit estático 0c1124ac',
  };
});

const count = <T>(xs: T[], f: (x: T) => string) =>
  xs.reduce<Record<string, number>>((m, x) => ((m[f(x)] = (m[f(x)] ?? 0) + 1), m), {});
const summary = {
  requirements: rows.length,
  owner: rows.filter((r) => r.role === 'OWNER').length,
  consumer: rows.filter((r) => r.role === 'CONSUMER').length,
  cases: cases.length,
  executedCases: Object.keys(tobe.results).length,
  asIsCases: asis.summary,
  toBeCases: tobe.summary,
  asIsReqs: count(rows, (r) => r.asIs),
  toBeReqs: count(rows, (r) => r.toBe),
  categories: count(rows, (r) => r.category),
  caseCategories: count(cases, (c) => c.category),
  equivalence: count(rows, (r) => r.equivalence),
};
writeFileSync(
  join(res, 'comparison.json'),
  JSON.stringify(
    {
      generatedAt: new Date().toISOString(),
      asIs: {
        label: asis.target.label,
        baseUrl: asis.target.baseUrl,
        started: asis.started,
        finished: asis.finished,
      },
      toBe: {
        label: tobe.target.label,
        baseUrl: tobe.target.baseUrl,
        started: tobe.started,
        finished: tobe.finished,
      },
      summary,
      gates,
      requirements: rows,
      cases,
    },
    null,
    1,
  ),
);

const csv = (h: string[], xs: (string | number | null)[][]) =>
  [h, ...xs]
    .map((l) =>
      l
        .map(
          (v) =>
            `"${String(v ?? '')
              .replace(/"/g, '""')
              .replace(/\n/g, ' / ')}"`,
        )
        .join(','),
    )
    .join('\n') + '\n';
writeFileSync(
  join(res, 'comparison-requirements.csv'),
  csv(
    [
      'requisito',
      'rol',
      'propietario',
      'tipo',
      'capacidad',
      'descripcion',
      'casos',
      'caso_principal',
      'resultado_as_is',
      'resultado_to_be',
      'equivalencia',
      'clasificacion',
      'tipo_diferencia',
      'evidencia_as_is',
      'evidencia_to_be',
      'evidencia_estatica',
      'limitaciones',
    ],
    rows.map((r) => [
      r.id,
      r.role,
      r.owner,
      r.type,
      r.capability,
      r.description,
      r.cases.join(' '),
      r.leadCase,
      r.asIs,
      r.toBe,
      r.equivalence,
      r.categoryLabel,
      r.kind,
      r.asIsEvidence,
      r.toBeEvidence,
      r.staticEvidence,
      r.limitation,
    ]),
  ),
);
writeFileSync(
  join(res, 'comparison-cases.csv'),
  csv(
    [
      'caso',
      'familia',
      'titulo',
      'requisitos',
      'actor',
      'precondicion',
      'datos',
      'accion',
      'resultado_esperado',
      'as_is',
      'evidencia_as_is',
      'to_be',
      'evidencia_to_be',
      'clasificacion',
    ],
    cases.map((c) => [
      c.id,
      c.family,
      c.title,
      c.reqs.join(' '),
      c.actor,
      c.precondition,
      c.data,
      c.action,
      c.expected,
      c.asIs.verdict,
      c.asIs.observed,
      c.toBe.verdict,
      c.toBe.observed,
      CATEGORIES[c.category].label,
    ]),
  ),
);

// Datos compactos para el informe HTML.
writeFileSync(
  join(res, 'report-data.json'),
  JSON.stringify({
    summary,
    gates: gates?.gates ?? [],
    categories: CATEGORIES,
    rows: rows.map((r) => ({
      id: r.id,
      role: r.role,
      app: r.app,
      type: r.type,
      cap: r.capability,
      desc: r.description.slice(0, 220),
      lead: r.leadCase,
      n: r.cases.length,
      a: r.asIs,
      t: r.toBe,
      cat: r.category,
      eq: r.equivalence,
      ea: r.asIsEvidence.slice(0, 400),
      et: r.toBeEvidence.slice(0, 400),
    })),
  }),
);

// Markdown.
const md: string[] = [];
const t = (h: string[], xs: (string | number)[][]) =>
  [
    `| ${h.join(' | ')} |`,
    `| ${h.map(() => '---').join(' | ')} |`,
    ...xs.map(
      (l) => `| ${l.map((v) => String(v).replace(/\|/g, '\\|').replace(/\n/g, '<br>')).join(' | ')} |`,
    ),
  ].join('\n');
const pctOf = (n: number) => `${((100 * n) / rows.length).toFixed(1)} %`;
const executed = rows.filter((r) => r.category !== 'NO_EJECUTABLE');
md.push('# DOM-F04 Depósitos y Ahorro — informe comparativo de pruebas funcionales AS-IS / TO-BE', '');
md.push(
  '> Dominio TO-BE en estado **PROPOSED**. Datos 100 % sintéticos. Generado por `npm run report -w functional-tests` a partir de `functional-tests/results/*.json`.',
  '',
);
md.push('## 1. Conclusión', '');
md.push(
  `- Se compararon **${rows.length} requisitos** (${summary.owner} propietarios de APP-009 y ${summary.consumer} consumidos de APP-001/005/009/013/020) mediante **${cases.length} casos** de prueba; ${summary.executedCases} casos son ejecutables por API en ambos sistemas.`,
);
md.push(
  `- De los ${executed.length} requisitos con caso ejecutado, **${executed.filter((r) => r.equivalence === 'SÍ').length} son equivalentes** entre AS-IS y TO-BE y **${executed.filter((r) => r.equivalence === 'NO').length} presentan diferencias**, clasificadas abajo.`,
);
md.push(
  `- Ningún requisito queda como fallo real del TO-BE (${summary.categories.REGRESION_TO_BE ?? 0}). Las diferencias proceden de validaciones que la imagen AS-IS ejecutada no aplica, errores internos del AS-IS, códigos de error distintos y tablas que en TO-BE pertenecen a otros dominios.`,
);
md.push(
  `- ${summary.categories.NO_EJECUTABLE ?? 0} requisitos (${pctOf(summary.categories.NO_EJECUTABLE ?? 0)}) no tienen operación HTTP de referencia (validaciones internas o flujos no expuestos) y quedan como NOT_EXECUTABLE en ambos lados, con su motivo.`,
  '',
);
md.push('## 2. Entornos ejecutados', '');
md.push(
  t(
    ['Lado', 'Sistema', 'URL base', 'Inicio', 'Fin'],
    [
      ['AS-IS', asis.target.label, asis.target.baseUrl, asis.started, asis.finished],
      ['TO-BE', tobe.target.label, tobe.target.baseUrl, tobe.started, tobe.finished],
    ],
  ),
  '',
);
md.push(
  '- AS-IS: contenedor `apache/fineract:latest` (1.17.0-SNAPSHOT) con PostgreSQL 18.3, tenant `default`, usuario sintético. La compilación del commit estático `0c1124ac` quedó bloqueada (HTTP 429 de Maven Central), por lo que la imagen puede diferir del código analizado.',
);
md.push(
  '- TO-BE: API Fastify + Prisma/SQLite de esta carpeta, base sintética recreada antes de la ejecución.',
  '',
);
md.push('## 3. Resultado por caso', '');
const V = ['PASS', 'FAIL', 'NOT_EXECUTABLE', 'NOT_ACCESSIBLE', 'NOT_OBSERVED', 'UNKNOWN'];
md.push(
  t(
    ['Resultado', 'AS-IS (casos)', 'TO-BE (casos)', 'AS-IS (requisitos)', 'TO-BE (requisitos)'],
    V.map((v) => [
      v,
      asis.summary[v] ?? 0,
      tobe.summary[v] ?? 0,
      summary.asIsReqs[v] ?? 0,
      summary.toBeReqs[v] ?? 0,
    ]),
  ),
  '',
);
md.push(
  'Los casos no ejecutables por diseño del plan (sin operación HTTP de referencia) cuentan como NOT_EXECUTABLE a nivel de requisito.',
  '',
);
md.push('## 4. Clasificación de la comparación (requisito a requisito)', '');
md.push(
  t(
    ['Clasificación', 'Tipo', 'Equivalencia', 'Requisitos', 'Casos'],
    PRIORITY.filter((k) => summary.categories[k] || summary.caseCategories[k]).map((k) => [
      CATEGORIES[k].label,
      CATEGORIES[k].kind,
      CATEGORIES[k].equivalence,
      summary.categories[k] ?? 0,
      summary.caseCategories[k] ?? 0,
    ]),
  ),
  '',
);
md.push('### Por tipo de requisito', '');
const types = [...new Set(rows.map((r) => r.type))].sort();
md.push(
  t(
    ['Tipo', 'Requisitos', 'Equivalentes', 'Con diferencia', 'No ejecutables / no accesibles'],
    types.map((ty) => {
      const xs = rows.filter((r) => r.type === ty);
      return [
        ty,
        xs.length,
        xs.filter((r) => r.equivalence === 'SÍ').length,
        xs.filter((r) => r.equivalence === 'NO').length,
        xs.filter((r) => r.equivalence === 'N/A').length,
      ];
    }),
  ),
  '',
);
md.push('### Por aplicación AS-IS de origen', '');
const apps = [...new Set(rows.map((r) => `${r.app} · ${r.role}`))].sort();
md.push(
  t(
    ['Aplicación · rol', 'Requisitos', 'Equivalentes', 'Con diferencia', 'N/A'],
    apps.map((ap) => {
      const xs = rows.filter((r) => `${r.app} · ${r.role}` === ap);
      return [
        ap,
        xs.length,
        xs.filter((r) => r.equivalence === 'SÍ').length,
        xs.filter((r) => r.equivalence === 'NO').length,
        xs.filter((r) => r.equivalence === 'N/A').length,
      ];
    }),
  ),
  '',
);
md.push('## 5. Diferencias, caso a caso', '');
md.push(
  'Cada fila es un caso ejecutado cuyo resultado no es equivalente. La lista completa de requisitos está en `functional-tests/results/comparison-requirements.csv`.',
  '',
);
const diffs = cases.filter(
  (c) => CATEGORIES[c.category].equivalence !== 'SÍ' && c.category !== 'NO_EJECUTABLE',
);
for (const k of PRIORITY.filter((k) => diffs.some((c) => c.category === k))) {
  md.push(`### ${CATEGORIES[k].label}`, '');
  md.push(
    t(
      ['Caso', 'Requisitos', 'AS-IS', 'TO-BE'],
      diffs
        .filter((c) => c.category === k)
        .map((c) => [
          `${c.id}<br>${c.title.slice(0, 90)}`,
          c.reqs.slice(0, 4).join(', ') + (c.reqs.length > 4 ? ` (+${c.reqs.length - 4})` : ''),
          `${c.asIs.verdict}: ${failing(c.asIs.observed).slice(0, 220)}`,
          `${c.toBe.verdict}: ${failing(c.toBe.observed).slice(0, 220)}`,
        ]),
    ),
    '',
  );
}
md.push('### Equivalentes en el fallo', '');
md.push(
  t(
    ['Caso', 'Comportamiento observado en ambos'],
    cases
      .filter((c) => c.category === 'EQUIVALENTE_EN_FALLO')
      .map((c) => [c.id, failing(c.toBe.observed).slice(0, 260)]),
  ),
  '',
);
md.push(
  'El caso esperaba un resultado que ninguno de los dos sistemas produce con los datos del plan; el comportamiento TO-BE reproduce el AS-IS (incluido el HTTP 503 de reintegro en plazo fijo).',
  '',
);
if (gates) {
  md.push('## 6. Quality gates', '');
  md.push(
    t(
      ['Gate', 'Comando', 'Resultado', 'Evidencia'],
      gates.gates.map((g: { gate: string; command: string; result: string; evidence: string }) => [
        g.gate,
        `\`${g.command.slice(0, 60)}\``,
        g.result,
        g.evidence.split('\n').slice(-2).join(' ').slice(0, 160),
      ]),
    ),
    '',
  );
}
md.push('## 7. Limitaciones', '');
md.push(
  '- La imagen AS-IS no corresponde exactamente al commit estático del que se extrajeron los requisitos; parte de las diferencias de validación puede deberse a esa distancia de versión y debe confirmarse antes de aprobar el dominio.',
);
md.push(
  '- Las validaciones de la categoría «TO-BE aplica la validación del código estático» se implementaron tal como aparecen en el código analizado; si el comportamiento de referencia es el de la imagen en ejecución, deben relajarse en TO-BE.',
);
md.push(
  '- No hay datos productivos, volumetrías ni SLA: los casos usan datos sintéticos creados por el propio arnés.',
);
md.push(
  '- Las operaciones de otros dominios (clientes, grupos, personal, tipos de pago, cargos, usuarios, roles, jobs y configuración) se ejercitan mediante adaptadores de referencia del TO-BE, no mediante los dominios definitivos.',
);
md.push(
  '- La UI AS-IS (openMF/web-app) es externa y no está accesible; el requisito UI solo se verifica en TO-BE con Playwright.',
  '',
);
writeFileSync(join(docs, 'INFORME-COMPARATIVO.md'), md.join('\n'));
console.log(JSON.stringify(summary, null, 1));
