import { useEffect, type ReactNode } from 'react';
import type { Status } from '../lib/types';

export function Card({
  title,
  subtitle,
  action,
  children,
  className = '',
}: {
  title?: ReactNode;
  subtitle?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`kb-card p-5 ${className}`}>
      {(title || action) && (
        <header className="mb-4 flex items-start justify-between gap-4">
          <div>
            {title && <h2 className="text-lg font-semibold tracking-tight">{title}</h2>}
            {subtitle && <p className="text-sm text-mute">{subtitle}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Kpi({
  label,
  value,
  hint,
  tone = 'light',
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: 'light' | 'red';
}) {
  return (
    <div
      className={`rounded-2xl p-4 ${tone === 'red' ? 'bg-white/10 text-white ring-1 ring-white/20 backdrop-blur' : 'kb-card'}`}
    >
      <p
        className={`text-[11px] font-semibold uppercase tracking-wider ${tone === 'red' ? 'text-white/75' : 'text-mute'}`}
      >
        {label}
      </p>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
      {hint && <p className={`mt-1 text-xs ${tone === 'red' ? 'text-white/70' : 'text-mute'}`}>{hint}</p>}
    </div>
  );
}

const TONES: Record<string, string> = {
  gray: 'bg-zinc-100 text-zinc-700 ring-zinc-200',
  amber: 'bg-amber-50 text-amber-800 ring-amber-200',
  blue: 'bg-sky-50 text-sky-800 ring-sky-200',
  green: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  red: 'bg-kb-50 text-kb-700 ring-kb-100',
  dark: 'bg-ink text-white ring-ink',
};
export function Badge({ tone = 'gray', children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${TONES[tone]}`}
    >
      {children}
    </span>
  );
}

const STATUS_ES: Record<number, [string, keyof typeof TONES]> = {
  100: ['Pendiente de aprobación', 'amber'],
  200: ['Aprobada', 'blue'],
  300: ['Activa', 'green'],
  400: ['Desistida', 'gray'],
  500: ['Rechazada', 'red'],
  600: ['Cerrada', 'dark'],
  700: ['Cancelada anticipadamente', 'dark'],
  800: ['Vencida', 'blue'],
};
export const statusLabel = (id: number) => STATUS_ES[id]?.[0] ?? String(id);
export function StatusBadge({ status }: { status: Status | { id: number } }) {
  const [label, tone] = STATUS_ES[status.id] ?? [String(status.id), 'gray'];
  return (
    <Badge tone={tone}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label}
    </Badge>
  );
}

export function Modal({
  title,
  onClose,
  children,
  wide,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
  wide?: boolean;
}) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  }, [onClose]);
  return (
    <div
      className="fixed inset-0 z-40 flex items-start justify-center overflow-y-auto bg-ink/50 p-6 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-label={title}
        className={`kb-card mt-10 w-full ${wide ? 'max-w-4xl' : 'max-w-lg'} p-0`}
        onClick={(e) => e.stopPropagation()}
      >
        <header className="flex items-center justify-between rounded-t-2xl border-b border-line bg-paper px-5 py-3">
          <h3 className="font-semibold">{title}</h3>
          <button
            className="rounded-full px-2 text-xl text-mute hover:text-kb-600"
            aria-label="Cerrar"
            onClick={onClose}
          >
            ×
          </button>
        </header>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="block">
      <span className="kb-label">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-mute">{hint}</span>}
    </label>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-line p-8 text-center text-sm text-mute">
      {children}
    </div>
  );
}

export function Loading() {
  return (
    <div className="flex items-center gap-3 p-6 text-sm text-mute">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-kb-600 border-t-transparent" />{' '}
      Cargando…
    </div>
  );
}

export function ErrorBox({ error }: { error: Error }) {
  return (
    <div className="rounded-xl border border-kb-100 bg-kb-50 p-4 text-sm text-kb-700">{error.message}</div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  children,
  action,
}: {
  eyebrow: string;
  title: string;
  children?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="kb-hero relative overflow-hidden rounded-3xl px-8 py-8 text-white">
      <div className="pointer-events-none absolute -right-16 -bottom-24 h-72 w-72 rounded-full border-[40px] border-white/10" />
      <div className="relative flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-white/70">{eyebrow}</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight md:text-4xl">{title}</h1>
          {children && <div className="mt-3 text-white/85">{children}</div>}
        </div>
        {action}
      </div>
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
  items: [T, string][];
}) {
  return (
    <div role="tablist" className="inline-flex rounded-full border border-line bg-white p-1">
      {items.map(([k, l]) => (
        <button
          key={k}
          role="tab"
          aria-selected={value === k}
          onClick={() => onChange(k)}
          className={`rounded-full px-4 py-1.5 text-sm font-semibold transition ${value === k ? 'bg-kb-600 text-white' : 'text-mute hover:text-kb-600'}`}
        >
          {l}
        </button>
      ))}
    </div>
  );
}

export const CHART_COLORS = ['#BB120F', '#ED2F24', '#1d1d1b', '#8e0d0b', '#f08a82', '#6b6b6b', '#fbc6c2'];
