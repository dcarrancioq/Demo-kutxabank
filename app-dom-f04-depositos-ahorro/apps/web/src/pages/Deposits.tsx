import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
} from 'recharts';
import { ApiErr, get } from '../lib/api';
import type { Kind } from '../lib/data';
import { money } from '../lib/format';
import { AccountList } from '../components/AccountList';
import { Card, Field, PageHeader } from '../components/ui';

const COMP = [1, 3, 6, 12] as const;
const COMP_LABEL: Record<number, string> = { 1: 'Mensual', 3: 'Trimestral', 6: 'Semestral', 12: 'Anual' };

function Simulator() {
  const [p, setP] = useState({ principal: 10000, rate: 3, tenure: 12, comp: 3 });
  const [res, setRes] = useState<Record<number, number | string>>({});
  useEffect(() => {
    const t = setTimeout(async () => {
      const out: Record<number, number | string> = {};
      for (const c of COMP) {
        try {
          const r = await get<{ maturityAmount: number }>(
            `/v1/fixeddepositaccounts/calculate-fd-interest?principalAmount=${p.principal}&annualInterestRate=${p.rate}&tenureInMonths=${p.tenure}&interestCompoundingPeriodInMonths=${c}&interestPostingPeriodInMonths=${c}`,
          );
          out[c] = r.maturityAmount;
        } catch (e) {
          out[c] = (e as ApiErr).codes?.at(-1) ?? (e as Error).message;
        }
      }
      setRes(out);
    }, 250);
    return () => clearTimeout(t);
  }, [p]);
  const sel = res[p.comp];
  const curve = Array.from({ length: p.tenure + 1 }, (_, m) => ({
    m,
    importe:
      Math.round(p.principal * Math.pow(1 + p.rate / (12 / p.comp) / 100, Math.floor(m / p.comp)) * 100) /
      100,
  }));
  const set = (k: keyof typeof p) => (e: { target: { value: string } }) =>
    setP({ ...p, [k]: Number(e.target.value) });
  return (
    <Card
      title="Simulador de depósito a plazo"
      subtitle="Cálculo del importe al vencimiento con la API calculate-fd-interest"
    >
      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        <div className="space-y-4">
          <Field label="Importe (EUR)">
            <input
              aria-label="Importe"
              className="kb-input"
              type="number"
              value={p.principal}
              onChange={set('principal')}
            />
          </Field>
          <Field label="TIN anual (%)">
            <input
              aria-label="TIN"
              className="kb-input"
              type="number"
              step="0.05"
              value={p.rate}
              onChange={set('rate')}
            />
          </Field>
          <Field label={`Plazo: ${p.tenure} meses`}>
            <input
              aria-label="Plazo"
              type="range"
              min={1}
              max={60}
              value={p.tenure}
              onChange={set('tenure')}
              className="w-full accent-kb-600"
            />
          </Field>
          <Field label="Capitalización">
            <select aria-label="Capitalización" className="kb-input" value={p.comp} onChange={set('comp')}>
              {COMP.map((c) => (
                <option key={c} value={c}>
                  {COMP_LABEL[c]}
                </option>
              ))}
            </select>
          </Field>
          <div className="rounded-2xl bg-kb-50 p-4">
            <p className="kb-label">Importe al vencimiento</p>
            <p className="text-3xl font-semibold text-kb-600 tabular-nums" data-testid="maturity">
              {typeof sel === 'number' ? money(sel) : (sel ?? '…')}
            </p>
            {typeof sel === 'number' && (
              <p className="text-sm text-mute">Intereses: {money(sel - p.principal)}</p>
            )}
          </div>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-64">
            <ResponsiveContainer>
              <LineChart data={curve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
                <XAxis
                  dataKey="m"
                  tick={{ fontSize: 11 }}
                  label={{ value: 'mes', position: 'insideBottomRight', offset: -4, fontSize: 11 }}
                />
                <YAxis tick={{ fontSize: 11 }} domain={['dataMin', 'auto']} />
                <Tooltip formatter={(v) => money(Number(v))} />
                <Line type="stepAfter" dataKey="importe" stroke="#BB120F" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart
                data={COMP.map((c) => ({
                  c: COMP_LABEL[c],
                  intereses:
                    typeof res[c] === 'number'
                      ? Math.round(((res[c] as number) - p.principal) * 100) / 100
                      : 0,
                }))}
              >
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#eee" />
                <XAxis dataKey="c" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v) => money(Number(v))} />
                <Legend />
                <Bar
                  dataKey="intereses"
                  name="Intereses por capitalización"
                  fill="#ED2F24"
                  radius={[8, 8, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </Card>
  );
}

export function Deposits({ kind }: { kind: Exclude<Kind, 'savings'> }) {
  return (
    <>
      <PageHeader
        eyebrow={kind === 'fixed' ? 'Term Deposit · plazo fijo' : 'Term Deposit · ahorro programado'}
        title={kind === 'fixed' ? 'Depósitos a plazo fijo' : 'Depósitos recurrentes (ahorro programado)'}
      >
        {kind === 'fixed'
          ? 'Contratación, activación, cálculo y abono de intereses, cancelación anticipada con penalización y cierre al vencimiento.'
          : 'Cuotas periódicas con calendario, cambios de cuota, intereses, cancelación anticipada y cierre al vencimiento.'}
      </PageHeader>
      {kind === 'fixed' && <Simulator />}
      <AccountList kind={kind} />
    </>
  );
}
