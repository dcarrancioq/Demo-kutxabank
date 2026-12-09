import { LoanProductInput, labelOf, periodsPerYear, simulateSchedule, type EnumOption } from '@f08/shared';
import { useMemo, useState } from 'react';
import { Bar, CartesianGrid, ComposedChart, Legend, Line, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartBox, axis, grid, tooltip } from '../components/charts';
import { Crud } from '../components/Crud';
import type { FieldDef, Opt } from '../components/Form';
import { useToast } from '../components/toast';
import {
  Badge,
  Button,
  Card,
  Field,
  Kpi,
  Loading,
  PageHeader,
  StatusBadge,
  Tabs,
  cx,
} from '../components/ui';
import { api } from '../lib/api';
import { date, money, num, pct } from '../lib/format';
import { useApi } from '../lib/useApi';

type Named = { id: number; name: string };
type Charge = Named & {
  amount: number;
  chargeTimeType: number;
  chargeCalculationType: number;
  penalty: boolean;
};
type Loan = {
  id: number;
  name: string;
  shortName: string;
  externalId: string | null;
  description: string | null;
  status: 'ACTIVE' | 'SCHEDULED' | 'CLOSED';
  currencyCode: string;
  principal: number;
  minPrincipal: number | null;
  maxPrincipal: number | null;
  numberOfRepayments: number;
  minNumberOfRepayments: number | null;
  maxNumberOfRepayments: number | null;
  repaymentEvery: number;
  repaymentFrequencyType: number;
  interestRatePerPeriod: number | null;
  minInterestRatePerPeriod: number | null;
  maxInterestRatePerPeriod: number | null;
  interestRateFrequencyType: number | null;
  isLinkedToFloatingInterestRates: boolean;
  defaultDifferentialLendingRate: number | null;
  minDifferentialLendingRate: number | null;
  maxDifferentialLendingRate: number | null;
  amortizationType: number;
  interestType: number;
  accountingRule: number;
  startDate: string | null;
  closeDate: string | null;
  fund: Named | null;
  floatingRate: Named | null;
  charges: Charge[];
} & Record<string, unknown>;
type Template = Record<string, EnumOption[]> & {
  transactionProcessingStrategyOptions: string[];
  fundOptions: Named[];
  floatingRateOptions: Named[];
  chargeOptions: Named[];
};
type FloatingRate = Named & {
  isBaseLendingRate: boolean;
  periods: { fromDate: string; interestRate: number }[];
};

const o = (xs: { id: number; label?: string; name?: string }[]): Opt[] =>
  xs.map((x) => ({ id: x.id, label: x.label ?? x.name ?? String(x.id) }));
const floating = (v: Record<string, unknown>) => Boolean(v.isLinkedToFloatingInterestRates);

export function loanFields(t: Template): FieldDef[] {
  const S1 = 'Identificación y vigencia';
  const S2 = 'Moneda';
  const S3 = 'Principal y plazos';
  const S4 = 'Intereses';
  const S5 = 'Carencia, tolerancia y contabilidad';
  const fix = (v: Record<string, unknown>) => floating(v);
  const flo = (v: Record<string, unknown>) => !floating(v);
  return [
    { name: 'name', label: 'Nombre', kind: 'text', section: S1, span: 2 },
    {
      name: 'shortName',
      label: 'Nombre corto',
      kind: 'text',
      section: S1,
      help: 'Máx. 8 caracteres; usado en la numeración de cuentas',
    },
    { name: 'externalId', label: 'Identificador externo', kind: 'text', section: S1 },
    { name: 'fundId', label: 'Fondo', kind: 'select', options: o(t.fundOptions), section: S1 },
    { name: 'includeInBorrowerCycle', label: 'Incluir en ciclo del prestatario', kind: 'bool', section: S1 },
    { name: 'startDate', label: 'Fecha de inicio', kind: 'date', section: S1 },
    { name: 'closeDate', label: 'Fecha de cierre', kind: 'date', section: S1 },
    { name: 'description', label: 'Descripción', kind: 'textarea', section: S1, span: 3 },
    { name: 'currencyCode', label: 'Divisa (ISO 4217)', kind: 'text', section: S2 },
    { name: 'digitsAfterDecimal', label: 'Decimales', kind: 'number', section: S2 },
    { name: 'inMultiplesOf', label: 'En múltiplos de', kind: 'number', section: S2 },
    { name: 'minPrincipal', label: 'Principal mínimo', kind: 'number', section: S3 },
    { name: 'principal', label: 'Principal por defecto', kind: 'number', section: S3 },
    { name: 'maxPrincipal', label: 'Principal máximo', kind: 'number', section: S3 },
    { name: 'minNumberOfRepayments', label: 'Nº cuotas mínimo', kind: 'number', section: S3 },
    { name: 'numberOfRepayments', label: 'Nº cuotas por defecto', kind: 'number', section: S3 },
    { name: 'maxNumberOfRepayments', label: 'Nº cuotas máximo', kind: 'number', section: S3 },
    { name: 'repaymentEvery', label: 'Pago cada', kind: 'number', section: S3 },
    {
      name: 'repaymentFrequencyType',
      label: 'Frecuencia de pago',
      kind: 'select',
      options: o(t.repaymentFrequencyTypeOptions),
      section: S3,
    },
    {
      name: 'isLinkedToFloatingInterestRates',
      label: 'Vinculado a tipo flotante',
      kind: 'bool',
      section: S4,
      span: 3,
    },
    { name: 'minInterestRatePerPeriod', label: 'Tipo mínimo', kind: 'number', section: S4, hidden: fix },
    { name: 'interestRatePerPeriod', label: 'Tipo por defecto', kind: 'number', section: S4, hidden: fix },
    { name: 'maxInterestRatePerPeriod', label: 'Tipo máximo', kind: 'number', section: S4, hidden: fix },
    {
      name: 'interestRateFrequencyType',
      label: 'Periodicidad del tipo',
      kind: 'select',
      options: o(t.interestRateFrequencyTypeOptions),
      section: S4,
      hidden: fix,
    },
    {
      name: 'floatingRatesId',
      label: 'Tipo flotante',
      kind: 'select',
      options: o(t.floatingRateOptions),
      section: S4,
      hidden: flo,
    },
    {
      name: 'interestRateDifferential',
      label: 'Diferencial del tipo',
      kind: 'number',
      section: S4,
      hidden: flo,
    },
    {
      name: 'minDifferentialLendingRate',
      label: 'Diferencial mínimo',
      kind: 'number',
      section: S4,
      hidden: flo,
    },
    {
      name: 'defaultDifferentialLendingRate',
      label: 'Diferencial por defecto',
      kind: 'number',
      section: S4,
      hidden: flo,
    },
    {
      name: 'maxDifferentialLendingRate',
      label: 'Diferencial máximo',
      kind: 'number',
      section: S4,
      hidden: flo,
    },
    {
      name: 'isFloatingInterestRateCalculationAllowed',
      label: 'Permitir cálculo con tipo flotante',
      kind: 'bool',
      section: S4,
      hidden: flo,
    },
    {
      name: 'interestType',
      label: 'Método de interés',
      kind: 'select',
      options: o(t.interestTypeOptions),
      section: S4,
    },
    {
      name: 'amortizationType',
      label: 'Amortización',
      kind: 'select',
      options: o(t.amortizationTypeOptions),
      section: S4,
    },
    {
      name: 'interestCalculationPeriodType',
      label: 'Cálculo del periodo',
      kind: 'select',
      options: o(t.interestCalculationPeriodTypeOptions),
      section: S4,
    },
    { name: 'isInterestRecalculationEnabled', label: 'Recálculo de intereses', kind: 'bool', section: S4 },
    {
      name: 'daysInYearType',
      label: 'Días del año',
      kind: 'select',
      options: o(t.daysInYearTypeOptions),
      section: S4,
    },
    {
      name: 'daysInMonthType',
      label: 'Días del mes',
      kind: 'select',
      options: o(t.daysInMonthTypeOptions),
      section: S4,
    },
    {
      name: 'transactionProcessingStrategyCode',
      label: 'Estrategia de imputación de pagos',
      kind: 'select',
      options: t.transactionProcessingStrategyOptions.map((s) => ({ id: s, label: s })),
      section: S4,
      span: 2,
    },
    {
      name: 'graceOnPrincipalPayment',
      label: 'Carencia de principal (periodos)',
      kind: 'number',
      section: S5,
    },
    {
      name: 'graceOnInterestPayment',
      label: 'Carencia de intereses (periodos)',
      kind: 'number',
      section: S5,
    },
    { name: 'inArrearsTolerance', label: 'Tolerancia de impago', kind: 'number', section: S5 },
    {
      name: 'accountingRule',
      label: 'Regla contable',
      kind: 'select',
      options: o(t.accountingRuleOptions),
      section: S5,
    },
    {
      name: 'charges',
      label: 'Cargos asociados',
      kind: 'multi',
      options: o(t.chargeOptions),
      section: S5,
      span: 3,
    },
  ];
}

const DEFAULTS = {
  currencyCode: 'EUR',
  digitsAfterDecimal: 2,
  inMultiplesOf: 1,
  repaymentEvery: 1,
  repaymentFrequencyType: 2,
  interestRateFrequencyType: 3,
  amortizationType: 1,
  interestType: 0,
  interestCalculationPeriodType: 1,
  daysInYearType: 365,
  daysInMonthType: 30,
  transactionProcessingStrategyCode: 'mifos-standard-strategy',
  accountingRule: 1,
};

export function LoanProductsPage() {
  const { data: t } = useApi<Template>('/v1/loanproducts/template');
  const { data: fr } = useApi<FloatingRate[]>('/v1/floatingrates');
  const [tick, setTick] = useState(0);
  if (!t || !fr) return <Loading />;
  const fields = loanFields(t);
  const blr = fr.find((f) => f.isBaseLendingRate)?.periods.at(-1)?.interestRate ?? 0;
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-001 · APP-006"
        title="Productos de préstamo"
        description="Diseño de productos de préstamo: horquillas de principal, plazos y tipos, tipo fijo o vinculado a tipo flotante, método de interés y amortización, cargos asociados y mezcla de productos incompatibles."
        reqs={[
          'DOM-F08-FR-001',
          'APP-006-BR-0423',
          'APP-006-VAL-0184',
          'APP-006-VAL-0188',
          'APP-006-ERR-0282',
        ]}
      />
      <Crud<Loan>
        key={tick}
        testId="loan-products"
        resource="loanProduct"
        title="Productos de préstamo"
        listUrl="/v1/loanproducts"
        itemUrl={(r) => `/v1/loanproducts/${r.id}`}
        newLabel="Nuevo producto de préstamo"
        fields={fields}
        schema={LoanProductInput}
        defaults={DEFAULTS}
        wide
        toInitial={(r) => ({ ...r, charges: r.charges.map((c) => c.id) })}
        header={(rows) => (
          <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Kpi label="Productos" value={rows.length} icon="loan" />
            <Kpi
              label="Activos"
              value={rows.filter((r) => r.status === 'ACTIVE').length}
              tone="teal"
              icon="check"
            />
            <Kpi
              label="Vinculados a tipo flotante"
              value={rows.filter((r) => r.isLinkedToFloatingInterestRates).length}
              tone="sky"
              icon="rate"
            />
            <Kpi
              label="Principal máximo ofertado"
              value={money(Math.max(0, ...rows.map((r) => r.maxPrincipal ?? r.principal)))}
              tone="amber"
              icon="spark"
            />
          </div>
        )}
        columns={[
          {
            key: 'name',
            label: 'Producto',
            render: (r) => (
              <div>
                <p className="font-semibold text-slate-900">{r.name}</p>
                <p className="font-mono text-[11px] text-slate-500">
                  {r.shortName} · {r.externalId ?? 'sin externalId'}
                </p>
              </div>
            ),
          },
          { key: 'status', label: 'Estado', render: (r) => <StatusBadge status={r.status} /> },
          {
            key: 'principal',
            label: 'Principal',
            align: 'right',
            render: (r) => (
              <span>
                {money(r.minPrincipal)} – {money(r.maxPrincipal)}
              </span>
            ),
          },
          {
            key: 'term',
            label: 'Cuotas',
            align: 'right',
            render: (r) =>
              `${r.minNumberOfRepayments ?? r.numberOfRepayments}–${r.maxNumberOfRepayments ?? r.numberOfRepayments}`,
          },
          {
            key: 'rate',
            label: 'Tipo',
            align: 'right',
            render: (r) =>
              r.isLinkedToFloatingInterestRates ? (
                <Badge tone="green">
                  {r.floatingRate?.name ?? 'Flotante'} + {pct(r.defaultDifferentialLendingRate)}
                </Badge>
              ) : (
                <span className="font-semibold">{pct(r.interestRatePerPeriod)}</span>
              ),
          },
          {
            key: 'method',
            label: 'Método',
            render: (r) => <span className="text-xs">{labelOf(t.interestTypeOptions, r.interestType)}</span>,
          },
          { key: 'charges', label: 'Cargos', align: 'right', render: (r) => r.charges.length },
        ]}
        detail={(r) => <LoanDetail loan={r} t={t} blr={blr} onMix={() => setTick((x) => x + 1)} />}
      />
    </div>
  );
}

function LoanDetail({ loan, t, blr, onMix }: { loan: Loan; t: Template; blr: number; onMix: () => void }) {
  const [tab, setTab] = useState<'summary' | 'sim' | 'charges' | 'mix'>('summary');
  return (
    <div>
      <Tabs
        value={tab}
        onChange={setTab}
        items={[
          { id: 'summary', label: 'Resumen' },
          { id: 'sim', label: 'Simulador' },
          { id: 'charges', label: 'Cargos', count: loan.charges.length },
          { id: 'mix', label: 'Mezcla de productos' },
        ]}
      />
      {tab === 'summary' && (
        <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3">
          <Field label="Nombre corto / externalId">
            <span className="font-mono">
              {loan.shortName} · {loan.externalId ?? '—'}
            </span>
          </Field>
          <Field label="Estado">
            <StatusBadge status={loan.status} />
          </Field>
          <Field label="Vigencia">
            {date(loan.startDate)} → {date(loan.closeDate)}
          </Field>
          <Field label="Fondo">{loan.fund?.name ?? '—'}</Field>
          <Field label="Principal">
            {money(loan.minPrincipal)} · <b>{money(loan.principal)}</b> · {money(loan.maxPrincipal)}
          </Field>
          <Field label="Cuotas">
            {loan.minNumberOfRepayments ?? '—'} · <b>{loan.numberOfRepayments}</b> ·{' '}
            {loan.maxNumberOfRepayments ?? '—'}
          </Field>
          <Field label="Frecuencia">
            Cada {loan.repaymentEvery}{' '}
            {labelOf(t.repaymentFrequencyTypeOptions, loan.repaymentFrequencyType).toLowerCase()}
          </Field>
          {loan.isLinkedToFloatingInterestRates ? (
            <Field label="Tipo flotante">
              {loan.floatingRate?.name} + {pct(loan.defaultDifferentialLendingRate)} (
              {pct(loan.minDifferentialLendingRate)}–{pct(loan.maxDifferentialLendingRate)})
            </Field>
          ) : (
            <Field label="Tipo">
              {pct(loan.minInterestRatePerPeriod)} · <b>{pct(loan.interestRatePerPeriod)}</b> ·{' '}
              {pct(loan.maxInterestRatePerPeriod)}{' '}
              {loan.interestRateFrequencyType != null &&
                labelOf(t.interestRateFrequencyTypeOptions, loan.interestRateFrequencyType).toLowerCase()}
            </Field>
          )}
          <Field label="Método de interés">{labelOf(t.interestTypeOptions, loan.interestType)}</Field>
          <Field label="Amortización">{labelOf(t.amortizationTypeOptions, loan.amortizationType)}</Field>
          <Field label="Regla contable">{labelOf(t.accountingRuleOptions, loan.accountingRule)}</Field>
          <Field label="Divisa">{loan.currencyCode}</Field>
          <Field label="Descripción">{loan.description ?? '—'}</Field>
        </dl>
      )}
      {tab === 'sim' && <Simulator loan={loan} blr={blr} />}
      {tab === 'charges' && (
        <ul className="space-y-2">
          {loan.charges.map((c) => (
            <li
              key={c.id}
              className="flex items-center justify-between rounded-xl border border-slate-200 px-4 py-3"
            >
              <span className="font-medium">{c.name}</span>
              <span className="flex items-center gap-2 text-sm">
                {c.penalty && <Badge tone="rose">Penalización</Badge>}
                <span className="font-semibold tabular-nums">
                  {c.chargeCalculationType === 1 ? money(c.amount) : pct(c.amount)}
                </span>
              </span>
            </li>
          ))}
          {!loan.charges.length && <p className="text-sm text-slate-400">Sin cargos asociados</p>}
        </ul>
      )}
      {tab === 'mix' && <ProductMix productId={loan.id} onSaved={onMix} />}
    </div>
  );
}

function Simulator({ loan, blr }: { loan: Loan; blr: number }) {
  const baseRate = loan.isLinkedToFloatingInterestRates
    ? blr + (loan.defaultDifferentialLendingRate ?? 0)
    : (loan.interestRatePerPeriod ?? 0) * (loan.interestRateFrequencyType === 2 ? 12 : 1);
  const [principal, setPrincipal] = useState(loan.principal);
  const [n, setN] = useState(loan.numberOfRepayments);
  const [rate, setRate] = useState(Number(baseRate.toFixed(2)));
  const ppy = periodsPerYear(loan.repaymentEvery, loan.repaymentFrequencyType);
  const rows = useMemo(
    () =>
      simulateSchedule({
        principal,
        numberOfRepayments: n,
        annualRate: rate,
        periodsPerYear: ppy,
        amortizationType: loan.amortizationType as 0 | 1,
        interestType: loan.interestType as 0 | 1,
      }),
    [principal, n, rate, ppy, loan.amortizationType, loan.interestType],
  );
  const interest = rows.reduce((s, r) => s + r.interest, 0);
  const slider = (
    label: string,
    v: number,
    set: (x: number) => void,
    min: number,
    max: number,
    step: number,
    fmt: (x: number) => string,
  ) => (
    <label className="block">
      <span className="label justify-between">
        {label} <b className="text-slate-900 tabular-nums">{fmt(v)}</b>
      </span>
      <input
        aria-label={label}
        type="range"
        min={min}
        max={max}
        step={step}
        value={v}
        onChange={(e) => set(Number(e.target.value))}
        className="w-full accent-indigo-600"
      />
    </label>
  );
  return (
    <div className="space-y-5" data-testid="simulator">
      <p className="rounded-xl bg-amber-50 px-4 py-2 text-xs text-amber-800 ring-1 ring-amber-200">
        Simulación indicativa para el diseño del producto. El cuadro de amortización real pertenece a DOM-F03
        (Cumplimiento de Préstamos).
      </p>
      <div className="grid gap-5 sm:grid-cols-3">
        {slider(
          'Principal',
          principal,
          setPrincipal,
          loan.minPrincipal ?? loan.principal / 4,
          loan.maxPrincipal ?? loan.principal * 2,
          100,
          (x) => money(x),
        )}
        {slider(
          'Nº de cuotas',
          n,
          setN,
          loan.minNumberOfRepayments ?? 1,
          loan.maxNumberOfRepayments ?? loan.numberOfRepayments * 2,
          1,
          (x) => String(x),
        )}
        {slider('Tipo anual', rate, setRate, 0, Math.max(30, rate * 2), 0.05, (x) => pct(x))}
      </div>
      <div className="grid grid-cols-3 gap-3">
        <Kpi label="Primera cuota" value={money(rows[0]?.installment)} />
        <Kpi label="Intereses totales" value={money(interest)} tone="amber" />
        <Kpi label="Coste total" value={money(principal + interest)} tone="teal" />
      </div>
      <Card title="Cuadro indicativo" subtitle={`${n} cuotas · ${num(ppy, 0)} periodos/año`}>
        <ChartBox height={260}>
          <ComposedChart data={rows} margin={{ left: 0, right: 10 }}>
            <CartesianGrid {...grid} />
            <XAxis dataKey="period" {...axis} />
            <YAxis yAxisId="l" {...axis} />
            <YAxis yAxisId="r" orientation="right" {...axis} />
            <Tooltip {...tooltip} formatter={(v) => money(Number(v))} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Bar yAxisId="l" dataKey="principal" name="Principal" stackId="s" fill="#6366f1" />
            <Bar
              yAxisId="l"
              dataKey="interest"
              name="Interés"
              stackId="s"
              fill="#f59e0b"
              radius={[3, 3, 0, 0]}
            />
            <Line
              yAxisId="r"
              dataKey="balance"
              name="Saldo pendiente"
              stroke="#14b8a6"
              strokeWidth={2.5}
              dot={false}
            />
          </ComposedChart>
        </ChartBox>
      </Card>
    </div>
  );
}

function ProductMix({ productId, onSaved }: { productId: number; onSaved: () => void }) {
  const { data, reload } = useApi<{ restrictedProducts: Named[]; allowedProducts: Named[] }>(
    `/v1/loanproducts/${productId}/productmix`,
  );
  const [sel, setSel] = useState<number[] | null>(null);
  const toast = useToast();
  if (!data) return <Loading />;
  const current = sel ?? data.restrictedProducts.map((p) => p.id);
  const all = [...data.restrictedProducts, ...data.allowedProducts].sort((a, b) => a.id - b.id);
  const save = async () => {
    await api('PUT', `/v1/loanproducts/${productId}/productmix`, { restrictedProducts: current });
    toast({
      tone: 'ok',
      title: 'Mezcla de productos actualizada',
      detail: 'La restricción se aplica en ambos sentidos',
    });
    setSel(null);
    reload();
    onSaved();
  };
  return (
    <div className="space-y-4" data-testid="product-mix">
      <p className="text-sm text-slate-600">
        Selecciona los productos que un mismo cliente no puede tener a la vez que éste (restricción
        bidireccional, m_product_mix).
      </p>
      <div className="flex flex-wrap gap-2">
        {all.map((p) => {
          const on = current.includes(p.id);
          return (
            <button
              key={p.id}
              aria-pressed={on}
              onClick={() => setSel(on ? current.filter((x) => x !== p.id) : [...current, p.id])}
              className={cx(
                'rounded-xl px-3 py-2 text-sm font-medium ring-1 transition',
                on
                  ? 'bg-rose-50 text-rose-700 ring-rose-300'
                  : 'bg-white text-slate-600 ring-slate-200 hover:ring-indigo-300',
              )}
            >
              {on ? '⛔ ' : '✓ '}
              {p.name}
            </button>
          );
        })}
      </div>
      <Button onClick={save} icon="check">
        Guardar mezcla
      </Button>
    </div>
  );
}
