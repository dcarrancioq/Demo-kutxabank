import { useState, type ReactNode } from 'react';
import type { z } from 'zod';
import { api, type CommandResult } from '../lib/api';
import { useApi } from '../lib/useApi';
import { ResourceForm, type FieldDef, type Values } from './Form';
import { useToast } from './toast';
import { Button, Card, DataTable, Drawer, Search, type Column } from './ui';

type Row = { id: number } & Record<string, unknown>;
export type CrudProps<T extends Row> = {
  resource: string;
  title: string;
  subtitle?: string;
  listUrl: string;
  createUrl?: string;
  itemUrl: (r: T) => string;
  deleteUrl?: (r: T) => string;
  columns: Column<T>[];
  fields: FieldDef[];
  editFields?: FieldDef[];
  schema?: z.ZodType;
  editSchema?: z.ZodType;
  newLabel?: string;
  defaults?: Values;
  toInitial?: (r: T) => Values;
  detail?: (r: T, reload: () => void) => ReactNode;
  drawerTitle?: (r: T) => ReactNode;
  filter?: (r: T, q: string) => boolean;
  header?: (rows: T[]) => ReactNode;
  testId: string;
  wide?: boolean;
  onChanged?: () => void;
  transform?: (payload: Values, row?: T) => Values;
};

export function Crud<T extends Row>(p: CrudProps<T>) {
  const { data, reload } = useApi<T[]>(p.listUrl);
  const [q, setQ] = useState('');
  const [state, setState] = useState<{ mode: 'create' | 'edit' | 'view'; row?: T } | null>(null);
  const toast = useToast();
  const rows = (data ?? []).filter(
    (r) => !q || (p.filter ? p.filter(r, q) : JSON.stringify(r).toLowerCase().includes(q.toLowerCase())),
  );
  const close = () => setState(null);
  const refresh = () => {
    reload();
    p.onChanged?.();
  };

  const save = async (payload: Values) => {
    const create = state?.mode === 'create';
    const r = await api<CommandResult>(
      create ? 'POST' : 'PUT',
      create ? (p.createUrl ?? p.listUrl) : p.itemUrl(state!.row!),
      payload,
    );
    toast({
      tone: 'ok',
      title: create ? `${p.title}: creado (id ${r.resourceId})` : `${p.title}: actualizado`,
      detail: r.changes ? Object.keys(r.changes).join(', ') : undefined,
    });
    close();
    refresh();
  };
  const remove = async (r: T) => {
    try {
      await api('DELETE', p.deleteUrl!(r));
      toast({ tone: 'ok', title: `${p.title}: eliminado` });
      close();
      refresh();
    } catch (e) {
      toast({ tone: 'error', title: 'No se puede eliminar', detail: (e as Error).message });
    }
  };

  return (
    <>
      {p.header?.(data ?? [])}
      <Card
        testId={p.testId}
        title={p.title}
        subtitle={p.subtitle ?? `${data?.length ?? 0} registros`}
        actions={
          <div className="flex items-center gap-2">
            <Search value={q} onChange={setQ} placeholder="Buscar…" />
            <Button icon="plus" onClick={() => setState({ mode: 'create' })}>
              {p.newLabel ?? 'Nuevo'}
            </Button>
          </div>
        }
      >
        <DataTable rows={rows} columns={p.columns} onRowClick={(r) => setState({ mode: 'view', row: r })} />
      </Card>
      <Drawer
        open={!!state}
        onClose={close}
        wide={p.wide}
        title={
          state?.mode === 'create'
            ? (p.newLabel ?? `Nuevo · ${p.title}`)
            : state?.row
              ? (p.drawerTitle?.(state.row) ?? String(state.row.name ?? state.row.id))
              : ''
        }
        subtitle={
          state?.row ? (
            <span className="font-mono">id {state.row.id}</span>
          ) : (
            'Validación compartida cliente/servidor con Zod'
          )
        }
      >
        {state?.mode === 'view' && state.row && (
          <div className="space-y-6">
            <div className="flex gap-2">
              <Button variant="soft" icon="edit" onClick={() => setState({ mode: 'edit', row: state.row })}>
                Modificar
              </Button>
              {p.deleteUrl && (
                <Button variant="danger" icon="trash" onClick={() => remove(state.row!)}>
                  Eliminar
                </Button>
              )}
            </div>
            {p.detail?.(state.row, refresh)}
          </div>
        )}
        {(state?.mode === 'create' || state?.mode === 'edit') && (
          <ResourceForm
            key={state.mode}
            resource={p.resource}
            fields={state.mode === 'edit' ? (p.editFields ?? p.fields) : p.fields}
            mode={state.mode}
            schema={state.mode === 'edit' ? (p.editSchema ?? p.schema) : p.schema}
            initial={
              state.mode === 'edit' && state.row
                ? (p.toInitial?.(state.row) ?? state.row)
                : (p.defaults ?? {})
            }
            onSubmit={save}
            onCancel={close}
            transform={p.transform ? (v) => p.transform!(v, state.row) : undefined}
            submitLabel={state.mode === 'create' ? 'Crear' : 'Guardar cambios'}
          />
        )}
      </Drawer>
    </>
  );
}
