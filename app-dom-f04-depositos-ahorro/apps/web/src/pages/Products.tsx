import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useApi } from '../lib/useApi';
import { pct } from '../lib/format';
import type { Product } from '../lib/types';
import { Badge, Card, Empty, Loading, PageHeader, Tabs } from '../components/ui';

type K = 'savingsproducts' | 'fixeddepositproducts' | 'recurringdepositproducts';

export function Products() {
  const [k, setK] = useState<K>('savingsproducts');
  const { data, loading } = useApi<Product[]>(`/v1/${k}`);
  return (
    <>
      <PageHeader eyebrow="Catálogo de ahorro" title="Productos de ahorro y depósito">
        Condiciones heredadas por las cuentas: tipo nominal, capitalización, abono, plazos y tablas de tipos
        por tramo.
      </PageHeader>
      <Tabs
        value={k}
        onChange={setK}
        items={[
          ['savingsproducts', 'Ahorro'],
          ['fixeddepositproducts', 'Plazo fijo'],
          ['recurringdepositproducts', 'Recurrente'],
        ]}
      />
      {loading ? (
        <Loading />
      ) : (data ?? []).length === 0 ? (
        <Empty>Sin productos</Empty>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
          {(data ?? []).map((p) => {
            const slabs = p.activeChart?.chartSlabs ?? [];
            return (
              <Card
                key={p.id}
                title={p.name}
                subtitle={p.description ?? p.shortName}
                action={<Badge tone="red">{p.shortName}</Badge>}
              >
                <div className="flex items-end gap-2">
                  <span className="text-4xl font-semibold text-kb-600">
                    {pct(p.nominalAnnualInterestRate ?? slabs[0]?.annualInterestRate ?? null)}
                  </span>
                  <span className="pb-1 text-sm text-mute">TIN</span>
                </div>
                <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
                  <dt className="text-mute">Capitalización</dt>
                  <dd className="font-semibold">{p.interestCompoundingPeriodType?.value ?? '—'}</dd>
                  <dt className="text-mute">Abono</dt>
                  <dd className="font-semibold">{p.interestPostingPeriodType?.value ?? '—'}</dd>
                  {p.minDepositTerm != null && (
                    <>
                      <dt className="text-mute">Plazo</dt>
                      <dd className="font-semibold">
                        {p.minDepositTerm}–{p.maxDepositTerm ?? '∞'} {p.minDepositTermType?.value}
                      </dd>
                    </>
                  )}
                </dl>
                {slabs.length > 0 && (
                  <div className="mt-4 h-40">
                    <ResponsiveContainer>
                      <BarChart
                        data={slabs.map((s) => ({
                          t: `${s.fromPeriod ?? 0}-${s.toPeriod ?? '∞'}`,
                          r: s.annualInterestRate,
                        }))}
                      >
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#eee" />
                        <XAxis dataKey="t" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip formatter={(v) => pct(Number(v))} />
                        <Bar dataKey="r" name="TIN" fill="#BB120F" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}
    </>
  );
}
