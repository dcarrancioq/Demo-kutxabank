import { ShareDividendInput, ShareProductInput, type EnumOption } from '@f08/shared';
import { useState } from 'react';
import { Area, AreaChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartBox, Gradients, axis, grid, tooltip } from '../components/charts';
import { Crud } from '../components/Crud';
import { ResourceForm, type FieldDef } from '../components/Form';
import { useToast } from '../components/toast';
import { Badge, Button, DataTable, Field, Kpi, Loading, PageHeader } from '../components/ui';
import { api } from '../lib/api';
import { compact, date, money, num } from '../lib/format';
import { useApi } from '../lib/useApi';

type Dividend = {
  id: number;
  amount: number;
  dividendPeriodStartDate: string;
  dividendPeriodEndDate: string;
  status: number;
};
type Share = {
  id: number;
  name: string;
  shortName: string;
  externalId: string;
  description: string;
  totalShares: number;
  sharesIssued: number;
  unitPrice: number;
  capitalAmount: number;
  nominalShares: number;
  minimumShares: number | null;
  maximumShares: number | null;
  currencyCode: string;
  marketPrices: { fromDate: string; shareValue: number }[];
  dividends: Dividend[];
} & Record<string, unknown>;

export function SharesPage() {
  const { data: t } = useApi<Record<string, EnumOption[]>>('/v1/products/share/template');
  if (!t) return <Loading />;
  const S = ['Identificación', 'Emisión y precio', 'Condiciones'];
  const fields: FieldDef[] = [
    { name: 'name', label: 'Nombre', kind: 'text', section: S[0], span: 2 },
    { name: 'shortName', label: 'Nombre corto', kind: 'text', section: S[0], help: 'Máx. 4 caracteres' },
    { name: 'externalId', label: 'Identificador externo', kind: 'text', section: S[0] },
    { name: 'description', label: 'Descripción', kind: 'textarea', section: S[0], span: 2 },
    { name: 'currencyCode', label: 'Divisa', kind: 'text', section: S[1] },
    { name: 'digitsAfterDecimal', label: 'Decimales', kind: 'number', section: S[1] },
    { name: 'inMultiplesOf', label: 'En múltiplos de', kind: 'number', section: S[1] },
    { name: 'totalShares', label: 'Acciones totales', kind: 'number', section: S[1] },
    { name: 'sharesIssued', label: 'Acciones emitidas', kind: 'number', section: S[1] },
    { name: 'unitPrice', label: 'Precio unitario', kind: 'number', section: S[1] },
    {
      name: 'marketPrices',
      label: 'Precios de mercado',
      kind: 'rows',
      section: S[1],
      span: 3,
      columns: [
        { name: 'fromDate', label: 'Desde', kind: 'date' },
        { name: 'shareValue', label: 'Valor', kind: 'number' },
      ],
    },
    { name: 'minimumShares', label: 'Mínimo por socio', kind: 'number', section: S[2] },
    { name: 'nominalShares', label: 'Nominal por socio', kind: 'number', section: S[2] },
    { name: 'maximumShares', label: 'Máximo por socio', kind: 'number', section: S[2] },
    { name: 'lockinPeriodFrequency', label: 'Periodo de bloqueo', kind: 'number', section: S[2] },
    {
      name: 'lockinPeriodFrequencyType',
      label: 'Unidad de bloqueo',
      kind: 'select',
      options: t.lockinPeriodFrequencyTypeOptions,
      section: S[2],
    },
    {
      name: 'accountingRule',
      label: 'Regla contable',
      kind: 'select',
      options: t.accountingRuleOptions,
      section: S[2],
    },
    {
      name: 'allowDividendCalculationForInactiveClients',
      label: 'Dividendos para clientes inactivos',
      kind: 'bool',
      section: S[2],
      span: 2,
    },
  ];
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-005 · APP-010"
        title="Productos de acciones y dividendos"
        description="Definición del capital social: acciones totales y emitidas, precio unitario y su histórico de mercado, límites por socio, y ciclo de vida del dividendo (iniciado → aprobado)."
        reqs={['DOM-F08-FR-005', 'APP-010-VAL-0061', 'APP-010-BR-0017', 'APP-010-BR-0018', 'APP-010-BR-0019']}
      />
      <Crud<Share>
        testId="share-products"
        resource="shareProduct"
        title="Productos de acciones"
        listUrl="/v1/products/share"
        itemUrl={(r) => `/v1/products/share/${r.id}`}
        newLabel="Nuevo producto de acciones"
        fields={fields}
        schema={ShareProductInput}
        defaults={{ currencyCode: 'EUR', digitsAfterDecimal: 2, accountingRule: 2 }}
        wide
        header={(rows) => (
          <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-3">
            <Kpi
              label="Capital emitido"
              value={money(rows.reduce((s, r) => s + r.capitalAmount, 0))}
              icon="share"
            />
            <Kpi
              label="Acciones emitidas"
              value={compact(rows.reduce((s, r) => s + r.sharesIssued, 0))}
              tone="teal"
              icon="chart"
            />
            <Kpi
              label="Dividendos pendientes de aprobar"
              value={rows.flatMap((r) => r.dividends).filter((d) => d.status === 1).length}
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
                  {r.shortName} · {r.externalId}
                </p>
              </div>
            ),
          },
          {
            key: 'issued',
            label: 'Emisión',
            render: (r) => (
              <div className="w-44">
                <div className="flex justify-between text-[11px] text-slate-500">
                  <span>{compact(r.sharesIssued)}</span>
                  <span>{compact(r.totalShares)}</span>
                </div>
                <div className="mt-1 h-1.5 rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-violet-500 to-indigo-500"
                    style={{ width: `${(r.sharesIssued / r.totalShares) * 100}%` }}
                  />
                </div>
              </div>
            ),
          },
          { key: 'unitPrice', label: 'Precio', align: 'right', render: (r) => money(r.unitPrice) },
          { key: 'capital', label: 'Capital', align: 'right', render: (r) => money(r.capitalAmount) },
          { key: 'div', label: 'Dividendos', align: 'right', render: (r) => r.dividends.length },
        ]}
        detail={(r, reload) => <ShareDetail share={r} reload={reload} />}
      />
    </div>
  );
}

function ShareDetail({ share, reload }: { share: Share; reload: () => void }) {
  const { data: divs, reload: reloadDivs } = useApi<(Dividend & { statusLabel: string })[]>(
    `/v1/shareproduct/${share.id}/dividend`,
  );
  const [adding, setAdding] = useState(false);
  const toast = useToast();
  const refresh = () => {
    reloadDivs();
    reload();
  };
  const act = async (method: 'PUT' | 'DELETE', d: Dividend) => {
    try {
      await api(
        method,
        `/v1/shareproduct/${share.id}/dividend/${d.id}${method === 'PUT' ? '?command=approve' : ''}`,
      );
      toast({ tone: 'ok', title: method === 'PUT' ? 'Dividendo aprobado' : 'Dividendo eliminado' });
      refresh();
    } catch (e) {
      toast({ tone: 'error', title: 'Operación rechazada', detail: (e as Error).message });
    }
  };
  return (
    <div className="space-y-6">
      <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Field label="Total">{num(share.totalShares, 0)}</Field>
        <Field label="Emitidas">{num(share.sharesIssued, 0)}</Field>
        <Field label="Precio unitario">{money(share.unitPrice)}</Field>
        <Field label="Por socio">
          {share.minimumShares ?? '—'} · <b>{share.nominalShares}</b> · {share.maximumShares ?? '—'}
        </Field>
      </dl>
      {share.marketPrices.length > 0 && (
        <ChartBox height={200}>
          <AreaChart data={share.marketPrices} margin={{ left: -10, right: 10 }}>
            <Gradients />
            <CartesianGrid {...grid} />
            <XAxis dataKey="fromDate" {...axis} tickFormatter={(d) => date(d).slice(3)} />
            <YAxis {...axis} domain={['auto', 'auto']} />
            <Tooltip {...tooltip} formatter={(v) => money(Number(v))} />
            <Area dataKey="shareValue" name="Valor" stroke="#8b5cf6" strokeWidth={2.5} fill="url(#g5)" />
          </AreaChart>
        </ChartBox>
      )}
      <div className="flex items-center justify-between">
        <h4 className="font-semibold text-slate-900">Dividendos</h4>
        <Button variant="soft" icon="plus" onClick={() => setAdding(true)}>
          Iniciar dividendo
        </Button>
      </div>
      {adding && (
        <ResourceForm
          resource="shareDividend"
          mode="create"
          schema={ShareDividendInput}
          fields={[
            { name: 'dividendPeriodStartDate', label: 'Inicio del periodo', kind: 'date' },
            { name: 'dividendPeriodEndDate', label: 'Fin del periodo', kind: 'date' },
            { name: 'dividendAmount', label: 'Importe', kind: 'number' },
          ]}
          onCancel={() => setAdding(false)}
          submitLabel="Iniciar"
          onSubmit={async (p) => {
            await api('POST', `/v1/shareproduct/${share.id}/dividend`, p);
            toast({ tone: 'ok', title: 'Dividendo iniciado' });
            setAdding(false);
            refresh();
          }}
        />
      )}
      <DataTable
        testId="dividends"
        rows={divs ?? []}
        empty="Sin dividendos"
        columns={[
          {
            key: 'period',
            label: 'Periodo',
            render: (d) => `${date(d.dividendPeriodStartDate)} → ${date(d.dividendPeriodEndDate)}`,
          },
          { key: 'amount', label: 'Importe', align: 'right', render: (d) => money(d.amount) },
          {
            key: 'status',
            label: 'Estado',
            render: (d) => <Badge tone={d.status === 2 ? 'green' : 'amber'}>{d.statusLabel}</Badge>,
          },
          {
            key: 'actions',
            label: '',
            align: 'right',
            render: (d) => (
              <div className="flex justify-end gap-1">
                <Button variant="soft" onClick={() => act('PUT', d)} disabled={d.status === 2}>
                  Aprobar
                </Button>
                <Button variant="danger" onClick={() => act('DELETE', d)}>
                  Eliminar
                </Button>
              </div>
            ),
          },
        ]}
      />
    </div>
  );
}
