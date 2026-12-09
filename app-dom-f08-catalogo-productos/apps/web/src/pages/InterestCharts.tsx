import { ChartSlabInput, InterestRateChartInput, labelOf, PeriodFrequencyType } from '@f08/shared';
import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartBox, axis, grid, tooltip } from '../components/charts';
import { Crud } from '../components/Crud';
import { ResourceForm } from '../components/Form';
import { useToast } from '../components/toast';
import { Badge, Button, DataTable, Field, PageHeader } from '../components/ui';
import { api } from '../lib/api';
import { date, money, pct } from '../lib/format';
import { useState } from 'react';

type Slab = {
  id: number;
  description: string | null;
  periodType: number | null;
  fromPeriod: number | null;
  toPeriod: number | null;
  amountRangeFrom: number | null;
  amountRangeTo: number | null;
  annualInterestRate: number;
  currencyCode: string;
};
type Chart = {
  id: number;
  name: string;
  description: string | null;
  fromDate: string;
  endDate: string | null;
  isPrimaryGroupingByAmount: boolean;
  slabs: Slab[];
} & Record<string, unknown>;

const periods = PeriodFrequencyType.map((p) => ({ id: p.id, label: p.label }));
const slabCols = [
  { name: 'periodType', label: 'Unidad', kind: 'select' as const, options: periods },
  { name: 'fromPeriod', label: 'Plazo desde', kind: 'number' as const },
  { name: 'toPeriod', label: 'Plazo hasta', kind: 'number' as const },
  { name: 'amountRangeFrom', label: 'Importe desde', kind: 'number' as const },
  { name: 'amountRangeTo', label: 'Importe hasta', kind: 'number' as const },
  { name: 'annualInterestRate', label: 'Tipo anual', kind: 'number' as const },
  { name: 'currencyCode', label: 'Divisa', kind: 'text' as const },
];
const slabLabel = (s: Slab) =>
  s.fromPeriod != null
    ? `${s.fromPeriod}–${s.toPeriod ?? '∞'} ${labelOf(PeriodFrequencyType, s.periodType ?? 2).toLowerCase()}`
    : `${money(s.amountRangeFrom)}–${s.amountRangeTo ? money(s.amountRangeTo) : '∞'}`;

export function ChartsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-002 · APP-009"
        title="Tablas de tipos de interés"
        description="Tablas de remuneración de depósitos por plazo o por saldo: vigencia de la tabla y tramos con su tipo anual. Se usan en el diseño de productos de depósito a plazo y recurrentes."
        reqs={['DOM-F08-FR-002', 'APP-009-FR-0091', 'APP-009-FR-0093']}
      />
      <Crud<Chart>
        testId="interest-charts"
        resource="interestRateChart"
        title="Tablas de tipos"
        listUrl="/v1/interestratecharts"
        itemUrl={(r) => `/v1/interestratecharts/${r.id}`}
        deleteUrl={(r) => `/v1/interestratecharts/${r.id}`}
        newLabel="Nueva tabla"
        schema={InterestRateChartInput}
        wide
        defaults={{ chartSlabs: [{ periodType: 2, currencyCode: 'EUR' }] }}
        toInitial={(r) => ({ ...r, chartSlabs: r.slabs })}
        fields={[
          { name: 'name', label: 'Nombre', kind: 'text', span: 2 },
          { name: 'isPrimaryGroupingByAmount', label: 'Agrupar por importe', kind: 'bool' },
          { name: 'fromDate', label: 'Vigente desde', kind: 'date' },
          { name: 'endDate', label: 'Vigente hasta', kind: 'date' },
          { name: 'description', label: 'Descripción', kind: 'text' },
          { name: 'chartSlabs', label: 'Tramos', kind: 'rows', span: 3, columns: slabCols },
        ]}
        columns={[
          {
            key: 'name',
            label: 'Tabla',
            render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
          },
          {
            key: 'kind',
            label: 'Agrupación',
            render: (r) => (
              <Badge tone={r.isPrimaryGroupingByAmount ? 'violet' : 'sky'}>
                {r.isPrimaryGroupingByAmount ? 'Por importe' : 'Por plazo'}
              </Badge>
            ),
          },
          { key: 'valid', label: 'Vigencia', render: (r) => `${date(r.fromDate)} → ${date(r.endDate)}` },
          { key: 'slabs', label: 'Tramos', align: 'right', render: (r) => r.slabs.length },
          {
            key: 'range',
            label: 'Tipos',
            align: 'right',
            render: (r) =>
              r.slabs.length
                ? `${pct(Math.min(...r.slabs.map((s) => s.annualInterestRate)))} – ${pct(Math.max(...r.slabs.map((s) => s.annualInterestRate)))}`
                : '—',
          },
        ]}
        detail={(r, reload) => <ChartDetail chart={r} reload={reload} />}
      />
    </div>
  );
}

function ChartDetail({ chart, reload }: { chart: Chart; reload: () => void }) {
  const [adding, setAdding] = useState(false);
  const [slabs, setSlabs] = useState(chart.slabs);
  const toast = useToast();
  const refresh = async () => {
    setSlabs(await api<Slab[]>('GET', `/v1/interestratecharts/${chart.id}/chartslabs`));
    reload();
  };
  return (
    <div className="space-y-5">
      <dl className="grid grid-cols-3 gap-4">
        <Field label="Vigencia">
          {date(chart.fromDate)} → {date(chart.endDate)}
        </Field>
        <Field label="Agrupación">{chart.isPrimaryGroupingByAmount ? 'Por importe' : 'Por plazo'}</Field>
        <Field label="Descripción">{chart.description ?? '—'}</Field>
      </dl>
      <ChartBox height={220}>
        <BarChart
          data={slabs.map((s) => ({ label: slabLabel(s), rate: s.annualInterestRate }))}
          margin={{ left: -10 }}
        >
          <CartesianGrid {...grid} />
          <XAxis dataKey="label" {...axis} tick={{ fontSize: 10 }} />
          <YAxis {...axis} unit="%" />
          <Tooltip {...tooltip} formatter={(v) => `${v} %`} />
          <Bar dataKey="rate" name="Tipo anual" fill="#0ea5e9" radius={[8, 8, 0, 0]} />
        </BarChart>
      </ChartBox>
      <div className="flex items-center justify-between">
        <h4 className="font-semibold">Tramos</h4>
        <Button variant="soft" icon="plus" onClick={() => setAdding(true)}>
          Añadir tramo
        </Button>
      </div>
      {adding && (
        <ResourceForm
          resource="interestRateChart"
          mode="create"
          schema={ChartSlabInput}
          fields={slabCols}
          initial={{ periodType: 2, currencyCode: 'EUR' }}
          onCancel={() => setAdding(false)}
          submitLabel="Añadir"
          onSubmit={async (p) => {
            await api('POST', `/v1/interestratecharts/${chart.id}/chartslabs`, p);
            toast({ tone: 'ok', title: 'Tramo añadido' });
            setAdding(false);
            await refresh();
          }}
        />
      )}
      <DataTable
        testId="slabs"
        rows={slabs}
        columns={[
          { key: 'range', label: 'Tramo', render: (s) => slabLabel(s) },
          {
            key: 'rate',
            label: 'Tipo anual',
            align: 'right',
            render: (s) => <b>{pct(s.annualInterestRate)}</b>,
          },
          { key: 'desc', label: 'Descripción', render: (s) => s.description ?? '—' },
          {
            key: 'del',
            label: '',
            align: 'right',
            render: (s) => (
              <Button
                variant="danger"
                onClick={async () => {
                  await api('DELETE', `/v1/interestratecharts/${chart.id}/chartslabs/${s.id}`);
                  toast({ tone: 'ok', title: 'Tramo eliminado' });
                  await refresh();
                }}
              >
                Eliminar
              </Button>
            ),
          },
        ]}
      />
    </div>
  );
}
