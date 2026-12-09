import { WorkingCapitalLoanProductInput, labelOf, type EnumOption } from '@f08/shared';
import { Crud } from '../components/Crud';
import type { FieldDef } from '../components/Form';
import { Field, Kpi, Loading, PageHeader, StatusBadge } from '../components/ui';
import { date, money, pct } from '../lib/format';
import { useApi } from '../lib/useApi';

type WC = {
  id: number;
  name: string;
  shortName: string;
  externalId: string | null;
  status: 'ACTIVE' | 'SCHEDULED' | 'CLOSED';
  principal: number;
  minPrincipal: number | null;
  maxPrincipal: number | null;
  periodPaymentRate: number;
  minPeriodPaymentRate: number | null;
  maxPeriodPaymentRate: number | null;
  discount: number | null;
  npvDayCount: number;
  repaymentEvery: number;
  repaymentFrequencyType: number;
  delinquencyGraceDays: number | null;
  startDate: string | null;
  closeDate: string | null;
  fund: { name: string } | null;
} & Record<string, unknown>;
type T = Record<string, EnumOption[]> & { fundOptions: { id: number; name: string }[] };

export function WorkingCapitalPage() {
  const { data: t } = useApi<T>('/v1/working-capital-loan-products/template');
  if (!t) return <Loading />;
  const S = ['Identificación y vigencia', 'Importes y tasa de pago', 'Calendario y contabilidad'];
  const fields: FieldDef[] = [
    { name: 'name', label: 'Nombre', kind: 'text', section: S[0], span: 2 },
    { name: 'shortName', label: 'Nombre corto', kind: 'text', section: S[0] },
    { name: 'externalId', label: 'Identificador externo', kind: 'text', section: S[0] },
    {
      name: 'fundId',
      label: 'Fondo',
      kind: 'select',
      options: t.fundOptions.map((f) => ({ id: f.id, label: f.name })),
      section: S[0],
    },
    { name: 'startDate', label: 'Fecha de inicio', kind: 'date', section: S[0] },
    { name: 'closeDate', label: 'Fecha de cierre', kind: 'date', section: S[0] },
    { name: 'description', label: 'Descripción', kind: 'textarea', section: S[0], span: 2 },
    { name: 'currencyCode', label: 'Divisa', kind: 'text', section: S[1] },
    { name: 'digitsAfterDecimal', label: 'Decimales', kind: 'number', section: S[1] },
    { name: 'inMultiplesOf', label: 'En múltiplos de', kind: 'number', section: S[1] },
    { name: 'minPrincipal', label: 'Principal mínimo', kind: 'number', section: S[1] },
    { name: 'principal', label: 'Principal por defecto', kind: 'number', section: S[1] },
    { name: 'maxPrincipal', label: 'Principal máximo', kind: 'number', section: S[1] },
    { name: 'minPeriodPaymentRate', label: 'Tasa de pago mínima', kind: 'number', section: S[1] },
    { name: 'periodPaymentRate', label: 'Tasa de pago por periodo', kind: 'number', section: S[1] },
    { name: 'maxPeriodPaymentRate', label: 'Tasa de pago máxima', kind: 'number', section: S[1] },
    { name: 'discount', label: 'Descuento', kind: 'number', section: S[1] },
    {
      name: 'amortizationType',
      label: 'Amortización',
      kind: 'select',
      options: t.amortizationTypeOptions.map((x) => ({ id: x.id, label: x.label })),
      section: S[2],
    },
    { name: 'npvDayCount', label: 'Base de días VAN', kind: 'number', section: S[2] },
    { name: 'repaymentEvery', label: 'Pago cada', kind: 'number', section: S[2] },
    {
      name: 'repaymentFrequencyType',
      label: 'Frecuencia',
      kind: 'select',
      options: t.repaymentFrequencyTypeOptions.map((x) => ({ id: x.id, label: x.label })),
      section: S[2],
    },
    { name: 'delinquencyGraceDays', label: 'Días de gracia de morosidad', kind: 'number', section: S[2] },
    {
      name: 'accountingRule',
      label: 'Regla contable',
      kind: 'select',
      options: t.accountingRuleOptions.map((x) => ({ id: x.id, label: x.label })),
      section: S[2],
    },
  ];
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-003 · APP-008"
        title="Productos de capital circulante"
        description="Productos de financiación de circulante (Working Capital Loan) con tasa de pago por periodo, descuento, base de días para el VAN y días de gracia de morosidad."
        reqs={['DOM-F08-FR-003', 'APP-008-VAL-0355', 'APP-008-VAL-0390', 'APP-008-ERR-0173']}
      />
      <Crud<WC>
        testId="wc-products"
        resource="workingCapitalLoanProduct"
        title="Productos de capital circulante"
        listUrl="/v1/working-capital-loan-products"
        itemUrl={(r) => `/v1/working-capital-loan-products/${r.id}`}
        deleteUrl={(r) => `/v1/working-capital-loan-products/${r.id}`}
        newLabel="Nuevo producto de circulante"
        fields={fields}
        schema={WorkingCapitalLoanProductInput}
        defaults={{
          currencyCode: 'EUR',
          digitsAfterDecimal: 2,
          amortizationType: 1,
          npvDayCount: 360,
          repaymentEvery: 1,
          repaymentFrequencyType: 2,
          accountingRule: 1,
        }}
        header={(rows) => (
          <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-3">
            <Kpi label="Productos" value={rows.length} icon="wc" />
            <Kpi
              label="Tasa de pago media"
              value={pct(rows.reduce((s, r) => s + r.periodPaymentRate, 0) / (rows.length || 1))}
              tone="teal"
              icon="rate"
            />
            <Kpi
              label="Límite máximo"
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
                  {r.shortName} · {r.externalId ?? '—'}
                </p>
              </div>
            ),
          },
          { key: 'status', label: 'Estado', render: (r) => <StatusBadge status={r.status} /> },
          {
            key: 'principal',
            label: 'Principal',
            align: 'right',
            render: (r) => `${money(r.minPrincipal)} – ${money(r.maxPrincipal)}`,
          },
          { key: 'ppr', label: 'Tasa de pago', align: 'right', render: (r) => pct(r.periodPaymentRate) },
          { key: 'disc', label: 'Descuento', align: 'right', render: (r) => pct(r.discount) },
          { key: 'fund', label: 'Fondo', render: (r) => r.fund?.name ?? '—' },
        ]}
        detail={(r) => (
          <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3">
            <Field label="Estado">
              <StatusBadge status={r.status} />
            </Field>
            <Field label="Vigencia">
              {date(r.startDate)} → {date(r.closeDate)}
            </Field>
            <Field label="Fondo">{r.fund?.name ?? '—'}</Field>
            <Field label="Principal">
              {money(r.minPrincipal)} · <b>{money(r.principal)}</b> · {money(r.maxPrincipal)}
            </Field>
            <Field label="Tasa de pago">
              {pct(r.minPeriodPaymentRate)} · <b>{pct(r.periodPaymentRate)}</b> ·{' '}
              {pct(r.maxPeriodPaymentRate)}
            </Field>
            <Field label="Frecuencia">
              Cada {r.repaymentEvery}{' '}
              {labelOf(t.repaymentFrequencyTypeOptions, r.repaymentFrequencyType).toLowerCase()}
            </Field>
            <Field label="Base VAN">{r.npvDayCount} días</Field>
            <Field label="Gracia de morosidad">{r.delinquencyGraceDays ?? 0} días</Field>
            <Field label="Descuento">{pct(r.discount)}</Field>
          </dl>
        )}
      />
    </div>
  );
}
