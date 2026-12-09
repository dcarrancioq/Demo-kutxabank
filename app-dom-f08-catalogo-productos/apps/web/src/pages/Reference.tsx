import { AccountNumberFormatInput, AccountNumberFormatUpdate, labelOf, type EnumOption } from '@f08/shared';
import { useState } from 'react';
import { Crud } from '../components/Crud';
import { Badge, Field, Loading, PageHeader, Tabs } from '../components/ui';
import { useApi } from '../lib/useApi';

type Fund = { id: number; name: string; externalId: string | null } & Record<string, unknown>;
type Anf = { id: number; accountType: number; prefixType: number; prefixCharacter: string | null } & Record<
  string,
  unknown
>;
type T = { accountTypeOptions: EnumOption[]; prefixTypeOptions: Record<string, EnumOption[]> };

const example = (f: Anf, t: T) => {
  const prefix =
    f.prefixType === 1
      ? 'OFICINA'
      : f.prefixType === 401
        ? (f.prefixCharacter ?? '')
        : labelOf(Object.values(t.prefixTypeOptions).flat(), f.prefixType).toUpperCase().slice(0, 4);
  return `${prefix}000000123`;
};

export function ReferencePage() {
  const [tab, setTab] = useState<'funds' | 'anf'>('funds');
  const { data: t } = useApi<T>('/v1/accountnumberformats/template');
  if (!t) return <Loading />;
  const allPrefixes = Object.values(t.prefixTypeOptions)
    .flat()
    .filter((p, i, a) => a.findIndex((x) => x.id === p.id) === i);
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="DOM-F08-FR-008 · FR-009 · APP-001 · APP-013"
        title="Fondos y numeración de cuentas"
        description="Fondos de financiación asignables a productos y formatos de número de cuenta por tipo de entidad (prefijo de oficina, de tipo de cliente, de nombre corto de producto o libre)."
        reqs={['DOM-F08-FR-008', 'DOM-F08-FR-009', 'APP-013-VAL-0012', 'APP-013-ERR-0027']}
      />
      <Tabs
        value={tab}
        onChange={setTab}
        items={[
          { id: 'funds', label: 'Fondos' },
          { id: 'anf', label: 'Formatos de número de cuenta' },
        ]}
      />
      {tab === 'funds' ? (
        <Crud<Fund>
          testId="funds"
          resource="fund"
          title="Fondos"
          listUrl="/v1/funds"
          itemUrl={(r) => `/v1/funds/${r.id}`}
          newLabel="Nuevo fondo"
          fields={[
            { name: 'name', label: 'Nombre', kind: 'text', span: 2 },
            { name: 'externalId', label: 'Identificador externo', kind: 'text' },
          ]}
          columns={[
            {
              key: 'name',
              label: 'Fondo',
              render: (r) => <span className="font-semibold text-slate-900">{r.name}</span>,
            },
            {
              key: 'externalId',
              label: 'Identificador externo',
              render: (r) => <span className="font-mono text-xs">{r.externalId ?? '—'}</span>,
            },
          ]}
          detail={(r) => (
            <dl className="grid grid-cols-2 gap-4">
              <Field label="Nombre">{r.name}</Field>
              <Field label="Identificador externo">{r.externalId ?? '—'}</Field>
            </dl>
          )}
        />
      ) : (
        <Crud<Anf>
          testId="account-number-formats"
          resource="accountNumberFormat"
          title="Formatos de número de cuenta"
          listUrl="/v1/accountnumberformats"
          itemUrl={(r) => `/v1/accountnumberformats/${r.id}`}
          deleteUrl={(r) => `/v1/accountnumberformats/${r.id}`}
          newLabel="Nuevo formato"
          schema={AccountNumberFormatInput}
          editSchema={AccountNumberFormatUpdate}
          drawerTitle={(r) => labelOf(t.accountTypeOptions, r.accountType)}
          fields={[
            { name: 'accountType', label: 'Tipo de cuenta', kind: 'select', options: t.accountTypeOptions },
            {
              name: 'prefixType',
              label: 'Prefijo',
              kind: 'select',
              optionsFor: (v) => t.prefixTypeOptions[String(v.accountType)] ?? allPrefixes,
              help: 'Prefijos admitidos según el tipo de cuenta',
            },
            {
              name: 'prefixCharacter',
              label: 'Prefijo libre',
              kind: 'text',
              hidden: (v) => String(v.prefixType) !== '401',
            },
          ]}
          columns={[
            {
              key: 'type',
              label: 'Tipo de cuenta',
              render: (r) => (
                <span className="font-semibold text-slate-900">
                  {labelOf(t.accountTypeOptions, r.accountType)}
                </span>
              ),
            },
            {
              key: 'prefix',
              label: 'Prefijo',
              render: (r) => <Badge tone="indigo">{labelOf(allPrefixes, r.prefixType)}</Badge>,
            },
            { key: 'char', label: 'Prefijo libre', render: (r) => r.prefixCharacter ?? '—' },
            {
              key: 'example',
              label: 'Ejemplo ilustrativo',
              render: (r) => (
                <code className="rounded bg-slate-100 px-2 py-0.5 text-xs">{example(r, t)}</code>
              ),
            },
          ]}
          detail={(r) => (
            <dl className="grid grid-cols-3 gap-4">
              <Field label="Tipo de cuenta">{labelOf(t.accountTypeOptions, r.accountType)}</Field>
              <Field label="Prefijo">{labelOf(allPrefixes, r.prefixType)}</Field>
              <Field label="Prefijo libre">{r.prefixCharacter ?? '—'}</Field>
            </dl>
          )}
        />
      )}
    </div>
  );
}
