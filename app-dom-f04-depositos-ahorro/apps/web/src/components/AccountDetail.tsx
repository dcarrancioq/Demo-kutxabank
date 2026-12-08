import { useState, type FormEvent } from 'react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { ApiErr, DF, apiDate, post, todayIso } from '../lib/api';
import { useApi } from '../lib/useApi';
import { KIND_LABEL, KIND_PATH, productName, type Kind } from '../lib/data';
import { date, isoOf, money, pct, txLabel } from '../lib/format';
import type { Account } from '../lib/types';
import { useToast } from './toast';
import { Badge, Card, Empty, Field, Loading, Modal, StatusBadge, Tabs } from './ui';

type F = {
  key: string;
  label: string;
  type: 'date' | 'number' | 'text' | 'select';
  options?: [number, string][];
  value?: string | number;
};
type Action = {
  id: string;
  label: string;
  tone?: 'primary' | 'ghost';
  url: (k: Kind, id: number) => string;
  fields: F[];
  danger?: boolean;
};

const cmd = (c: string) => (k: Kind, id: number) => `/v1/${KIND_PATH[k]}/${id}?command=${c}`;
const tx = (c: string) => (k: Kind, id: number) => `/v1/${KIND_PATH[k]}/${id}/transactions?command=${c}`;
const d = (key: string, label = 'Fecha'): F => ({ key, label, type: 'date', value: todayIso() });
const amount: F = { key: 'transactionAmount', label: 'Importe (EUR)', type: 'number' };
const pay: F = { key: 'paymentTypeId', label: 'Tipo de pago', type: 'select', options: [] };
const closure: F = {
  key: 'onAccountClosureId',
  label: 'Destino del saldo',
  type: 'select',
  options: [
    [100, 'Retirar el depósito'],
    [200, 'Traspasar a cuenta de ahorro'],
  ],
  value: 100,
};

function actionsFor(a: Account, kind: Kind): Action[] {
  const s = a.status.id;
  const out: Action[] = [];
  if (s === 100)
    out.push(
      {
        id: 'approve',
        label: 'Aprobar',
        tone: 'primary',
        url: cmd('approve'),
        fields: [d('approvedOnDate', 'Fecha de aprobación')],
      },
      {
        id: 'reject',
        label: 'Rechazar',
        url: cmd('reject'),
        fields: [d('rejectedOnDate', 'Fecha de rechazo')],
        danger: true,
      },
      {
        id: 'withdrawnByApplicant',
        label: 'Desistimiento',
        url: cmd('withdrawnByApplicant'),
        fields: [d('withdrawnOnDate', 'Fecha de desistimiento')],
      },
    );
  if (s === 200)
    out.push(
      {
        id: 'activate',
        label: 'Activar',
        tone: 'primary',
        url: cmd('activate'),
        fields: [d('activatedOnDate', 'Fecha de activación')],
      },
      { id: 'undoapproval', label: 'Deshacer aprobación', url: cmd('undoapproval'), fields: [] },
    );
  if (s === 300) {
    out.push({
      id: 'deposit',
      label: 'Ingresar',
      tone: 'primary',
      url: tx('deposit'),
      fields: [d('transactionDate'), amount, pay],
    });
    if (kind !== 'fixed')
      out.push({
        id: 'withdrawal',
        label: 'Reintegrar',
        url: tx('withdrawal'),
        fields: [d('transactionDate'), amount, pay],
      });
    out.push(
      { id: 'calculateInterest', label: 'Calcular interés', url: cmd('calculateInterest'), fields: [] },
      { id: 'postInterest', label: 'Abonar interés', url: cmd('postInterest'), fields: [] },
    );
    if (kind === 'savings')
      out.push(
        {
          id: 'holdAmount',
          label: 'Retener importe',
          url: tx('holdAmount'),
          fields: [d('transactionDate'), amount, { key: 'reasonForBlock', label: 'Motivo', type: 'text' }],
        },
        a.subStatus?.block
          ? { id: 'unblock', label: 'Desbloquear', url: cmd('unblock'), fields: [] }
          : {
              id: 'block',
              label: 'Bloquear',
              url: cmd('block'),
              fields: [{ key: 'reasonForBlock', label: 'Motivo del bloqueo', type: 'text' }],
              danger: true,
            },
        a.subStatus?.blockCredit
          ? { id: 'unblockCredit', label: 'Permitir abonos', url: cmd('unblockCredit'), fields: [] }
          : {
              id: 'blockCredit',
              label: 'Bloquear abonos',
              url: cmd('blockCredit'),
              fields: [{ key: 'reasonForBlock', label: 'Motivo', type: 'text' }],
            },
        a.subStatus?.blockDebit
          ? { id: 'unblockDebit', label: 'Permitir cargos', url: cmd('unblockDebit'), fields: [] }
          : {
              id: 'blockDebit',
              label: 'Bloquear cargos',
              url: cmd('blockDebit'),
              fields: [{ key: 'reasonForBlock', label: 'Motivo', type: 'text' }],
            },
        {
          id: 'close',
          label: 'Cancelar cuenta',
          url: cmd('close'),
          fields: [
            d('closedOnDate', 'Fecha de cierre'),
            {
              key: 'withdrawBalance',
              label: 'Retirar saldo',
              type: 'select',
              options: [
                [1, 'Sí'],
                [0, 'No'],
              ],
              value: 1,
            },
            pay,
          ],
          danger: true,
        },
      );
    else
      out.push(
        {
          id: 'calculatePrematureAmount',
          label: 'Simular cancelación',
          url: cmd('calculatePrematureAmount'),
          fields: [d('closedOnDate', 'Fecha de cancelación')],
        },
        {
          id: 'prematureClose',
          label: 'Cancelación anticipada',
          url: cmd('prematureClose'),
          fields: [
            d('closedOnDate', 'Fecha de cancelación'),
            closure,
            { key: 'toSavingsAccountId', label: 'Cuenta de ahorro destino (si traspaso)', type: 'number' },
          ],
          danger: true,
        },
      );
    if (kind === 'recurring')
      out.push({
        id: 'updateDepositAmount',
        label: 'Cambiar cuota',
        url: cmd('updateDepositAmount'),
        fields: [
          { key: 'mandatoryRecommendedDepositAmount', label: 'Nueva cuota (EUR)', type: 'number' },
          d('effectiveDate', 'Fecha efectiva'),
        ],
      });
  }
  if (s === 800)
    out.push({
      id: 'close',
      label: 'Cerrar al vencimiento',
      tone: 'primary',
      url: cmd('close'),
      fields: [
        d('closedOnDate', 'Fecha de cierre'),
        closure,
        { key: 'toSavingsAccountId', label: 'Cuenta de ahorro destino (si traspaso)', type: 'number' },
      ],
    });
  return out;
}

function ActionForm({
  a,
  kind,
  action,
  onDone,
  onClose,
}: {
  a: Account;
  kind: Kind;
  action: Action;
  onDone: () => void;
  onClose: () => void;
}) {
  const toast = useToast();
  const payTypes = useApi<{ id: number; name: string }[]>('/v1/paymenttypes');
  const [vals, setVals] = useState<Record<string, string>>(() =>
    Object.fromEntries(action.fields.map((f) => [f.key, f.value !== undefined ? String(f.value) : ''])),
  );
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    const body: Record<string, unknown> = { ...DF };
    for (const f of action.fields) {
      const v = vals[f.key];
      if (v === '' || v === undefined) continue;
      if (f.key === 'withdrawBalance') body[f.key] = v === '1';
      else body[f.key] = f.type === 'date' ? apiDate(v) : f.type === 'text' ? v : Number(v);
    }
    if (
      !action.fields.some(
        (f) => f.type === 'date' || f.type === 'number' || f.type === 'text' || f.type === 'select',
      )
    ) {
      delete body.dateFormat;
      delete body.locale;
    }
    try {
      const r = await post<Record<string, unknown>>(action.url(kind, a.id), body);
      const ch = (r.changes ?? {}) as Record<string, unknown>;
      toast({
        kind: 'ok',
        text: `${action.label}: operación registrada`,
        detail:
          ch.maturityAmount !== undefined
            ? `Importe a la cancelación: ${money(Number(ch.maturityAmount))}`
            : ch.totalInterestEarned !== undefined
              ? `Interés devengado: ${money(Number(ch.totalInterestEarned))}`
              : undefined,
      });
      onDone();
      onClose();
    } catch (err) {
      const x = err as ApiErr;
      toast({ kind: 'error', text: x.message, detail: x.codes?.join(' · ') });
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title={`${action.label} · ${a.accountNo}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        {action.fields.length === 0 && (
          <p className="text-sm text-mute">La operación se ejecuta con los datos actuales de la cuenta.</p>
        )}
        {action.fields.map((f) => (
          <Field key={f.key} label={f.label}>
            {f.type === 'select' ? (
              <select
                className="kb-input"
                value={vals[f.key]}
                onChange={(e) => setVals({ ...vals, [f.key]: e.target.value })}
              >
                <option value="">—</option>
                {(f.key === 'paymentTypeId'
                  ? (payTypes.data ?? []).map((p) => [p.id, p.name] as [number, string])
                  : (f.options ?? [])
                ).map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            ) : (
              <input
                aria-label={f.label}
                className="kb-input"
                type={f.type === 'text' ? 'text' : f.type}
                step="0.01"
                value={vals[f.key]}
                onChange={(e) => setVals({ ...vals, [f.key]: e.target.value })}
              />
            )}
          </Field>
        ))}
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" className="kb-btn-ghost" onClick={onClose}>
            Cancelar
          </button>
          <button className="kb-btn-primary" disabled={busy}>
            {busy ? 'Enviando…' : 'Confirmar'}
          </button>
        </div>
      </form>
    </Modal>
  );
}

export function AccountDetail({ id, kind, onChanged }: { id: number; kind: Kind; onChanged: () => void }) {
  const { data: a, reload, error } = useApi<Account>(`/v1/${KIND_PATH[kind]}/${id}?associations=all`);
  const [action, setAction] = useState<Action | null>(null);
  const [tab, setTab] = useState<'tx' | 'charges' | 'schedule' | 'rates'>('tx');
  if (error) return <Empty>{error.message}</Empty>;
  if (!a) return <Loading />;
  const txs = [...(a.transactions ?? [])].filter((t) => !t.reversed).reverse();
  const curve = txs.map((t) => ({ d: isoOf(t.date), saldo: t.runningBalance }));
  const done = () => (reload(), onChanged());
  const tabs: ['tx' | 'charges' | 'schedule' | 'rates', string][] = [
    ['tx', 'Movimientos'],
    ['charges', 'Cargos'],
  ];
  if (kind === 'recurring') tabs.push(['schedule', 'Calendario de cuotas']);
  if (kind !== 'savings') tabs.push(['rates', 'Tipo de interés']);
  return (
    <div className="space-y-5">
      <div className="kb-hero rounded-2xl p-6 text-white">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-white/70">
              {KIND_LABEL[kind]} · {productName(a)}
            </p>
            <p className="mt-1 font-mono text-sm text-white/85">
              {a.accountNo}
              {a.externalId ? ` · ${a.externalId}` : ''}
            </p>
            <p className="mt-3 text-4xl font-semibold tabular-nums">{money(a.summary.accountBalance)}</p>
            <p className="text-sm text-white/80">
              Disponible {money(a.summary.availableBalance)} · Retenido {money(a.savingsAmountOnHold)}
            </p>
          </div>
          <div className="flex flex-col items-end gap-2">
            <span className="rounded-full bg-white px-1 py-0.5">
              <StatusBadge status={a.status} />
            </span>
            {a.subStatus && a.subStatus.id !== 0 && <Badge tone="dark">{a.subStatus.value}</Badge>}
            {a.reasonForBlock && <span className="text-xs text-white/80">Motivo: {a.reasonForBlock}</span>}
          </div>
        </div>
        <dl className="mt-5 grid grid-cols-2 gap-4 text-sm md:grid-cols-5">
          <div>
            <dt className="text-white/60">Titular</dt>
            <dd className="font-semibold">{a.clientName ?? a.groupName ?? '—'}</dd>
          </div>
          <div>
            <dt className="text-white/60">TIN nominal</dt>
            <dd className="font-semibold">{pct(a.nominalAnnualInterestRate)}</dd>
          </div>
          <div>
            <dt className="text-white/60">Intereses abonados</dt>
            <dd className="font-semibold">{money(a.summary.totalInterestPosted)}</dd>
          </div>
          {kind !== 'savings' ? (
            <>
              <div>
                <dt className="text-white/60">{kind === 'fixed' ? 'Importe depositado' : 'Cuota'}</dt>
                <dd className="font-semibold">
                  {money(kind === 'fixed' ? a.depositAmount : a.mandatoryRecommendedDepositAmount)}
                </dd>
              </div>
              <div>
                <dt className="text-white/60">Vencimiento</dt>
                <dd className="font-semibold">
                  {date(a.maturityDate)} · {money(a.maturityAmount)}
                </dd>
              </div>
            </>
          ) : (
            <>
              <div>
                <dt className="text-white/60">Gestor</dt>
                <dd className="font-semibold">{a.fieldOfficerName ?? '—'}</dd>
              </div>
              <div>
                <dt className="text-white/60">Alta</dt>
                <dd className="font-semibold">{date(a.timeline.submittedOnDate as number[])}</dd>
              </div>
            </>
          )}
        </dl>
      </div>
      <div className="flex flex-wrap gap-2" aria-label="Operaciones">
        {actionsFor(a, kind).map((x) => (
          <button
            key={x.id}
            className={
              x.tone === 'primary'
                ? 'kb-btn-primary'
                : x.danger
                  ? 'kb-btn-ghost !text-kb-600'
                  : 'kb-btn-ghost'
            }
            onClick={() => setAction(x)}
          >
            {x.label}
          </button>
        ))}
      </div>
      <Tabs value={tab} onChange={setTab} items={tabs} />
      {tab === 'tx' && (
        <Card>
          {curve.length > 1 && (
            <div className="mb-4 h-48">
              <ResponsiveContainer>
                <AreaChart data={curve}>
                  <defs>
                    <linearGradient id="bal" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0" stopColor="#BB120F" stopOpacity={0.35} />
                      <stop offset="1" stopColor="#BB120F" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#eee" />
                  <XAxis dataKey="d" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => money(Number(v))} />
                  <Area type="stepAfter" dataKey="saldo" stroke="#BB120F" strokeWidth={2} fill="url(#bal)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
          {(a.transactions ?? []).length === 0 ? (
            <Empty>Sin movimientos</Empty>
          ) : (
            <table className="kb-table w-full">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Operación</th>
                  <th className="text-right">Importe</th>
                  <th className="text-right">Saldo</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {(a.transactions ?? []).map((t) => (
                  <tr key={t.id} className={t.reversed ? 'opacity-50 line-through' : ''}>
                    <td>{date(t.date)}</td>
                    <td>
                      {txLabel(t.transactionType)}
                      {t.reasonForBlock ? ` · ${t.reasonForBlock}` : ''}
                    </td>
                    <td
                      className={`text-right font-semibold tabular-nums ${t.transactionType.withdrawal ? 'text-kb-600' : ''}`}
                    >
                      {money(t.amount)}
                    </td>
                    <td className="text-right tabular-nums">{money(t.runningBalance)}</td>
                    <td className="text-right">{t.reversed && <Badge>Anulado</Badge>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      )}
      {tab === 'charges' && (
        <Card>
          {(a.charges ?? []).length === 0 ? (
            <Empty>Sin cargos asociados</Empty>
          ) : (
            <table className="kb-table w-full">
              <thead>
                <tr>
                  <th>Cargo</th>
                  <th>Tipo</th>
                  <th>Vencimiento</th>
                  <th className="text-right">Importe</th>
                  <th className="text-right">Pagado</th>
                  <th className="text-right">Pendiente</th>
                  <th>Estado</th>
                </tr>
              </thead>
              <tbody>
                {(a.charges ?? []).map((c) => (
                  <tr key={c.id}>
                    <td className="font-semibold">{c.name}</td>
                    <td>{c.chargeTimeType?.value}</td>
                    <td>{date(c.dueDate)}</td>
                    <td className="text-right tabular-nums">{money(c.amount)}</td>
                    <td className="text-right tabular-nums">{money(c.amountPaid)}</td>
                    <td className="text-right tabular-nums">{money(c.amountOutstanding)}</td>
                    <td>{c.isActive ? <Badge tone="green">Activo</Badge> : <Badge>Inactivo</Badge>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      )}
      {tab === 'schedule' && (
        <Card>
          {(a.schedule?.periods ?? []).length === 0 ? (
            <Empty>El calendario se genera al activar el depósito</Empty>
          ) : (
            <table className="kb-table w-full">
              <thead>
                <tr>
                  <th>Cuota</th>
                  <th>Vence</th>
                  <th className="text-right">Importe</th>
                  <th className="text-right">Ingresado</th>
                  <th className="text-right">Pendiente</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {a.schedule!.periods.map((p) => (
                  <tr key={p.period}>
                    <td>{p.period}</td>
                    <td>{date(p.dueDate)}</td>
                    <td className="text-right tabular-nums">{money(p.depositAmount)}</td>
                    <td className="text-right tabular-nums">{money(p.depositAmountCompleted)}</td>
                    <td className="text-right tabular-nums">{money(p.totalOutstanding)}</td>
                    <td>
                      {p.complete ? (
                        <Badge tone="green">Cubierta</Badge>
                      ) : (
                        <Badge tone="amber">Pendiente</Badge>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      )}
      {tab === 'rates' && (
        <Card
          title="Tabla de tipos aplicada"
          subtitle="Copia de la tabla del producto vigente en la activación"
        >
          {(a.accountChart?.chartSlabs ?? []).length === 0 ? (
            <Empty>Sin tabla de tipos</Empty>
          ) : (
            <table className="kb-table w-full">
              <thead>
                <tr>
                  <th>Desde</th>
                  <th>Hasta</th>
                  <th>Periodo</th>
                  <th className="text-right">TIN</th>
                </tr>
              </thead>
              <tbody>
                {a.accountChart!.chartSlabs.map((s, i) => (
                  <tr key={i}>
                    <td>{s.fromPeriod ?? '—'}</td>
                    <td>{s.toPeriod ?? '—'}</td>
                    <td>{s.periodType?.value}</td>
                    <td className="text-right font-semibold">{pct(s.annualInterestRate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      )}
      {action && (
        <ActionForm a={a} kind={kind} action={action} onDone={done} onClose={() => setAction(null)} />
      )}
    </div>
  );
}
