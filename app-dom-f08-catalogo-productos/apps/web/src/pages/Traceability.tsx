import { useMemo, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Cell, Tooltip, XAxis, YAxis } from 'recharts';
import { ChartBox, PALETTE, axis, grid, tooltip } from '../components/charts';
import { Badge, Card, DataTable, Loading, PageHeader, ReqChip, Search, Tabs } from '../components/ui';
import type { Trace } from '../lib/types';
import { useApi } from '../lib/useApi';

const methodTone = { GET: 'sky', POST: 'green', PUT: 'amber', DELETE: 'rose' } as const;

export function TraceabilityPage() {
  const { data: t } = useApi<Trace>('/v1/catalog/traceability');
  const [tab, setTab] = useState<'fr' | 'contract' | 'rules' | 'data'>('fr');
  const [q, setQ] = useState('');
  const ops = useMemo(
    () =>
      (t?.contract.operations ?? []).filter((o) =>
        `${o.method} ${o.path} ${o.operationId} ${o.asIsClass}`.toLowerCase().includes(q.toLowerCase()),
      ),
    [t, q],
  );
  if (!t) return <Loading />;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow={`${t.domain.id} · ${t.domain.status}`}
        title="Trazabilidad de la especificación"
        description={`Cada operación, campo y regla de esta aplicación se enlaza con los requisitos funcionales de ${t.domain.id} y con los requisitos AS-IS heredados (${t.domain.source}).`}
      />
      <div className="grid gap-6 xl:grid-cols-2">
        <Card
          title="Requisitos heredados por tipo"
          subtitle="VAL, FLD, ERR, INT, FR, BR, TRX, DATA, AUTH, UI"
        >
          <ChartBox height={220}>
            <BarChart data={t.inherited.byType} margin={{ left: -15 }}>
              <CartesianGrid {...grid} />
              <XAxis dataKey="key" {...axis} />
              <YAxis {...axis} />
              <Tooltip {...tooltip} />
              <Bar dataKey="count" name="Requisitos" radius={[6, 6, 0, 0]}>
                {t.inherited.byType.map((_, i) => (
                  <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
                ))}
              </Bar>
            </BarChart>
          </ChartBox>
        </Card>
        <Card
          title="Tipo de mapping y aprobación"
          subtitle="Los requisitos SPLIT quedan PENDING_APPROVAL hasta validar el dominio propuesto"
        >
          <div className="grid grid-cols-2 gap-4">
            {[t.inherited.byMappingType, t.inherited.byApproval].map((list, k) => (
              <ul key={k} className="space-y-2">
                {list.map((x) => (
                  <li key={x.key} className="rounded-xl bg-slate-50 px-3 py-2">
                    <div className="flex justify-between text-xs font-semibold">
                      <span className="font-mono">{x.key}</span>
                      <span className="tabular-nums">{x.count}</span>
                    </div>
                    <div className="mt-1.5 h-1.5 rounded-full bg-slate-200">
                      <div
                        className="h-full rounded-full bg-indigo-500"
                        style={{ width: `${(x.count / t.inherited.total) * 100}%` }}
                      />
                    </div>
                  </li>
                ))}
              </ul>
            ))}
          </div>
        </Card>
      </div>

      <Tabs
        value={tab}
        onChange={setTab}
        items={[
          { id: 'fr', label: 'Requisitos funcionales', count: t.functionalRequirements.length },
          { id: 'contract', label: 'Contrato API', count: t.contract.total + t.contract.extensions.length },
          { id: 'rules', label: 'Reglas y errores', count: t.businessRules.length + t.fieldRules.length },
          { id: 'data', label: 'Modelo de datos', count: t.tables.length },
        ]}
      />

      {tab === 'fr' && (
        <div className="grid gap-4 lg:grid-cols-2" data-testid="fr-list">
          {t.functionalRequirements.map((fr) => (
            <Card key={fr.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <ReqChip id={fr.id} />
                  <h3 className="mt-2 font-semibold text-slate-900">{fr.title}</h3>
                </div>
                <Badge tone="amber">{fr.status}</Badge>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{fr.description}</p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {fr.sourceApplications.map((a) => (
                  <Badge key={a} tone="indigo">
                    {a}
                  </Badge>
                ))}
                {Object.entries(fr.mappingTypes).map(([k, v]) => (
                  <Badge key={k} tone="slate">
                    {k} · {v}
                  </Badge>
                ))}
              </div>
              <p className="mt-3 text-[11px] font-semibold tracking-wider text-slate-500 uppercase">
                Operaciones que lo implementan · {fr.operations.length}
              </p>
              <div className="mt-1 flex max-h-24 flex-wrap gap-1 overflow-y-auto">
                {fr.operations.map((o) => (
                  <code key={o} className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-600">
                    {o}
                  </code>
                ))}
                {fr.operations.length === 0 && (
                  <span className="text-xs text-slate-400">
                    Capacidad sin operación propia (transversal o pendiente)
                  </span>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {tab === 'contract' && (
        <Card
          title={`Contrato TO-BE heredado: ${t.contract.implemented} de ${t.contract.total} operaciones implementadas`}
          subtitle="Las extensiones exponen capacidades de DOM-F08 que el contrato propuesto no recogía"
          actions={<Search value={q} onChange={setQ} placeholder="Buscar operación…" />}
        >
          <DataTable
            testId="contract-table"
            rows={ops.map((o) => ({ ...o, id: o.operationId }))}
            columns={[
              {
                key: 'method',
                label: 'Método',
                render: (o) => (
                  <Badge tone={methodTone[o.method as keyof typeof methodTone]}>{o.method}</Badge>
                ),
              },
              { key: 'path', label: 'Ruta', render: (o) => <code className="text-xs">{o.path}</code> },
              {
                key: 'operationId',
                label: 'operationId',
                render: (o) => <span className="font-mono text-xs">{o.operationId}</span>,
              },
              {
                key: 'asIs',
                label: 'Origen AS-IS',
                render: (o) => (
                  <span className="text-xs">
                    {o.asIsApplication} · {o.asIsClass}
                  </span>
                ),
              },
              {
                key: 'implemented',
                label: 'Estado',
                render: (o) =>
                  o.implemented ? (
                    <Badge tone="green">Implementada</Badge>
                  ) : (
                    <span title={o.note ?? ''}>
                      <Badge tone="amber">No implementada</Badge>
                    </span>
                  ),
              },
            ]}
          />
          <h4 className="mt-6 mb-2 text-sm font-semibold text-slate-900">
            Extensiones ({t.contract.extensions.length})
          </h4>
          <DataTable
            rows={t.contract.extensions.map((e) => ({ ...e, id: e.operationId }))}
            columns={[
              {
                key: 'method',
                label: 'Método',
                render: (o) => (
                  <Badge tone={methodTone[o.method as keyof typeof methodTone]}>{o.method}</Badge>
                ),
              },
              { key: 'url', label: 'Ruta', render: (o) => <code className="text-xs">{o.url}</code> },
              {
                key: 'note',
                label: 'Justificación',
                className: 'whitespace-normal text-xs',
                render: (o) => o.note,
              },
            ]}
          />
        </Card>
      )}

      {tab === 'rules' && (
        <div className="grid gap-6 xl:grid-cols-2">
          <Card
            title="Reglas de negocio y códigos de error preservados"
            subtitle="Código userMessageGlobalisationCode idéntico al AS-IS"
          >
            <DataTable
              rows={t.businessRules.map((r, i) => ({ ...r, id: i }))}
              columns={[
                {
                  key: 'code',
                  label: 'Código',
                  render: (r) => <span className="font-mono text-xs">{r.code}</span>,
                },
                { key: 'http', label: 'HTTP', align: 'right' },
                { key: 'requirement', label: 'Requisito', render: (r) => <ReqChip id={r.requirement} /> },
              ]}
            />
          </Card>
          <Card
            title="Validaciones de campo con requisito heredado"
            subtitle="Se muestran junto a cada campo de los formularios"
          >
            <DataTable
              rows={t.fieldRules.map((r, i) => ({ ...r, id: i }))}
              columns={[
                {
                  key: 'resource',
                  label: 'Recurso',
                  render: (r) => <span className="font-mono text-xs">{r.resource}</span>,
                },
                {
                  key: 'field',
                  label: 'Campo',
                  render: (r) => <span className="font-mono text-xs">{r.field}</span>,
                },
                { key: 'requirement', label: 'Requisito', render: (r) => <ReqChip id={r.requirement} /> },
              ]}
            />
          </Card>
        </div>
      )}

      {tab === 'data' && (
        <Card
          title="Tablas propiedad de DOM-F08"
          subtitle="Nombres de tabla AS-IS conservados mediante @@map en el esquema Prisma"
        >
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {t.tables.map((x) => (
              <div key={x.name} className="rounded-xl border border-slate-200 bg-white px-3 py-2">
                <p className="font-mono text-xs font-semibold text-slate-800">{x.name}</p>
                <p className="mt-0.5 flex items-center justify-between text-[11px] text-slate-500">
                  {x.columns} columnas <ReqChip id={x.requirement} />
                </p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
