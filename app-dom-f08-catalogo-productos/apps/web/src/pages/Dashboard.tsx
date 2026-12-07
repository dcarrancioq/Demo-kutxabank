import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  Pie,
  PieChart,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartBox, Gradients, PALETTE, axis, grid, tooltip } from '../components/charts';
import { Badge, Card, Kpi, Loading } from '../components/ui';
import { compact, date, money, pct } from '../lib/format';
import type { Summary, Trace } from '../lib/types';
import { useApi } from '../lib/useApi';

export function Dashboard() {
  const { data: s } = useApi<Summary>('/v1/catalog/summary');
  const { data: t } = useApi<Trace>('/v1/catalog/traceability');
  if (!s || !t) return <Loading />;
  const c = s.counts;
  const products = c.loanProducts + c.workingCapitalProducts + c.shareProducts;
  const blr = s.floatingRates.find((f) => f.base);
  const share = s.shares.find((x) => x.prices.length) ?? s.shares[0];
  const coverage = Math.round((t.contract.implemented / t.contract.total) * 100);

  return (
    <div className="space-y-6">
      <div className="animate-rise relative overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-600 via-violet-600 to-teal-500 p-8 text-white shadow-xl shadow-indigo-500/20">
        <div className="absolute -top-20 -right-16 h-72 w-72 rounded-full bg-white/10 blur-2xl" />
        <div className="absolute -bottom-24 left-1/3 h-64 w-64 rounded-full bg-teal-300/20 blur-2xl" />
        <div className="relative flex flex-wrap items-end justify-between gap-6">
          <div className="max-w-2xl">
            <p className="text-xs font-bold tracking-[0.2em] text-indigo-100 uppercase">
              Dominio TO-BE · BIAN Product Directory / Product Design
            </p>
            <h1 className="mt-2 text-3xl font-extrabold tracking-tight md:text-4xl">
              Catálogo de Productos y Precios
            </h1>
            <p className="mt-3 text-sm leading-relaxed text-indigo-50/90">
              Diseño de productos de préstamo, capital circulante y acciones, con sus cargos, impuestos,
              tipos, tablas de interés, fondos y numeración. Las reglas y códigos de error preservan el
              comportamiento AS-IS de Apache Fineract.
            </p>
          </div>
          <div className="grid grid-cols-3 gap-3 text-center">
            {[
              [t.functionalRequirements.length, 'requisitos funcionales'],
              [compact(t.inherited.total), 'requisitos heredados'],
              [`${t.contract.implemented}/${t.contract.total}`, 'operaciones del contrato'],
            ].map(([v, l]) => (
              <div
                key={String(l)}
                className="rounded-2xl bg-white/10 px-4 py-3 ring-1 ring-white/20 backdrop-blur"
              >
                <p className="text-2xl font-extrabold tabular-nums">{v}</p>
                <p className="text-[11px] text-indigo-100">{l}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        <Kpi
          testId="kpi-products"
          label="Productos"
          value={products}
          hint={`${c.loanProducts} préstamo · ${c.workingCapitalProducts} circulante · ${c.shareProducts} acciones`}
          icon="loan"
        />
        <Kpi
          label="Cargos activos"
          value={c.charges}
          tone="amber"
          icon="charge"
          hint={`${s.chargesByAppliesTo.reduce((a, b) => a + b.penalties, 0)} penalizaciones`}
        />
        <Kpi
          label="Componentes de impuesto"
          value={c.taxComponents}
          tone="rose"
          icon="tax"
          hint={`${c.taxGroups} grupos de impuestos`}
        />
        <Kpi
          label="Tipos flotantes"
          value={c.floatingRates}
          tone="teal"
          icon="rate"
          hint={blr ? `Referencia: ${pct(blr.periods.at(-1)?.rate)}` : 'Sin referencia'}
        />
        <Kpi
          label="Tablas de interés"
          value={c.interestRateCharts}
          tone="sky"
          icon="chart"
          hint={`${s.charts.reduce((a, b) => a + b.slabs.length, 0)} tramos`}
        />
        <Kpi
          testId="kpi-coverage"
          label="Cobertura del contrato"
          value={`${coverage} %`}
          tone="slate"
          icon="api"
          hint={`OpenAPI ${t.contract.openapi} heredado → 3.1 expuesto`}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <Card
          className="xl:col-span-2"
          title="Horquilla de precios de productos de préstamo"
          subtitle="Rango mínimo–máximo y tipo por defecto (fijo nominal anual o diferencial sobre tipo flotante)"
        >
          <ChartBox height={290}>
            <ComposedChart data={s.loanPricing} margin={{ top: 10, right: 10, left: -10 }}>
              <CartesianGrid {...grid} />
              <XAxis dataKey="name" {...axis} />
              <YAxis {...axis} unit="%" />
              <Tooltip
                {...tooltip}
                formatter={(v: unknown) => (Array.isArray(v) ? `${v[0]} – ${v[1]} %` : `${v} %`)}
                labelFormatter={(l, p) => p?.[0]?.payload?.fullName ?? l}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar
                name="Horquilla"
                dataKey={(d: Summary['loanPricing'][number]) => [d.minRate, d.maxRate]}
                radius={8}
                barSize={28}
              >
                {s.loanPricing.map((d, i) => (
                  <Cell
                    key={i}
                    fill={d.floating ? '#14b8a6' : '#6366f1'}
                    fillOpacity={0.25}
                    stroke={d.floating ? '#14b8a6' : '#6366f1'}
                  />
                ))}
              </Bar>
              <Scatter name="Por defecto" dataKey="rate" fill="#0f172a" />
              <Line
                name="Nº de cargos"
                dataKey="charges"
                stroke="#f59e0b"
                strokeWidth={2}
                dot={{ r: 3 }}
                yAxisId={0}
              />
            </ComposedChart>
          </ChartBox>
          <div className="mt-2 flex gap-3 text-xs text-slate-500">
            <Badge tone="indigo">Tipo fijo</Badge>
            <Badge tone="green">Diferencial sobre tipo flotante</Badge>
          </div>
        </Card>
        <Card title="Vigencia del catálogo" subtitle="Estado derivado de startDate / closeDate">
          <ChartBox height={290}>
            <BarChart data={s.deployment} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid {...grid} horizontal={false} />
              <XAxis type="number" {...axis} allowDecimals={false} />
              <YAxis type="category" dataKey="family" {...axis} width={110} />
              <Tooltip {...tooltip} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="ACTIVE" name="Activo" stackId="a" fill="#10b981" radius={[4, 0, 0, 4]} />
              <Bar dataKey="SCHEDULED" name="Programado" stackId="a" fill="#f59e0b" />
              <Bar dataKey="CLOSED" name="Cerrado" stackId="a" fill="#94a3b8" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ChartBox>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <Card
          title={blr ? blr.name : 'Tipo de referencia'}
          subtitle="Evolución de los periodos del tipo base (m_floating_rates_periods)"
        >
          <ChartBox>
            <AreaChart data={blr?.periods ?? []} margin={{ left: -15, right: 10, top: 10 }}>
              <Gradients />
              <CartesianGrid {...grid} />
              <XAxis dataKey="fromDate" {...axis} tickFormatter={(d) => date(d).slice(3)} />
              <YAxis {...axis} unit="%" domain={['auto', 'auto']} />
              <Tooltip
                {...tooltip}
                labelFormatter={(d) => `Desde ${date(String(d))}`}
                formatter={(v) => `${v} %`}
              />
              <Area
                type="stepAfter"
                dataKey="rate"
                name="Tipo"
                stroke="#14b8a6"
                strokeWidth={2.5}
                fill="url(#g1)"
              />
            </AreaChart>
          </ChartBox>
        </Card>
        <Card title="Cargos por ámbito" subtitle="Comisiones vs penalizaciones (ChargeAppliesTo)">
          <ChartBox>
            <BarChart data={s.chargesByAppliesTo} margin={{ left: -20, top: 10 }}>
              <CartesianGrid {...grid} />
              <XAxis dataKey="name" {...axis} interval={0} tick={{ fontSize: 10 }} />
              <YAxis {...axis} allowDecimals={false} />
              <Tooltip {...tooltip} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="fees" name="Comisiones" stackId="c" fill="#6366f1" />
              <Bar
                dataKey="penalties"
                name="Penalizaciones"
                stackId="c"
                fill="#f43f5e"
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
          </ChartBox>
        </Card>
        <Card
          title={share ? `Valor de mercado · ${share.name}` : 'Acciones'}
          subtitle={
            share
              ? `${compact(share.issued)} de ${compact(share.total)} acciones emitidas · capital ${money(share.capital)}`
              : ''
          }
        >
          <ChartBox>
            <AreaChart data={share?.prices ?? []} margin={{ left: -15, right: 10, top: 10 }}>
              <Gradients />
              <CartesianGrid {...grid} />
              <XAxis dataKey="fromDate" {...axis} tickFormatter={(d) => date(d).slice(3)} />
              <YAxis {...axis} domain={['auto', 'auto']} />
              <Tooltip
                {...tooltip}
                labelFormatter={(d) => `Desde ${date(String(d))}`}
                formatter={(v) => money(Number(v))}
              />
              <Area
                type="monotone"
                dataKey="value"
                name="Valor"
                stroke="#8b5cf6"
                strokeWidth={2.5}
                fill="url(#g5)"
              />
            </AreaChart>
          </ChartBox>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        {s.charts.slice(0, 1).map((ch) => (
          <Card key={ch.name} title={ch.name} subtitle="Tipo anual por tramo (m_interest_rate_slab)">
            <ChartBox>
              <BarChart data={ch.slabs} margin={{ left: -15, top: 10 }}>
                <Gradients />
                <CartesianGrid {...grid} />
                <XAxis dataKey="label" {...axis} />
                <YAxis {...axis} unit="%" />
                <Tooltip {...tooltip} formatter={(v) => `${v} %`} />
                <Bar dataKey="rate" name="Tipo anual" fill="#0ea5e9" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ChartBox>
          </Card>
        ))}
        <Card
          title="Requisitos heredados por aplicación AS-IS"
          subtitle={`${t.inherited.total} requisitos con dominio propietario DOM-F08`}
        >
          <ChartBox>
            <PieChart>
              <Pie
                data={t.inherited.byApplication}
                dataKey="count"
                nameKey="key"
                innerRadius={60}
                outerRadius={95}
                paddingAngle={2}
              >
                {t.inherited.byApplication.map((_, i) => (
                  <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
                ))}
              </Pie>
              <Tooltip {...tooltip} />
              <Legend
                layout="vertical"
                align="right"
                verticalAlign="middle"
                wrapperStyle={{ fontSize: 12 }}
              />
            </PieChart>
          </ChartBox>
        </Card>
        <Card title="Impuestos vigentes" subtitle="Porcentaje actual y cambios históricos registrados">
          <div className="space-y-3">
            {s.taxes.map((x) => (
              <div key={x.name}>
                <div className="flex justify-between text-sm">
                  <span className="font-medium text-slate-700">{x.name}</span>
                  <span className="font-semibold tabular-nums">
                    {pct(x.percentage)} {x.history > 0 && <Badge tone="violet">{x.history} cambio(s)</Badge>}
                  </span>
                </div>
                <div className="mt-1 h-2 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-rose-500 to-pink-400"
                    style={{ width: `${Math.min(100, x.percentage * 4)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
