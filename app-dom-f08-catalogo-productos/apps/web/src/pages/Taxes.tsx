import { TaxComponentInput, TaxComponentUpdate, TaxGroupInput, labelOf, type EnumOption } from '@f08/shared';
import { useState } from 'react';
import { Crud } from '../components/Crud';
import type { FieldDef } from '../components/Form';
import { useToast } from '../components/toast';
import { Badge, Button, Field, Loading, PageHeader, Tabs } from '../components/ui';
import { api } from '../lib/api';
import { date, pct } from '../lib/format';
import { useApi } from '../lib/useApi';

type Component = {
  id: number;
  name: string;
  percentage: number;
  startDate: string;
  debitAccountType: number | null;
  creditAccountType: number | null;
  debitAccountId: number | null;
  creditAccountId: number | null;
  history: { id: number; percentage: number; startDate: string; endDate: string }[];
} & Record<string, unknown>;
type Group = {
  id: number;
  name: string;
  mappings: {
    id: number;
    taxComponentId: number;
    startDate: string;
    endDate: string | null;
    taxComponent: { name: string; percentage: number };
  }[];
} & Record<string, unknown>;

const tomorrow = () => new Date(Date.now() + 864e5).toISOString().slice(0, 10);

export function TaxesPage() {
  const { data: t } = useApi<{ glAccountTypeOptions: EnumOption[] }>('/v1/taxes/component/template');
  const { data: comps, reload } = useApi<Component[]>('/v1/taxes/component');
  const [tab, setTab] = useState<'components' | 'groups'>('components');
  const toast = useToast();
  if (!t || !comps) return <Loading />;
  const gl = t.glAccountTypeOptions;
  const compFields: FieldDef[] = [
    { name: 'name', label: 'Nombre', kind: 'text', span: 2 },
    { name: 'percentage', label: 'Porcentaje', kind: 'number' },
    {
      name: 'startDate',
      label: 'Inicio de vigencia',
      kind: 'date',
      help: 'Por defecto hoy; no puede ser anterior a hoy',
    },
    {
      name: 'debitAccountType',
      label: 'Tipo cuenta débito',
      kind: 'select',
      options: gl,
      section: 'Contabilidad',
    },
    { name: 'debitAccountId', label: 'Cuenta débito (id GL)', kind: 'number', section: 'Contabilidad' },
    {
      name: 'creditAccountType',
      label: 'Tipo cuenta crédito',
      kind: 'select',
      options: gl,
      section: 'Contabilidad',
    },
    { name: 'creditAccountId', label: 'Cuenta crédito (id GL)', kind: 'number', section: 'Contabilidad' },
  ];
  const editComp: FieldDef[] = [
    { name: 'name', label: 'Nombre', kind: 'text', span: 3 },
    { name: 'percentage', label: 'Nuevo porcentaje', kind: 'number' },
    {
      name: 'startDate',
      label: 'Vigencia del nuevo porcentaje',
      kind: 'date',
      help: 'Posterior a la vigencia actual; el porcentaje anterior pasa al histórico',
    },
  ];
  const groupFields: FieldDef[] = [
    { name: 'name', label: 'Nombre', kind: 'text', span: 3 },
    {
      name: 'taxComponents',
      label: 'Componentes',
      kind: 'multi',
      options: comps.map((c) => ({ id: c.id, label: `${c.name} (${pct(c.percentage)})` })),
      span: 3,
    },
  ];
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-004 · APP-013"
        title="Impuestos"
        description="Componentes de impuesto con vigencia e histórico de porcentajes, y grupos de impuestos que los combinan con fechas de inicio y fin por asociación."
        reqs={[
          'DOM-F08-FR-004',
          'APP-013-VAL-0025',
          'APP-013-VAL-0044',
          'APP-013-VAL-0048',
          'APP-013-VAL-0054',
          'APP-013-VAL-0059',
        ]}
      />
      <Tabs
        value={tab}
        onChange={setTab}
        items={[
          { id: 'components', label: 'Componentes', count: comps.length },
          { id: 'groups', label: 'Grupos' },
        ]}
      />
      {tab === 'components' ? (
        <Crud<Component>
          testId="tax-components"
          resource="taxComponent"
          title="Componentes de impuesto"
          listUrl="/v1/taxes/component"
          itemUrl={(r) => `/v1/taxes/component/${r.id}`}
          newLabel="Nuevo componente"
          fields={compFields}
          editFields={editComp}
          schema={TaxComponentInput}
          editSchema={TaxComponentUpdate}
          onChanged={reload}
          toInitial={(r) => ({ name: r.name, percentage: r.percentage })}
          columns={[
            {
              key: 'name',
              label: 'Componente',
              render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
            },
            {
              key: 'pct',
              label: 'Porcentaje',
              align: 'right',
              render: (r) => <b className="text-lg">{pct(r.percentage)}</b>,
            },
            { key: 'start', label: 'Vigente desde', render: (r) => date(r.startDate) },
            {
              key: 'gl',
              label: 'Contabilización',
              render: (r) => (
                <span className="text-xs">
                  {r.creditAccountType
                    ? `Crédito ${labelOf(gl, r.creditAccountType)} #${r.creditAccountId}`
                    : r.debitAccountType
                      ? `Débito ${labelOf(gl, r.debitAccountType)} #${r.debitAccountId}`
                      : '—'}
                </span>
              ),
            },
            {
              key: 'hist',
              label: 'Histórico',
              render: (r) =>
                r.history.length ? <Badge tone="violet">{r.history.length} cambio(s)</Badge> : '—',
            },
          ]}
          detail={(r) => (
            <div className="space-y-5">
              <dl className="grid grid-cols-3 gap-4">
                <Field label="Porcentaje">{pct(r.percentage)}</Field>
                <Field label="Vigente desde">{date(r.startDate)}</Field>
                <Field label="Cuenta crédito">{r.creditAccountId ?? '—'}</Field>
              </dl>
              <div>
                <h4 className="mb-3 text-sm font-semibold">Línea temporal de porcentajes</h4>
                <ol
                  className="relative space-y-4 border-l-2 border-indigo-100 pl-5"
                  data-testid="tax-history"
                >
                  <li>
                    <span className="absolute -left-[7px] mt-1 h-3 w-3 rounded-full bg-indigo-600 ring-4 ring-indigo-100" />
                    <p className="text-sm font-semibold">
                      {pct(r.percentage)} <Badge tone="green">Vigente</Badge>
                    </p>
                    <p className="text-xs text-slate-500">desde {date(r.startDate)}</p>
                  </li>
                  {[...r.history].reverse().map((h) => (
                    <li key={h.id}>
                      <span className="absolute -left-[6px] mt-1 h-2.5 w-2.5 rounded-full bg-slate-300" />
                      <p className="text-sm font-semibold text-slate-600">{pct(h.percentage)}</p>
                      <p className="text-xs text-slate-500">
                        {date(h.startDate)} → {date(h.endDate)}
                      </p>
                    </li>
                  ))}
                </ol>
              </div>
            </div>
          )}
        />
      ) : (
        <Crud<Group>
          testId="tax-groups"
          resource="taxGroup"
          title="Grupos de impuestos"
          listUrl="/v1/taxes/group"
          itemUrl={(r) => `/v1/taxes/group/${r.id}`}
          newLabel="Nuevo grupo"
          fields={groupFields}
          schema={TaxGroupInput}
          transform={(v, row) => ({
            ...v,
            taxComponents: ((v.taxComponents as number[] | undefined) ?? []).map((taxComponentId) => {
              const existing = row?.mappings.find((m) => m.taxComponentId === taxComponentId && !m.endDate);
              return existing ? { id: existing.id, taxComponentId } : { taxComponentId };
            }),
          })}
          toInitial={(r) => ({
            name: r.name,
            taxComponents: r.mappings.filter((m) => !m.endDate).map((m) => m.taxComponentId),
          })}
          columns={[
            {
              key: 'name',
              label: 'Grupo',
              render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
            },
            {
              key: 'comps',
              label: 'Componentes',
              render: (r) => (
                <div className="flex flex-wrap gap-1">
                  {r.mappings.map((m) => (
                    <Badge key={m.id} tone={m.endDate ? 'slate' : 'rose'}>
                      {m.taxComponent.name} {pct(m.taxComponent.percentage)}
                    </Badge>
                  ))}
                </div>
              ),
            },
            {
              key: 'total',
              label: 'Carga total vigente',
              align: 'right',
              render: (r) => (
                <b>
                  {pct(
                    r.mappings.filter((m) => !m.endDate).reduce((s, m) => s + m.taxComponent.percentage, 0),
                  )}
                </b>
              ),
            },
          ]}
          detail={(r, reloadGroups) => (
            <ul className="space-y-2">
              {r.mappings.map((m) => (
                <li
                  key={m.id}
                  className="flex items-center justify-between rounded-xl border border-slate-200 px-4 py-3"
                >
                  <div>
                    <p className="font-medium">
                      {m.taxComponent.name} · {pct(m.taxComponent.percentage)}
                    </p>
                    <p className="text-xs text-slate-500">
                      {date(m.startDate)} → {date(m.endDate)}
                    </p>
                  </div>
                  {!m.endDate && (
                    <Button
                      variant="danger"
                      onClick={async () => {
                        try {
                          await api('PUT', `/v1/taxes/group/${r.id}`, {
                            taxComponents: [
                              { id: m.id, taxComponentId: m.taxComponentId, endDate: tomorrow() },
                            ],
                          });
                          toast({
                            tone: 'ok',
                            title: 'Asociación finalizada',
                            detail: `Fin de vigencia ${tomorrow()}`,
                          });
                          reloadGroups();
                        } catch (e) {
                          toast({
                            tone: 'error',
                            title: 'No se puede finalizar',
                            detail: (e as Error).message,
                          });
                        }
                      }}
                    >
                      Finalizar
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          )}
        />
      )}
    </div>
  );
}
