import { useEffect, type ReactNode } from 'react';
import { Icon } from './icons';

export const cx = (...xs: (string | false | null | undefined)[]) => xs.filter(Boolean).join(' ');

export function Card({
  title,
  subtitle,
  actions,
  children,
  className,
  testId,
}: {
  title?: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  testId?: string;
}) {
  return (
    <section
      data-testid={testId}
      className={cx(
        'animate-rise rounded-2xl border border-white/70 bg-white/85 shadow-[0_1px_2px_rgb(15_23_42/0.04),0_8px_24px_-12px_rgb(15_23_42/0.12)] backdrop-blur',
        className,
      )}
    >
      {(title || actions) && (
        <header className="flex items-start justify-between gap-4 border-b border-slate-100 px-5 py-4">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
            {subtitle && <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

const tones = {
  indigo: 'from-indigo-500 to-violet-500',
  teal: 'from-teal-500 to-emerald-500',
  amber: 'from-amber-500 to-orange-500',
  rose: 'from-rose-500 to-pink-500',
  sky: 'from-sky-500 to-cyan-500',
  slate: 'from-slate-600 to-slate-800',
} as const;
export type Tone = keyof typeof tones;

export function Kpi({
  label,
  value,
  hint,
  tone = 'indigo',
  icon = 'spark',
  testId,
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: Tone;
  icon?: string;
  testId?: string;
}) {
  return (
    <div
      data-testid={testId}
      className="animate-rise relative overflow-hidden rounded-2xl border border-white/70 bg-white/90 p-4 shadow-sm"
    >
      <div
        className={cx(
          'absolute -top-8 -right-8 h-24 w-24 rounded-full bg-gradient-to-br opacity-15 blur-xl',
          tones[tone],
        )}
      />
      <div className="flex items-center gap-3">
        <span
          className={cx(
            'grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br text-white shadow-md',
            tones[tone],
          )}
        >
          <Icon name={icon} className="h-5 w-5" />
        </span>
        <div className="min-w-0">
          <p className="line-clamp-2 text-xs leading-tight font-medium text-slate-500">{label}</p>
          <p className="text-2xl font-bold tracking-tight text-slate-900 tabular-nums">{value}</p>
        </div>
      </div>
      {hint && <p className="mt-2 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

const badgeTones: Record<string, string> = {
  green: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
  amber: 'bg-amber-50 text-amber-800 ring-amber-600/25',
  slate: 'bg-slate-100 text-slate-600 ring-slate-500/20',
  indigo: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20',
  rose: 'bg-rose-50 text-rose-700 ring-rose-600/20',
  sky: 'bg-sky-50 text-sky-700 ring-sky-600/20',
  violet: 'bg-violet-50 text-violet-700 ring-violet-600/20',
};
export function Badge({
  tone = 'slate',
  children,
  className,
}: {
  tone?: keyof typeof badgeTones;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cx(
        'inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold whitespace-nowrap ring-1 ring-inset',
        badgeTones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

const statusMap = {
  ACTIVE: ['green', 'Activo'],
  SCHEDULED: ['amber', 'Programado'],
  CLOSED: ['slate', 'Cerrado'],
} as const;
export function StatusBadge({ status }: { status: keyof typeof statusMap }) {
  const [tone, label] = statusMap[status];
  return (
    <Badge tone={tone}>
      <span
        className={cx(
          'h-1.5 w-1.5 rounded-full',
          status === 'ACTIVE' ? 'bg-emerald-500' : status === 'SCHEDULED' ? 'bg-amber-500' : 'bg-slate-400',
        )}
      />
      {label}
    </Badge>
  );
}

export function ReqChip({ id }: { id: string }) {
  return (
    <span
      title={`Requisito ${id}`}
      className="inline-flex rounded-md bg-slate-900/5 px-1.5 py-0.5 font-mono text-[10px] font-medium text-slate-600 ring-1 ring-slate-900/10 ring-inset"
    >
      {id}
    </span>
  );
}

export function Button({
  variant = 'primary',
  icon,
  children,
  className,
  ...rest
}: {
  variant?: 'primary' | 'ghost' | 'danger' | 'soft';
  icon?: string;
} & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const v = {
    primary:
      'bg-gradient-to-r from-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-500/25 hover:from-indigo-500 hover:to-violet-500',
    soft: 'bg-indigo-50 text-indigo-700 hover:bg-indigo-100',
    ghost: 'text-slate-600 hover:bg-slate-100',
    danger: 'bg-rose-50 text-rose-700 hover:bg-rose-100',
  }[variant];
  return (
    <button
      className={cx(
        'inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-semibold transition focus:ring-4 focus:ring-indigo-500/20 focus:outline-none disabled:opacity-50',
        v,
        className,
      )}
      {...rest}
    >
      {icon && <Icon name={icon} />}
      {children}
    </button>
  );
}

export function Drawer({
  open,
  title,
  subtitle,
  onClose,
  children,
  wide,
}: {
  open: boolean;
  title: ReactNode;
  subtitle?: ReactNode;
  onClose: () => void;
  children: ReactNode;
  wide?: boolean;
}) {
  useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="absolute inset-0 bg-slate-950/40 backdrop-blur-sm" onClick={onClose} />
      <aside
        role="dialog"
        aria-label={typeof title === 'string' ? title : undefined}
        className={cx(
          'animate-slidein relative flex h-full w-full flex-col bg-white shadow-2xl',
          wide ? 'max-w-4xl' : 'max-w-2xl',
        )}
      >
        <header className="flex items-start justify-between gap-4 border-b border-slate-100 bg-gradient-to-r from-indigo-50 via-white to-teal-50 px-6 py-5">
          <div>
            <h2 className="text-lg font-bold text-slate-900">{title}</h2>
            {subtitle && <div className="mt-1 text-xs text-slate-500">{subtitle}</div>}
          </div>
          <button
            aria-label="Cerrar"
            onClick={onClose}
            className="rounded-lg p-2 text-slate-500 hover:bg-white"
          >
            <Icon name="close" className="h-5 w-5" />
          </button>
        </header>
        <div className="flex-1 overflow-y-auto px-6 py-5">{children}</div>
      </aside>
    </div>
  );
}

export type Column<T> = {
  key: string;
  label: ReactNode;
  render?: (row: T) => ReactNode;
  align?: 'right' | 'left';
  className?: string;
};
export function DataTable<T extends { id?: number | string }>({
  columns,
  rows,
  onRowClick,
  testId,
  empty = 'Sin registros',
}: {
  columns: Column<T>[];
  rows: T[];
  onRowClick?: (r: T) => void;
  testId?: string;
  empty?: string;
}) {
  return (
    <div className="overflow-x-auto rounded-xl ring-1 ring-slate-200">
      <table data-testid={testId} className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50/80">
          <tr>
            {columns.map((c) => (
              <th
                key={c.key}
                className={cx(
                  'px-4 py-2.5 text-left text-[11px] font-semibold tracking-wider text-slate-500 uppercase',
                  c.align === 'right' && 'text-right',
                )}
              >
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 bg-white">
          {rows.length === 0 && (
            <tr>
              <td colSpan={columns.length} className="px-4 py-10 text-center text-sm text-slate-400">
                {empty}
              </td>
            </tr>
          )}
          {rows.map((r, i) => (
            <tr
              key={r.id ?? i}
              onClick={onRowClick ? () => onRowClick(r) : undefined}
              className={cx('transition', onRowClick && 'cursor-pointer hover:bg-indigo-50/50')}
            >
              {columns.map((c) => (
                <td
                  key={c.key}
                  className={cx(
                    'px-4 py-3 whitespace-nowrap text-slate-700',
                    c.align === 'right' && 'text-right tabular-nums',
                    c.className,
                  )}
                >
                  {c.render ? c.render(r) : String((r as Record<string, unknown>)[c.key] ?? '—')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  reqs = [],
  actions,
}: {
  eyebrow?: string;
  title: string;
  description?: ReactNode;
  reqs?: string[];
  actions?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-3xl">
        {eyebrow && (
          <p className="text-xs font-bold tracking-[0.18em] text-indigo-600 uppercase">{eyebrow}</p>
        )}
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 md:text-3xl">{title}</h1>
        {description && <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>}
        {reqs.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {reqs.map((r) => (
              <ReqChip key={r} id={r} />
            ))}
          </div>
        )}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </div>
  );
}

export function Tabs<T extends string>({
  value,
  onChange,
  items,
}: {
  value: T;
  onChange: (v: T) => void;
  items: { id: T; label: string; count?: number }[];
}) {
  return (
    <div role="tablist" className="mb-5 inline-flex rounded-xl bg-slate-200/60 p-1">
      {items.map((t) => (
        <button
          key={t.id}
          role="tab"
          aria-selected={value === t.id}
          onClick={() => onChange(t.id)}
          className={cx(
            'rounded-lg px-4 py-1.5 text-sm font-semibold transition',
            value === t.id ? 'bg-white text-slate-900 shadow' : 'text-slate-600 hover:text-slate-900',
          )}
        >
          {t.label}
          {t.count != null && (
            <span className="ml-1.5 rounded-full bg-slate-900/5 px-1.5 text-xs text-slate-500">
              {t.count}
            </span>
          )}
        </button>
      ))}
    </div>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-[11px] font-semibold tracking-wide text-slate-500 uppercase">{label}</dt>
      <dd className="mt-0.5 text-sm font-medium text-slate-900">{children}</dd>
    </div>
  );
}

export function Loading() {
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {[0, 1, 2].map((i) => (
        <div key={i} className="h-28 animate-pulse rounded-2xl bg-white/70" />
      ))}
    </div>
  );
}

export function Search({
  value,
  onChange,
  placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder: string;
}) {
  return (
    <label className="relative block">
      <Icon
        name="search"
        className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400"
      />
      <input
        aria-label={placeholder}
        className="input w-72 pl-9"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
      />
    </label>
  );
}
