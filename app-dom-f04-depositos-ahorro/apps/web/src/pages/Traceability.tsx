import { useMemo, useState } from 'react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { ApiErr, post } from '../lib/api';
import { useApi } from '../lib/useApi';
import type { BusinessEvent, Job } from '../lib/types';
import { useToast } from '../components/toast';
import { Badge, CHART_COLORS, Card, Kpi, Loading, PageHeader, Tabs } from '../components/ui';

type Op = {
  method: string;
  path: string;
  operationId: string;
  summary: string;
  tag: string;
  reqs: string[];
  ext?: string;
  perm?: string;
};
type Spec = {
  paths: Record<
    string,
    Record<
      string,
      {
        operationId: string;
        summary: string;
        tags?: string[];
        'x-requirements'?: string[];
        'x-extension'?: string;
        'x-permission'?: string;
      }
    >
  >;
  'x-events'?: string[];
};

export function Traceability() {
  const spec = useApi<Spec>('/openapi.json');
  const events = useApi<BusinessEvent[]>('/v1/internal/externalevents');
  const jobs = useApi<Job[]>('/v1/jobs');
  const toast = useToast();
  const [tab, setTab] = useState<'ops' | 'events' | 'jobs'>('ops');
  const [q, setQ] = useState('');
  const [scope, setScope] = useState<'inherited' | 'ext' | 'all'>('inherited');
  const ops: Op[] = useMemo(
    () =>
      Object.entries(spec.data?.paths ?? {}).flatMap(([path, m]) =>
        Object.entries(m).map(([method, o]) => ({
          method: method.toUpperCase(),
          path,
          operationId: o.operationId,
          summary: o.summary,
          tag: o.tags?.[0] ?? '',
          reqs: o['x-requirements'] ?? [],
          ext: o['x-extension'],
          perm: o['x-permission'],
        })),
      ),
    [spec.data],
  );
  if (!spec.data) return <Loading />;
  const inherited = ops.filter((o) => !o.ext);
  const shown = ops.filter(
    (o) =>
      (scope === 'all' || (scope === 'ext' ? !!o.ext : !o.ext)) &&
      `${o.method} ${o.path} ${o.operationId} ${o.reqs.join(' ')}`.toLowerCase().includes(q.toLowerCase()),
  );
  const declared = spec.data['x-events'] ?? [];
  const counts = declared.map((e) => ({ e, n: (events.data ?? []).filter((x) => x.type === e).length }));
  const run = async (j: Job) => {
    try {
      await post(`/v1/jobs/${j.jobId}?command=executeJob`, {});
      toast({ kind: 'ok', text: `Job «${j.displayName}» ejecutado` });
      jobs.reload();
      events.reload();
    } catch (e) {
      toast({ kind: 'error', text: (e as ApiErr).message });
    }
  };
  return (
    <>
      <PageHeader eyebrow="Gobierno · AS-IS → TO-BE" title="Trazabilidad del dominio DOM-F04">
        Operaciones heredadas de APP-009 con sus requisitos, adaptadores hacia otros dominios, eventos
        AsyncAPI y jobs.
        <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
          <Kpi tone="red" label="Operaciones heredadas" value={`${inherited.length} / 91`} />
          <Kpi
            tone="red"
            label="Requisitos enlazados"
            value={new Set(inherited.flatMap((o) => o.reqs)).size}
          />
          <Kpi
            tone="red"
            label="Adaptadores"
            value={ops.length - inherited.length}
            hint="Dependencias de otros dominios"
          />
          <Kpi tone="red" label="Eventos declarados" value={declared.length} />
        </div>
      </PageHeader>
      <Tabs
        value={tab}
        onChange={setTab}
        items={[
          ['ops', 'Operaciones'],
          ['events', 'Eventos'],
          ['jobs', 'Jobs y COB'],
        ]}
      />
      {tab === 'ops' && (
        <Card>
          <div className="mb-3 flex gap-2">
            <input
              className="kb-input"
              placeholder="Buscar operación, ruta o requisito (APP-009-…)"
              aria-label="Buscar operación"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
            <select
              className="kb-input w-56"
              value={scope}
              onChange={(e) => setScope(e.target.value as typeof scope)}
              aria-label="Alcance"
            >
              <option value="inherited">Heredadas (contrato)</option>
              <option value="ext">Adaptadores</option>
              <option value="all">Todas</option>
            </select>
          </div>
          <div className="max-h-[65vh] overflow-y-auto">
            <table className="kb-table w-full">
              <thead>
                <tr>
                  <th>Método</th>
                  <th>Ruta</th>
                  <th>Operación</th>
                  <th>Permiso</th>
                  <th>Requisitos</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((o) => (
                  <tr key={o.method + o.path}>
                    <td>
                      <Badge tone={o.method === 'GET' ? 'blue' : o.method === 'DELETE' ? 'red' : 'dark'}>
                        {o.method}
                      </Badge>
                    </td>
                    <td className="font-mono text-xs">{o.path}</td>
                    <td>
                      <span className="font-semibold">{o.operationId}</span>
                      {o.ext && <span className="block text-xs text-mute">{o.ext}</span>}
                    </td>
                    <td className="font-mono text-[11px]">{o.perm ?? 'dinámico'}</td>
                    <td className="text-xs text-mute" title={o.reqs.join(', ')}>
                      {o.reqs.length
                        ? `${o.reqs.length} · ${o.reqs.slice(0, 2).join(', ')}${o.reqs.length > 2 ? '…' : ''}`
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
      {tab === 'events' && (
        <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
          <Card title="Eventos por tipo" subtitle="Solo los 12 eventos del contrato AsyncAPI heredado">
            <div className="h-60">
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={counts.filter((c) => c.n > 0)}
                    dataKey="n"
                    nameKey="e"
                    innerRadius={50}
                    outerRadius={90}
                  >
                    {counts.map((_, i) => (
                      <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <ul className="mt-2 space-y-1 text-sm">
              {counts.map((c) => (
                <li key={c.e} className="flex justify-between">
                  <span className="truncate">{c.e.replace(/BusinessEvent$/, '')}</span>
                  <span className="font-semibold">{c.n}</span>
                </li>
              ))}
            </ul>
          </Card>
          <Card title="Outbox de eventos de negocio">
            <div className="max-h-[65vh] overflow-y-auto">
              <table className="kb-table w-full">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Tipo</th>
                    <th>Cuenta</th>
                    <th>Fecha de negocio</th>
                  </tr>
                </thead>
                <tbody>
                  {[...(events.data ?? [])]
                    .reverse()
                    .slice(0, 300)
                    .map((e) => (
                      <tr key={e.id}>
                        <td>{e.id}</td>
                        <td className="font-semibold">{e.type}</td>
                        <td>{e.aggregateRootId}</td>
                        <td>{e.businessDate}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}
      {tab === 'jobs' && (
        <Card
          title="Jobs heredados de APP-009"
          subtitle="En TO-BE la planificación la orquesta DOM-T03; aquí pueden ejecutarse bajo demanda"
        >
          <table className="kb-table w-full">
            <thead>
              <tr>
                <th>Job</th>
                <th>Cron</th>
                <th>Activo</th>
                <th>Última ejecución</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {(jobs.data ?? []).map((j) => (
                <tr key={j.jobId}>
                  <td>
                    <span className="font-semibold">{j.displayName}</span>
                    <span className="block font-mono text-[11px] text-mute">{j.shortName}</span>
                  </td>
                  <td className="font-mono text-xs">{j.cronExpression}</td>
                  <td>{j.active ? <Badge tone="green">Sí</Badge> : <Badge>No</Badge>}</td>
                  <td>
                    {j.lastRunHistory ? (
                      <Badge tone={j.lastRunHistory.status === 'success' ? 'green' : 'red'}>
                        {j.lastRunHistory.status}
                      </Badge>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td className="text-right">
                    <button className="kb-btn-ghost" onClick={() => run(j)}>
                      Ejecutar
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  );
}
