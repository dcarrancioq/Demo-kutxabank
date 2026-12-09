import { useEffect, useState } from 'react';
import { Icon } from './components/icons';
import { cx } from './components/ui';
import { ChargesPage } from './pages/Charges';
import { ChartsPage } from './pages/InterestCharts';
import { Dashboard } from './pages/Dashboard';
import { LoanProductsPage } from './pages/LoanProducts';
import { RatesPage } from './pages/Rates';
import { ReferencePage } from './pages/Reference';
import { SharesPage } from './pages/Shares';
import { TaxesPage } from './pages/Taxes';
import { TraceabilityPage } from './pages/Traceability';
import { WorkingCapitalPage } from './pages/WorkingCapital';

const NAV = [
  {
    group: 'Visión',
    items: [
      { id: 'dashboard', label: 'Cuadro de mando', icon: 'dashboard', page: Dashboard },
      { id: 'trace', label: 'Trazabilidad', icon: 'trace', page: TraceabilityPage },
    ],
  },
  {
    group: 'Productos',
    items: [
      { id: 'loans', label: 'Préstamo', icon: 'loan', page: LoanProductsPage },
      { id: 'wc', label: 'Capital circulante', icon: 'wc', page: WorkingCapitalPage },
      { id: 'shares', label: 'Acciones y dividendos', icon: 'share', page: SharesPage },
    ],
  },
  {
    group: 'Precios',
    items: [
      { id: 'charges', label: 'Cargos y comisiones', icon: 'charge', page: ChargesPage },
      { id: 'taxes', label: 'Impuestos', icon: 'tax', page: TaxesPage },
      { id: 'rates', label: 'Tipos y tipos flotantes', icon: 'rate', page: RatesPage },
      { id: 'charts', label: 'Tablas de interés', icon: 'chart', page: ChartsPage },
    ],
  },
  {
    group: 'Referencia',
    items: [{ id: 'reference', label: 'Fondos y numeración', icon: 'ref', page: ReferencePage }],
  },
];
const ALL = NAV.flatMap((g) => g.items);
const current = () => window.location.hash.replace(/^#\/?/, '') || 'dashboard';

export function App() {
  const [route, setRoute] = useState(current);
  useEffect(() => {
    const on = () => setRoute(current());
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  const item = ALL.find((i) => i.id === route) ?? ALL[0];
  const Page = item.page;

  return (
    <div className="flex h-full">
      <aside className="relative hidden w-72 shrink-0 flex-col overflow-hidden bg-ink-950 text-slate-300 lg:flex">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(500px_300px_at_0%_0%,rgb(99_102_241/0.35),transparent_60%),radial-gradient(400px_300px_at_100%_100%,rgb(20_184_166/0.25),transparent_60%)]" />
        <div className="relative px-6 pt-6 pb-5">
          <div className="flex items-center gap-3">
            <img src="/favicon.svg" alt="" className="h-10 w-10 rounded-xl shadow-lg shadow-indigo-500/30" />
            <div>
              <p className="text-[11px] font-bold tracking-[0.2em] text-indigo-300 uppercase">DOM-F08</p>
              <p className="text-sm leading-tight font-bold text-white">Catálogo de Productos y Precios</p>
            </div>
          </div>
          <div className="mt-4 rounded-xl bg-white/5 p-3 text-[11px] leading-relaxed ring-1 ring-white/10">
            <span className="mr-1.5 rounded bg-amber-400/15 px-1.5 py-0.5 font-bold text-amber-300">
              PROPOSED
            </span>
            Implementación de referencia del dominio TO-BE, derivada de APP-001/006/008/009/010/013 de Apache
            Fineract.
          </div>
        </div>
        <nav
          className="relative flex-1 space-y-5 overflow-y-auto px-3 pb-6"
          aria-label="Navegación principal"
        >
          {NAV.map((g) => (
            <div key={g.group}>
              <p className="px-3 pb-1.5 text-[10px] font-bold tracking-[0.2em] text-slate-500 uppercase">
                {g.group}
              </p>
              {g.items.map((i) => (
                <a
                  key={i.id}
                  href={`#/${i.id}`}
                  aria-current={i.id === item.id ? 'page' : undefined}
                  className={cx(
                    'group flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition',
                    i.id === item.id
                      ? 'bg-gradient-to-r from-indigo-500/25 to-transparent text-white ring-1 ring-indigo-400/30'
                      : 'hover:bg-white/5 hover:text-white',
                  )}
                >
                  <Icon
                    name={i.icon}
                    className={cx(
                      'h-[18px] w-[18px]',
                      i.id === item.id ? 'text-indigo-300' : 'text-slate-500 group-hover:text-slate-300',
                    )}
                  />
                  {i.label}
                </a>
              ))}
            </div>
          ))}
        </nav>
        <div className="relative border-t border-white/10 px-6 py-4 text-[11px] text-slate-500">
          <a
            href="/docs"
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-2 text-slate-300 hover:text-white"
          >
            <Icon name="api" /> API · OpenAPI 3.1 (Swagger UI)
          </a>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-slate-200/70 bg-white/70 px-6 py-3 backdrop-blur lg:px-10">
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <span className="font-semibold text-slate-900 lg:hidden">DOM-F08</span>
            <span className="hidden lg:inline">Catálogo</span>
            <span className="text-slate-300">/</span>
            <span className="font-semibold text-slate-900">{item.label}</span>
          </div>
          <select
            aria-label="Sección"
            className="input w-56 lg:hidden"
            value={item.id}
            onChange={(e) => (window.location.hash = `#/${e.target.value}`)}
          >
            {ALL.map((i) => (
              <option key={i.id} value={i.id}>
                {i.label}
              </option>
            ))}
          </select>
          <div className="hidden items-center gap-2 md:flex">
            <a
              className="rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-600 ring-1 ring-slate-200 hover:bg-white"
              href="/openapi.json"
              target="_blank"
              rel="noreferrer"
            >
              openapi.json
            </a>
          </div>
        </header>
        <main className="flex-1 overflow-y-auto px-6 py-8 lg:px-10" key={item.id}>
          <Page />
        </main>
      </div>
    </div>
  );
}
