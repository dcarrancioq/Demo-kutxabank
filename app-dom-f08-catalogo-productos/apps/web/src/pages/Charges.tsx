import { CHARGE_TIME_BY_APPLIES_TO, ChargeInput, labelOf, type EnumOption } from '@f08/shared';
import { useState } from 'react';
import { Crud } from '../components/Crud';
import type { FieldDef } from '../components/Form';
import { Badge, Field, Kpi, Loading, PageHeader, cx } from '../components/ui';
import { money, pct } from '../lib/format';
import { useApi } from '../lib/useApi';

type Charge = {
  id: number;
  name: string;
  chargeAppliesTo: number;
  chargeTimeType: number;
  chargeCalculationType: number;
  chargePaymentMode: number | null;
  amount: number;
  minCap: number | null;
  maxCap: number | null;
  penalty: boolean;
  active: boolean;
  currencyCode: string;
  taxGroup: { name: string } | null;
  _count: { loanProducts: number };
} & Record<string, unknown>;
type T = Record<string, EnumOption[]> & { taxGroupOptions: { id: number; name: string }[] };

export function ChargesPage() {
  const { data: t } = useApi<T>('/v1/charges/template');
  const [scope, setScope] = useState<number | null>(null);
  if (!t) return <Loading />;
  const timeOptions = (v: Record<string, unknown>) => {
    const allowed = CHARGE_TIME_BY_APPLIES_TO[Number(v.chargeAppliesTo)] ?? [];
    return t.chargeTimeTypeOptions.filter((o) => allowed.includes(o.id));
  };
  const fields: FieldDef[] = [
    { name: 'name', label: 'Nombre', kind: 'text', span: 2, section: 'Definición' },
    { name: 'currencyCode', label: 'Divisa', kind: 'text', section: 'Definición' },
    {
      name: 'chargeAppliesTo',
      label: 'Aplica a',
      kind: 'select',
      options: t.chargeAppliesToOptions,
      section: 'Definición',
    },
    {
      name: 'chargeTimeType',
      label: 'Momento de cobro',
      kind: 'select',
      optionsFor: timeOptions,
      section: 'Definición',
      help: 'Opciones filtradas según el ámbito (ChargeTimeType.valid*Values)',
    },
    {
      name: 'chargeCalculationType',
      label: 'Cálculo',
      kind: 'select',
      options: t.chargeCalculationTypeOptions,
      section: 'Definición',
    },
    { name: 'amount', label: 'Importe / porcentaje', kind: 'number', section: 'Importe' },
    { name: 'minCap', label: 'Mínimo', kind: 'number', section: 'Importe' },
    { name: 'maxCap', label: 'Máximo', kind: 'number', section: 'Importe' },
    {
      name: 'chargePaymentMode',
      label: 'Modo de pago',
      kind: 'select',
      options: t.chargePaymentModeOptions,
      section: 'Importe',
    },
    { name: 'feeInterval', label: 'Intervalo de cobro', kind: 'number', section: 'Importe' },
    {
      name: 'feeFrequency',
      label: 'Frecuencia de cobro',
      kind: 'select',
      options: t.feeFrequencyOptions,
      section: 'Importe',
    },
    {
      name: 'taxGroupId',
      label: 'Grupo de impuestos',
      kind: 'select',
      options: t.taxGroupOptions.map((g) => ({ id: g.id, label: g.name })),
      section: 'Importe',
    },
    { name: 'penalty', label: 'Es penalización', kind: 'bool', section: 'Importe' },
    { name: 'active', label: 'Activo', kind: 'bool', section: 'Importe' },
  ];
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-006 · APP-013"
        title="Cargos y comisiones"
        description="Comisiones y penalizaciones aplicables a préstamos, ahorro, clientes, acciones y capital circulante. El momento de cobro admitido depende del ámbito; las reglas de penalización y de uso en productos se preservan del AS-IS."
        reqs={[
          'DOM-F08-FR-006',
          'APP-013-BR-0002',
          'APP-013-BR-0004',
          'APP-013-BR-0010',
          'APP-013-BR-0011',
          'APP-013-VAL-0011',
        ]}
      />
      <Crud<Charge>
        key={scope ?? 'all'}
        testId="charges"
        resource="charge"
        title="Cargos"
        listUrl="/v1/charges"
        itemUrl={(r) => `/v1/charges/${r.id}`}
        deleteUrl={(r) => `/v1/charges/${r.id}`}
        newLabel="Nuevo cargo"
        fields={fields}
        schema={ChargeInput}
        defaults={{ currencyCode: 'EUR', chargeAppliesTo: 1, chargeCalculationType: 1, active: true }}
        filter={(r, q) => r.name.toLowerCase().includes(q.toLowerCase())}
        header={(rows) => (
          <div className="mb-6 space-y-4">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
              {t.chargeAppliesToOptions.map((a, i) => {
                const n = rows.filter((r) => r.chargeAppliesTo === a.id).length;
                return (
                  <button
                    key={a.id}
                    onClick={() => setScope(scope === a.id ? null : a.id)}
                    className={cx(
                      'rounded-2xl text-left transition',
                      scope === a.id && 'ring-2 ring-indigo-500',
                    )}
                  >
                    <Kpi
                      label={a.label}
                      value={n}
                      tone={(['indigo', 'teal', 'sky', 'rose', 'amber'] as const)[i]}
                      icon="charge"
                      hint={`${rows.filter((r) => r.chargeAppliesTo === a.id && r.penalty).length} penalizaciones`}
                    />
                  </button>
                );
              })}
            </div>
            {scope != null && (
              <Badge tone="indigo">Filtrado por: {labelOf(t.chargeAppliesToOptions, scope)}</Badge>
            )}
          </div>
        )}
        columns={[
          {
            key: 'name',
            label: 'Cargo',
            render: (r) =>
              scope == null || r.chargeAppliesTo === scope ? (
                <span className="font-semibold text-slate-900">{r.name}</span>
              ) : (
                <span className="text-slate-300">{r.name}</span>
              ),
          },
          {
            key: 'applies',
            label: 'Aplica a',
            render: (r) => (
              <Badge tone="indigo">{labelOf(t.chargeAppliesToOptions, r.chargeAppliesTo)}</Badge>
            ),
          },
          {
            key: 'time',
            label: 'Momento',
            render: (r) => (
              <span className="text-xs">{labelOf(t.chargeTimeTypeOptions, r.chargeTimeType)}</span>
            ),
          },
          {
            key: 'calc',
            label: 'Cálculo',
            render: (r) => (
              <span className="text-xs">
                {labelOf(t.chargeCalculationTypeOptions, r.chargeCalculationType)}
              </span>
            ),
          },
          {
            key: 'amount',
            label: 'Importe',
            align: 'right',
            render: (r) => <b>{r.chargeCalculationType === 1 ? money(r.amount) : pct(r.amount)}</b>,
          },
          {
            key: 'flags',
            label: '',
            render: (r) => (
              <div className="flex gap-1">
                {r.penalty && <Badge tone="rose">Penalización</Badge>}
                {!r.active && <Badge>Inactivo</Badge>}
                {r._count.loanProducts > 0 && (
                  <Badge tone="violet">En {r._count.loanProducts} producto(s)</Badge>
                )}
              </div>
            ),
          },
        ]}
        detail={(r) => (
          <dl className="grid grid-cols-2 gap-4 sm:grid-cols-3">
            <Field label="Aplica a">{labelOf(t.chargeAppliesToOptions, r.chargeAppliesTo)}</Field>
            <Field label="Momento de cobro">{labelOf(t.chargeTimeTypeOptions, r.chargeTimeType)}</Field>
            <Field label="Cálculo">{labelOf(t.chargeCalculationTypeOptions, r.chargeCalculationType)}</Field>
            <Field label="Importe">{r.chargeCalculationType === 1 ? money(r.amount) : pct(r.amount)}</Field>
            <Field label="Mínimo / máximo">
              {money(r.minCap)} / {money(r.maxCap)}
            </Field>
            <Field label="Grupo de impuestos">{r.taxGroup?.name ?? '—'}</Field>
            <Field label="Uso en productos">{r._count.loanProducts} producto(s) de préstamo</Field>
            <Field label="Penalización">{r.penalty ? 'Sí' : 'No'}</Field>
            <Field label="Activo">{r.active ? 'Sí' : 'No'}</Field>
          </dl>
        )}
      />
    </div>
  );
}
