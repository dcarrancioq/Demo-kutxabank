import { useMemo } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { Page } from '../App';
import { useApi } from '../lib/useApi';
import { items } from '../lib/data';
import { compact, date, isoOf, money } from '../lib/format';
import type { Account, BusinessEvent, Paged } from '../lib/types';
import { CHART_COLORS, Card, Empty, Kpi, PageHeader, StatusBadge, statusLabel } from '../components/ui';

export function Dashboard({ go }: { go: (p: Page) => void }) {
  const sav = useApi<Paged<Account>>('/v1/savingsaccounts?limit=500');
  const fd = useApi<Account[]>('/v1/fixeddepositaccounts');
  const rd = useApi<Account[]>('/v1/recurringdepositaccounts');
  const ev = useApi<BusinessEvent[]>('/v1/internal/externalevents');
  const all = useMemo(
    () => [...items(sav.data), ...items(fd.data), ...items(rd.data)],
    [sav.data, fd.data, rd.data],
  );
  const live = all.filter((a) => a.status.id === 300);
  const bal = (xs: Account[]) => xs.reduce((s, a) => s + (a.summary?.accountBalance ?? 0), 0);
  const byType = [
    { name: 'Ahorro a la vista', value: bal(items(sav.data).filter((a) => a.status.id === 300)) },
    { name: 'Plazo fijo', value: bal(items(fd.data).filter((a) => a.status.id === 300)) },
    { name: 'Ahorro programado', value: bal(items(rd.data).filter((a) => a.status.id === 300)) },
  ];
  const byStatus = Object.entries(
    all.reduce<Record<number, number>>((m, a) => ((m[a.status.id] = (m[a.status.id] ?? 0) + 1), m), {}),
  ).map(([id, n]) => ({ name: statusLabel(Number(id)), n }));
  const interest = live.reduce((s, a) => s + (a.summary?.totalInterestPosted ?? 0), 0);
  const onHold = live.reduce((s, a) => s + (a.savingsAmountOnHold ?? 0), 0);
  const maturities = items(fd.data)
    .concat(items(rd.data))
    .filter((a) => a.maturityDate && a.status.id === 300)
    .sort((a, b) => (isoOf(a.maturityDate) ?? '').localeCompare(isoOf(b.maturityDate) ?? ''))
    .slice(0, 6);
  const evByType = Object.entries(
    (ev.data ?? []).reduce<Record<string, number>>((m, e) => ((m[e.type] = (m[e.type] ?? 0) + 1), m), {}),
  )
    .map(([t, n]) => ({ t: t.replace(/BusinessEvent$/, ''), n }))
    .sort((a, b) => b.n - a.n);

  return (
    <>
      <PageHeader
        eyebrow="Ahorro e inversión · Resumen"
        title="Todo tu negocio de ahorro, de un vistazo"
        action={
          <button
            className="kb-btn rounded-full bg-white px-6 py-3 text-kb-600 hover:bg-kb-50"
            onClick={() => go('savings')}
          >
            Abrir una cuenta
          </button>
        }
      >
        Saldos, vencimientos, intereses y actividad de negocio de cuentas de ahorro, depósitos a plazo y
        ahorro programado.
        <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
          <Kpi
            tone="red"
            label="Saldo vivo"
            value={money(bal(live))}
            hint={`${live.length} cuentas activas`}
          />
          <Kpi tone="red" label="Intereses abonados" value={money(interest)} />
          <Kpi tone="red" label="Importe retenido" value={money(onHold)} />
          <Kpi
            tone="red"
            label="Eventos de negocio"
            value={compact(ev.data?.length ?? 0)}
            hint="Outbox AsyncAPI"
          />
        </div>
      </PageHeader>
      {all.length === 0 && !sav.loading ? (
        <Empty>
          Aún no hay cuentas. Crea un producto y abre la primera cuenta desde «Cuentas de ahorro».
        </Empty>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card title="Saldo por tipo de producto" subtitle="Cuentas activas">
            <div className="h-64">
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={byType}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={55}
                    outerRadius={90}
                    paddingAngle={3}
                  >
                    {byType.map((_, i) => (
                      <Cell key={i} fill={CHART_COLORS[i]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v) => money(Number(v))} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card title="Cartera por estado" subtitle="Todas las cuentas y depósitos" className="lg:col-span-2">
            <div className="h-64">
              <ResponsiveContainer>
                <BarChart data={byStatus}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#eee" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="n" name="Cuentas" fill="#BB120F" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card
            title="Actividad de negocio"
            subtitle="Eventos de negocio emitidos por tipo (outbox AsyncAPI)"
            className="lg:col-span-2"
          >
            <div className="h-72">
              <ResponsiveContainer>
                <BarChart data={evByType} layout="vertical" margin={{ left: 40 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#eee" />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="t" width={190} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="n" name="Eventos" radius={[0, 8, 8, 0]}>
                    {evByType.map((_, i) => (
                      <Cell key={i} fill={i % 2 ? '#ED2F24' : '#BB120F'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card title="Próximos vencimientos" subtitle="Depósitos activos">
            {maturities.length === 0 ? (
              <Empty>Sin vencimientos próximos</Empty>
            ) : (
              <ul className="divide-y divide-line">
                {maturities.map((a) => (
                  <li key={a.id} className="flex items-center justify-between py-2.5">
                    <span>
                      <span className="block text-sm font-semibold">{a.depositProductName}</span>
                      <span className="text-xs text-mute">
                        {a.accountNo} · {a.clientName}
                      </span>
                    </span>
                    <span className="text-right">
                      <span className="block text-sm font-semibold tabular-nums">
                        {money(a.maturityAmount ?? a.summary?.accountBalance)}
                      </span>
                      <span className="text-xs text-mute">{date(a.maturityDate)}</span>
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card title="Últimas cuentas" className="lg:col-span-3">
            <table className="kb-table w-full">
              <thead>
                <tr>
                  <th>Cuenta</th>
                  <th>Titular</th>
                  <th>Producto</th>
                  <th>Estado</th>
                  <th className="text-right">Saldo</th>
                </tr>
              </thead>
              <tbody>
                {[...all]
                  .sort((a, b) => b.id - a.id)
                  .slice(0, 8)
                  .map((a) => (
                    <tr key={a.id}>
                      <td className="font-mono text-xs">{a.accountNo}</td>
                      <td>{a.clientName ?? a.groupName}</td>
                      <td>{a.savingsProductName ?? a.depositProductName}</td>
                      <td>
                        <StatusBadge status={a.status} />
                      </td>
                      <td className="text-right font-semibold tabular-nums">
                        {money(a.summary?.accountBalance)}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </Card>
        </div>
      )}
    </>
  );
}
