import { useMemo, useState, type FormEvent } from 'react';
import { ApiErr, DF, apiDate, post, todayIso } from '../lib/api';
import { useApi } from '../lib/useApi';
import { KIND_LABEL, KIND_PATH, items, productName, type Kind } from '../lib/data';
import { date, money } from '../lib/format';
import type { Account, Paged, Product } from '../lib/types';
import { AccountDetail } from './AccountDetail';
import { useToast } from './toast';
import { Card, Empty, Field, Loading, Modal, StatusBadge } from './ui';

const PRODUCT_PATH: Record<Kind, string> = {
  savings: 'savingsproducts',
  fixed: 'fixeddepositproducts',
  recurring: 'recurringdepositproducts',
};

function NewAccount({
  kind,
  onClose,
  onDone,
}: {
  kind: Kind;
  onClose: () => void;
  onDone: (id: number) => void;
}) {
  const toast = useToast();
  const clients = useApi<Paged<{ id: number; displayName: string; active: boolean }>>('/v1/clients');
  const products = useApi<Product[]>(`/v1/${PRODUCT_PATH[kind]}`);
  const [v, setV] = useState<Record<string, string>>({
    submittedOnDate: todayIso(),
    depositAmount: '5000',
    depositPeriod: '12',
    mandatoryRecommendedDepositAmount: '100',
    expectedFirstDepositOnDate: todayIso(),
  });
  const set = (k: string) => (e: { target: { value: string } }) => setV({ ...v, [k]: e.target.value });
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const body: Record<string, unknown> = {
      clientId: Number(v.clientId),
      productId: Number(v.productId),
      submittedOnDate: apiDate(v.submittedOnDate),
      ...DF,
    };
    if (v.externalId) body.externalId = v.externalId;
    if (kind === 'fixed')
      Object.assign(body, {
        depositAmount: Number(v.depositAmount),
        depositPeriod: Number(v.depositPeriod),
        depositPeriodFrequencyId: 2,
      });
    if (kind === 'recurring')
      Object.assign(body, {
        mandatoryRecommendedDepositAmount: Number(v.mandatoryRecommendedDepositAmount),
        depositPeriod: Number(v.depositPeriod),
        depositPeriodFrequencyId: 2,
        recurringFrequency: 1,
        recurringFrequencyType: 2,
        isCalendarInherited: false,
        expectedFirstDepositOnDate: apiDate(v.expectedFirstDepositOnDate),
      });
    try {
      const r = await post(`/v1/${KIND_PATH[kind]}`, body);
      toast({
        kind: 'ok',
        text: `Solicitud registrada (${KIND_LABEL[kind]} ${r.savingsId ?? r.resourceId})`,
      });
      onDone(Number(r.savingsId ?? r.resourceId));
    } catch (err) {
      const x = err as ApiErr;
      toast({ kind: 'error', text: x.message, detail: x.codes?.join(' · ') });
    }
  };
  return (
    <Modal title={`Nueva solicitud · ${KIND_LABEL[kind]}`} onClose={onClose}>
      <form onSubmit={submit} className="grid gap-4 md:grid-cols-2">
        <Field label="Titular">
          <select required className="kb-input" value={v.clientId ?? ''} onChange={set('clientId')}>
            <option value="">Selecciona…</option>
            {items(clients.data).map((c) => (
              <option key={c.id} value={c.id}>
                {c.displayName}
                {c.active ? '' : ' (pendiente)'}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Producto">
          <select required className="kb-input" value={v.productId ?? ''} onChange={set('productId')}>
            <option value="">Selecciona…</option>
            {(products.data ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Fecha de solicitud">
          <input
            className="kb-input"
            type="date"
            value={v.submittedOnDate}
            onChange={set('submittedOnDate')}
          />
        </Field>
        <Field label="Referencia externa">
          <input className="kb-input" value={v.externalId ?? ''} onChange={set('externalId')} />
        </Field>
        {kind === 'fixed' && (
          <Field label="Importe a depositar (EUR)">
            <input
              className="kb-input"
              type="number"
              value={v.depositAmount}
              onChange={set('depositAmount')}
            />
          </Field>
        )}
        {kind === 'recurring' && (
          <Field label="Cuota mensual (EUR)">
            <input
              className="kb-input"
              type="number"
              value={v.mandatoryRecommendedDepositAmount}
              onChange={set('mandatoryRecommendedDepositAmount')}
            />
          </Field>
        )}
        {kind !== 'savings' && (
          <Field label="Plazo (meses)">
            <input
              className="kb-input"
              type="number"
              value={v.depositPeriod}
              onChange={set('depositPeriod')}
            />
          </Field>
        )}
        {kind === 'recurring' && (
          <Field label="Primera cuota">
            <input
              className="kb-input"
              type="date"
              value={v.expectedFirstDepositOnDate}
              onChange={set('expectedFirstDepositOnDate')}
            />
          </Field>
        )}
        <div className="flex justify-end gap-2 md:col-span-2">
          <button type="button" className="kb-btn-ghost" onClick={onClose}>
            Cancelar
          </button>
          <button className="kb-btn-primary">Registrar solicitud</button>
        </div>
      </form>
    </Modal>
  );
}

export function AccountList({ kind }: { kind: Kind }) {
  const list = useApi<Account[] | Paged<Account>>(
    `/v1/${KIND_PATH[kind]}${kind === 'savings' ? '?limit=500' : ''}`,
  );
  const [sel, setSel] = useState<number | null>(null);
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('all');
  const [creating, setCreating] = useState(false);
  const rows = useMemo(
    () =>
      items(list.data).filter(
        (a) =>
          (status === 'all' || String(a.status.id) === status) &&
          `${a.accountNo} ${a.clientName ?? ''} ${productName(a)} ${a.externalId ?? ''}`
            .toLowerCase()
            .includes(q.toLowerCase()),
      ),
    [list.data, q, status],
  );
  return (
    <div className="grid gap-6 xl:grid-cols-[420px_1fr]">
      <Card
        title={`${rows.length} ${kind === 'savings' ? 'cuentas' : 'depósitos'}`}
        action={
          <button className="kb-btn-primary" onClick={() => setCreating(true)}>
            Nueva solicitud
          </button>
        }
      >
        <div className="mb-3 flex gap-2">
          <input
            className="kb-input"
            placeholder="Buscar por cuenta, titular o producto"
            aria-label="Buscar"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <select
            className="kb-input w-40"
            aria-label="Estado"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="all">Todos</option>
            <option value="100">Pendientes</option>
            <option value="200">Aprobadas</option>
            <option value="300">Activas</option>
            <option value="600">Cerradas</option>
            <option value="800">Vencidas</option>
          </select>
        </div>
        {list.loading ? (
          <Loading />
        ) : rows.length === 0 ? (
          <Empty>No hay resultados</Empty>
        ) : (
          <ul className="max-h-[70vh] divide-y divide-line overflow-y-auto" aria-label="Listado de cuentas">
            {rows.map((a) => (
              <li key={a.id}>
                <button
                  onClick={() => setSel(a.id)}
                  className={`flex w-full items-center justify-between gap-3 rounded-xl px-3 py-3 text-left transition ${sel === a.id ? 'bg-kb-50 ring-1 ring-kb-100' : 'hover:bg-paper'}`}
                >
                  <span>
                    <span className="block text-sm font-semibold">{a.clientName ?? a.groupName ?? '—'}</span>
                    <span className="block text-xs text-mute">
                      {productName(a)} · <span className="font-mono">{a.accountNo}</span>
                    </span>
                    <span className="mt-1 block">
                      <StatusBadge status={a.status} />
                    </span>
                  </span>
                  <span className="text-right">
                    <span className="block font-semibold tabular-nums">
                      {money(a.summary?.accountBalance)}
                    </span>
                    {a.maturityDate && (
                      <span className="text-xs text-mute">vence {date(a.maturityDate)}</span>
                    )}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </Card>
      <div>
        {sel ? (
          <AccountDetail key={sel} id={sel} kind={kind} onChanged={list.reload} />
        ) : (
          <Empty>Selecciona una cuenta para ver su posición, movimientos y operaciones.</Empty>
        )}
      </div>
      {creating && (
        <NewAccount
          kind={kind}
          onClose={() => setCreating(false)}
          onDone={(id) => (setCreating(false), list.reload(), setSel(id))}
        />
      )}
    </div>
  );
}
