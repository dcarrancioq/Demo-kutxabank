import { reqForField } from '@f08/shared';
import { useState, type FormEvent, type ReactNode } from 'react';
import type { z } from 'zod';
import { ApiErr } from '../lib/api';
import { Button, ReqChip, cx } from './ui';

export type Opt = { id: number | string; label: string };
export type FieldDef = {
  name: string;
  label: string;
  kind: 'text' | 'number' | 'select' | 'bool' | 'date' | 'multi' | 'textarea' | 'rows';
  options?: Opt[];
  optionsFor?: (v: Values) => Opt[];
  columns?: FieldDef[];
  section?: string;
  span?: 1 | 2 | 3;
  help?: string;
  step?: string;
  hidden?: (v: Values) => boolean;
};
export type Values = Record<string, unknown>;
type Errors = Record<string, { message: string; code?: string; requirementId?: string }>;

const toForm = (f: FieldDef, v: unknown): unknown => {
  if (f.kind === 'bool') return Boolean(v);
  if (f.kind === 'multi') return Array.isArray(v) ? v : [];
  if (f.kind === 'rows')
    return (Array.isArray(v) ? v : []).map((r: Values): Values =>
      Object.fromEntries((f.columns ?? []).map((c): [string, unknown] => [c.name, toForm(c, r[c.name])])),
    );
  return v == null ? '' : String(v);
};

export function buildPayload(fields: FieldDef[], values: Values, mode: 'create' | 'edit') {
  const out: Values = {};
  for (const f of fields) {
    if (f.hidden?.(values)) {
      if (mode === 'edit') out[f.name] = null;
      continue;
    }
    const raw = values[f.name];
    let v: unknown = raw;
    if (f.kind === 'rows') v = (raw as Values[]).map((r) => buildPayload(f.columns ?? [], r, 'create'));
    else if (f.kind === 'number') v = raw === '' ? null : Number(raw);
    else if (f.kind === 'select') {
      const o = (f.optionsFor?.(values) ?? f.options)?.find((x) => String(x.id) === String(raw));
      v = raw === '' || !o ? null : o.id;
    } else if (f.kind === 'text' || f.kind === 'textarea' || f.kind === 'date') v = raw === '' ? null : raw;
    if (v === null && mode === 'create') continue;
    out[f.name] = v;
  }
  return out;
}

export function ResourceForm({
  resource,
  fields,
  initial = {},
  schema,
  mode,
  onSubmit,
  onCancel,
  submitLabel = 'Guardar',
  extra,
  transform,
}: {
  resource: string;
  fields: FieldDef[];
  initial?: Values;
  schema?: z.ZodType;
  mode: 'create' | 'edit';
  onSubmit: (payload: Values) => Promise<void>;
  onCancel: () => void;
  submitLabel?: string;
  extra?: (values: Values) => ReactNode;
  transform?: (payload: Values) => Values;
}) {
  const [values, setValues] = useState<Values>(() =>
    Object.fromEntries(fields.map((f) => [f.name, toForm(f, initial[f.name])])),
  );
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const set = (k: string, v: unknown) => setValues((s) => ({ ...s, [k]: v }));

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const built = buildPayload(fields, values, mode);
    const payload = transform ? transform(built) : built;
    const next: Errors = {};
    if (schema) {
      const r = schema.safeParse(mode === 'edit' ? { ...initial, ...payload } : payload);
      if (!r.success)
        for (const i of r.error.issues) {
          const k = String(i.path[0] ?? '_');
          next[k] ??= {
            message: i.message,
            code: (i as { params?: { code?: string } }).params?.code,
            requirementId: reqForField(resource, k),
          };
        }
    }
    setErrors(next);
    setBanner(
      Object.keys(next).length
        ? 'Revisa los campos marcados: la validación compartida (Zod) ha detectado errores.'
        : null,
    );
    if (Object.keys(next).length) return;
    setBusy(true);
    try {
      await onSubmit(payload);
    } catch (err) {
      if (err instanceof ApiErr) {
        const e2: Errors = {};
        for (const p of err.body.errors ?? [])
          e2[p.parameterName] = {
            message: p.defaultUserMessage,
            code: p.userMessageGlobalisationCode,
            requirementId: p.requirementId,
          };
        setErrors(e2);
        setBanner(`${err.body.defaultUserMessage} · ${err.body.userMessageGlobalisationCode}`);
      } else setBanner(String(err));
    } finally {
      setBusy(false);
    }
  };

  const sections = [...new Set(fields.map((f) => f.section ?? 'General'))];
  return (
    <form onSubmit={submit} noValidate className="space-y-6" data-testid={`form-${resource}`}>
      {banner && (
        <div
          role="alert"
          className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          {banner}
          {errors._ && <p className="mt-1 text-xs">{errors._.message}</p>}
        </div>
      )}
      {sections.map((s) => (
        <fieldset key={s} className="rounded-xl border border-slate-200 p-4">
          <legend className="px-2 text-xs font-bold tracking-wider text-indigo-600 uppercase">{s}</legend>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {fields
              .filter((f) => (f.section ?? 'General') === s && !f.hidden?.(values))
              .map((f) => {
                const err = errors[f.name];
                const req = reqForField(resource, f.name);
                const id = `${resource}-${f.name}`;
                const span = f.span === 3 ? 'sm:col-span-3' : f.span === 2 ? 'sm:col-span-2' : '';
                return (
                  <div key={f.name} className={span}>
                    {f.kind === 'bool' ? (
                      <div className="mt-5 flex items-center gap-2 text-sm font-medium text-slate-700">
                        <input
                          id={id}
                          type="checkbox"
                          className="h-4 w-4 rounded accent-indigo-600"
                          checked={Boolean(values[f.name])}
                          onChange={(e) => set(f.name, e.target.checked)}
                        />
                        <label htmlFor={id} className="cursor-pointer">
                          {f.label}
                        </label>
                        {req && <ReqChip id={req} />}
                      </div>
                    ) : (
                      <>
                        <div className="label">
                          <label htmlFor={id}>{f.label}</label>
                          {req && <ReqChip id={req} />}
                        </div>
                        {f.kind === 'select' ? (
                          <select
                            id={id}
                            className={cx('input', err && 'input-error')}
                            value={String(values[f.name])}
                            onChange={(e) => set(f.name, e.target.value)}
                          >
                            <option value="">—</option>
                            {(f.optionsFor?.(values) ?? f.options)?.map((o) => (
                              <option key={o.id} value={String(o.id)}>
                                {o.label}
                              </option>
                            ))}
                          </select>
                        ) : f.kind === 'multi' ? (
                          <div className="flex flex-wrap gap-1.5 rounded-lg border border-slate-200 p-2">
                            {f.options?.map((o) => {
                              const on = (values[f.name] as (number | string)[]).includes(o.id);
                              return (
                                <button
                                  type="button"
                                  key={o.id}
                                  aria-pressed={on}
                                  onClick={() =>
                                    set(
                                      f.name,
                                      on
                                        ? (values[f.name] as Opt['id'][]).filter((x) => x !== o.id)
                                        : [...(values[f.name] as Opt['id'][]), o.id],
                                    )
                                  }
                                  className={cx(
                                    'rounded-full px-2.5 py-1 text-xs font-semibold ring-1 transition',
                                    on
                                      ? 'bg-indigo-600 text-white ring-indigo-600'
                                      : 'bg-white text-slate-600 ring-slate-200 hover:ring-indigo-300',
                                  )}
                                >
                                  {o.label}
                                </button>
                              );
                            })}
                            {!f.options?.length && (
                              <span className="text-xs text-slate-400">Sin opciones disponibles</span>
                            )}
                          </div>
                        ) : f.kind === 'rows' ? (
                          <RowsEditor
                            field={f}
                            rows={values[f.name] as Values[]}
                            onChange={(rows) => set(f.name, rows)}
                          />
                        ) : f.kind === 'textarea' ? (
                          <textarea
                            id={id}
                            rows={2}
                            className={cx('input', err && 'input-error')}
                            value={String(values[f.name])}
                            onChange={(e) => set(f.name, e.target.value)}
                          />
                        ) : (
                          <input
                            id={id}
                            type={f.kind === 'number' ? 'number' : f.kind === 'date' ? 'date' : 'text'}
                            step={f.step ?? 'any'}
                            className={cx('input', err && 'input-error')}
                            value={String(values[f.name])}
                            onChange={(e) => set(f.name, e.target.value)}
                          />
                        )}
                      </>
                    )}
                    {f.help && !err && <p className="mt-1 text-[11px] text-slate-500">{f.help}</p>}
                    {err && (
                      <p className="mt-1 text-[11px] text-rose-600" data-testid={`error-${f.name}`}>
                        {err.message}
                        {err.code && <span className="ml-1 font-mono opacity-70">[{err.code}]</span>}
                      </p>
                    )}
                  </div>
                );
              })}
          </div>
        </fieldset>
      ))}
      {extra?.(values)}
      <div className="sticky bottom-0 -mx-6 flex justify-end gap-2 border-t border-slate-100 bg-white/95 px-6 py-4 backdrop-blur">
        <Button type="button" variant="ghost" onClick={onCancel}>
          Cancelar
        </Button>
        <Button type="submit" icon="check" disabled={busy}>
          {busy ? 'Guardando…' : submitLabel}
        </Button>
      </div>
    </form>
  );
}

function RowsEditor({
  field,
  rows,
  onChange,
}: {
  field: FieldDef;
  rows: Values[];
  onChange: (rows: Values[]) => void;
}) {
  const cols = field.columns ?? [];
  const blank = () => Object.fromEntries(cols.map((c) => [c.name, toForm(c, undefined)]));
  const update = (i: number, k: string, v: unknown) =>
    onChange(rows.map((r, j) => (j === i ? { ...r, [k]: v } : r)));
  return (
    <div
      className="space-y-2 rounded-lg border border-slate-200 bg-slate-50/50 p-2"
      data-testid={`rows-${field.name}`}
    >
      {rows.map((r, i) => (
        <div key={i} className="flex items-end gap-2">
          {cols.map((c) => (
            <label key={c.name} className="min-w-0 flex-1">
              {i === 0 && <span className="label">{c.label}</span>}
              {c.kind === 'bool' ? (
                <input
                  type="checkbox"
                  aria-label={c.label}
                  className="m-2.5 h-4 w-4 accent-indigo-600"
                  checked={Boolean(r[c.name])}
                  onChange={(e) => update(i, c.name, e.target.checked)}
                />
              ) : c.kind === 'select' ? (
                <select
                  aria-label={c.label}
                  className="input"
                  value={String(r[c.name])}
                  onChange={(e) => update(i, c.name, e.target.value)}
                >
                  <option value="">—</option>
                  {c.options?.map((o) => (
                    <option key={o.id} value={String(o.id)}>
                      {o.label}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  aria-label={c.label}
                  type={c.kind === 'number' ? 'number' : c.kind === 'date' ? 'date' : 'text'}
                  step="any"
                  className="input"
                  value={String(r[c.name])}
                  onChange={(e) => update(i, c.name, e.target.value)}
                />
              )}
            </label>
          ))}
          <button
            type="button"
            aria-label="Quitar fila"
            className="mb-1 rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
            onClick={() => onChange(rows.filter((_, j) => j !== i))}
          >
            ✕
          </button>
        </div>
      ))}
      <button
        type="button"
        className="text-xs font-semibold text-indigo-600 hover:text-indigo-800"
        onClick={() => onChange([...rows, blank()])}
      >
        + Añadir fila
      </button>
    </div>
  );
}
