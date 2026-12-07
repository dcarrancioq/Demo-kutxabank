import { FloatingRateInput, RateInput, type EnumOption } from '@f08/shared';
import { useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartBox, PALETTE, axis, grid, tooltip } from '../components/charts';
import { Crud } from '../components/Crud';
import { Badge, Card, Field, Loading, PageHeader, Tabs } from '../components/ui';
import { date, pct } from '../lib/format';
import { useApi } from '../lib/useApi';

type Rate = {
  id: number;
  name: string;
  percentage: number;
  productApply: number;
  active: boolean;
  productApplyOptions: EnumOption[];
} & Record<string, unknown>;
type Period = { fromDate: string; interestRate: number; isDifferentialToBaseLendingRate: boolean };
type FR = {
  id: number;
  name: string;
  isBaseLendingRate: boolean;
  isActive: boolean;
  periods: Period[];
} & Record<string, unknown>;

export function RatesPage() {
  const [tab, setTab] = useState<'floating' | 'rates'>('floating');
  const { data: fr, reload } = useApi<FR[]>('/v1/floatingrates');
  if (!fr) return <Loading />;
  const blr = fr.find((f) => f.isBaseLendingRate);
  const effective = (p: Period, at: string) => {
    if (!p.isDifferentialToBaseLendingRate || !blr) return p.interestRate;
    const base = [...blr.periods].reverse().find((b) => b.fromDate <= at)?.interestRate ?? 0;
    return base + p.interestRate;
  };
  const dates = [...new Set(fr.flatMap((f) => f.periods.map((p) => p.fromDate)))].sort();
  const series = dates.map((d) => {
    const row: Record<string, number | string> = { date: d };
    for (const f of fr) {
      const p = [...f.periods].reverse().find((x) => x.fromDate <= d);
      if (p) row[f.name] = Number(effective(p, d).toFixed(3));
    }
    return row;
  });
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-007 · FR-011 · APP-013"
        title="Tipos y tipos flotantes"
        description="Tipos de referencia (base lending rate) con sus periodos, tipos flotantes expresados como diferencial sobre la referencia y tipos adicionales aplicables a préstamos."
        reqs={[
          'DOM-F08-FR-007',
          'DOM-F08-FR-011',
          'APP-013-VAL-0016',
          'APP-013-VAL-0017',
          'APP-013-ERR-0046',
        ]}
      />
      <Card
        title="Tipo efectivo en el tiempo"
        subtitle="Los periodos diferenciales se suman al tipo de referencia vigente en cada fecha"
      >
        <ChartBox height={260}>
          <LineChart data={series} margin={{ left: -10, right: 10 }}>
            <CartesianGrid {...grid} />
            <XAxis dataKey="date" {...axis} tickFormatter={(d) => date(d).slice(3)} />
            <YAxis {...axis} unit="%" domain={['auto', 'auto']} />
            <Tooltip {...tooltip} labelFormatter={(d) => date(String(d))} formatter={(v) => `${v} %`} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            {fr.map((f, i) => (
              <Line
                key={f.id}
                type="stepAfter"
                dataKey={f.name}
                stroke={PALETTE[(i + 1) % PALETTE.length]}
                strokeWidth={2.5}
                dot={{ r: 3 }}
                connectNulls
              />
            ))}
          </LineChart>
        </ChartBox>
      </Card>
      <Tabs
        value={tab}
        onChange={setTab}
        items={[
          { id: 'floating', label: 'Tipos flotantes', count: fr.length },
          { id: 'rates', label: 'Tipos' },
        ]}
      />
      {tab === 'floating' ? (
        <Crud<FR>
          testId="floating-rates"
          resource="floatingRate"
          title="Tipos flotantes"
          listUrl="/v1/floatingrates"
          itemUrl={(r) => `/v1/floatingrates/${r.id}`}
          newLabel="Nuevo tipo flotante"
          onChanged={reload}
          schema={FloatingRateInput}
          defaults={{ isActive: true, ratePeriods: [] }}
          toInitial={(r) => ({ ...r, ratePeriods: r.periods })}
          fields={[
            { name: 'name', label: 'Nombre', kind: 'text', span: 3 },
            { name: 'isBaseLendingRate', label: 'Es tipo de referencia', kind: 'bool' },
            { name: 'isActive', label: 'Activo', kind: 'bool' },
            {
              name: 'ratePeriods',
              label: 'Periodos',
              kind: 'rows',
              span: 3,
              columns: [
                { name: 'fromDate', label: 'Desde', kind: 'date' },
                { name: 'interestRate', label: 'Tipo (%)', kind: 'number' },
                { name: 'isDifferentialToBaseLendingRate', label: 'Diferencial', kind: 'bool' },
              ],
            },
          ]}
          columns={[
            {
              key: 'name',
              label: 'Tipo flotante',
              render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
            },
            {
              key: 'kind',
              label: 'Clase',
              render: (r) =>
                r.isBaseLendingRate ? (
                  <Badge tone="green">Referencia</Badge>
                ) : (
                  <Badge tone="sky">Diferencial</Badge>
                ),
            },
            {
              key: 'last',
              label: 'Último periodo',
              align: 'right',
              render: (r) =>
                r.periods.length
                  ? `${pct(r.periods.at(-1)!.interestRate)} desde ${date(r.periods.at(-1)!.fromDate)}`
                  : '—',
            },
            { key: 'n', label: 'Periodos', align: 'right', render: (r) => r.periods.length },
            {
              key: 'active',
              label: 'Estado',
              render: (r) => (r.isActive ? <Badge tone="green">Activo</Badge> : <Badge>Inactivo</Badge>),
            },
          ]}
          detail={(r) => (
            <ul className="space-y-2">
              {r.periods.map((p) => (
                <li
                  key={p.fromDate}
                  className="flex justify-between rounded-xl border border-slate-200 px-4 py-2 text-sm"
                >
                  <span>{date(p.fromDate)}</span>
                  <span className="font-semibold">
                    {p.isDifferentialToBaseLendingRate
                      ? `+${pct(p.interestRate)} → ${pct(effective(p, p.fromDate))}`
                      : pct(p.interestRate)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        />
      ) : (
        <Crud<Rate>
          testId="rates"
          resource="rate"
          title="Tipos"
          listUrl="/v1/rates"
          itemUrl={(r) => `/v1/rates/${r.id}`}
          newLabel="Nuevo tipo"
          schema={RateInput}
          defaults={{ productApply: 1, active: true }}
          fields={[
            { name: 'name', label: 'Nombre', kind: 'text', span: 3 },
            { name: 'percentage', label: 'Porcentaje', kind: 'number' },
            {
              name: 'productApply',
              label: 'Aplica a',
              kind: 'select',
              options: [{ id: 1, label: 'Préstamo' }],
            },
            { name: 'active', label: 'Activo', kind: 'bool' },
          ]}
          columns={[
            {
              key: 'name',
              label: 'Tipo',
              render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
            },
            { key: 'pct', label: 'Porcentaje', align: 'right', render: (r) => <b>{pct(r.percentage)}</b> },
            { key: 'apply', label: 'Aplica a', render: () => <Badge tone="indigo">Préstamo</Badge> },
            {
              key: 'active',
              label: 'Estado',
              render: (r) => (r.active ? <Badge tone="green">Activo</Badge> : <Badge>Inactivo</Badge>),
            },
          ]}
          detail={(r) => (
            <dl className="grid grid-cols-3 gap-4">
              <Field label="Porcentaje">{pct(r.percentage)}</Field>
              <Field label="Aplica a">Préstamo</Field>
              <Field label="Activo">{r.active ? 'Sí' : 'No'}</Field>
            </dl>
          )}
        />
      )}
    </div>
  );
}
