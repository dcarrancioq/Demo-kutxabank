import { useEffect, useState, type FormEvent } from 'react';
import { auth, get } from './lib/api';
import { Dashboard } from './pages/Dashboard';
import { Accounts } from './pages/Accounts';
import { Deposits } from './pages/Deposits';
import { Products } from './pages/Products';
import { Traceability } from './pages/Traceability';

export type Page = 'dashboard' | 'savings' | 'fixed' | 'recurring' | 'products' | 'trace';
const NAV: [Page, string][] = [
  ['dashboard', 'Resumen'],
  ['savings', 'Cuentas de ahorro'],
  ['fixed', 'Depósitos a plazo'],
  ['recurring', 'Ahorro programado'],
  ['products', 'Productos'],
  ['trace', 'Trazabilidad'],
];
const fromHash = (): Page => NAV.find(([k]) => `#/${k}` === window.location.hash)?.[0] ?? 'dashboard';

function Login({ onDone }: { onDone: () => void }) {
  const [user, setUser] = useState('mifos');
  const [pass, setPass] = useState('');
  const [err, setErr] = useState<string | null>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    auth.set(user, pass);
    try {
      await get('/v1/savingsproducts');
      onDone();
    } catch {
      auth.clear();
      setErr('Usuario o contraseña incorrectos');
    }
  };
  return (
    <div className="grid min-h-full lg:grid-cols-2">
      <div className="kb-hero relative hidden flex-col justify-between overflow-hidden p-12 text-white lg:flex">
        <div className="pointer-events-none absolute -right-24 -bottom-32 h-[28rem] w-[28rem] rounded-full border-[60px] border-white/10" />
        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-white/80">
          Banca para particulares
        </p>
        <div>
          <h1 className="text-5xl leading-tight font-semibold">Tu ahorro, siempre a la vista.</h1>
          <p className="mt-4 max-w-md text-lg text-white/85">
            Cuentas de ahorro, depósitos a plazo y ahorro programado en un único dominio de negocio.
          </p>
        </div>
        <p className="text-xs text-white/70">
          DOM-F04 Depósitos y Ahorro · implementación de referencia TO-BE (PROPOSED). Datos sintéticos.
        </p>
      </div>
      <form onSubmit={submit} className="flex flex-col justify-center gap-5 p-10 lg:px-24">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-kb-600">Acceso back-office</p>
          <h2 className="mt-2 text-3xl font-semibold">Iniciar sesión</h2>
        </div>
        <label className="block">
          <span className="kb-label">Usuario</span>
          <input
            className="kb-input"
            value={user}
            onChange={(e) => setUser(e.target.value)}
            autoComplete="username"
          />
        </label>
        <label className="block">
          <span className="kb-label">Contraseña</span>
          <input
            className="kb-input"
            type="password"
            value={pass}
            onChange={(e) => setPass(e.target.value)}
            autoComplete="current-password"
          />
        </label>
        {err && <p className="text-sm text-kb-600">{err}</p>}
        <button className="kb-btn-primary w-fit px-8 py-3">Entrar</button>
        <p className="text-xs text-mute">
          Entorno de referencia sin datos reales; credenciales sintéticas definidas en el README.
        </p>
      </form>
    </div>
  );
}

export function App() {
  const [page, setPage] = useState<Page>(fromHash());
  const [logged, setLogged] = useState(!!auth.get());
  useEffect(() => {
    const h = () => setPage(fromHash());
    window.addEventListener('hashchange', h);
    return () => window.removeEventListener('hashchange', h);
  }, []);
  if (!logged) return <Login onDone={() => setLogged(true)} />;
  const go = (p: Page) => (window.location.hash = `#/${p}`);
  return (
    <div className="min-h-full">
      <div className="bg-ink text-xs text-white/80">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-1.5">
          <span>Particulares · Ahorro e inversión</span>
          <span className="flex items-center gap-4">
            <span>DOM-F04 · PROPOSED</span>
            <a href="/docs" className="hover:text-white">
              API
            </a>
            <button
              onClick={() => {
                auth.clear();
                setLogged(false);
              }}
              className="hover:text-white"
            >
              Salir ({auth.user()})
            </button>
          </span>
        </div>
      </div>
      <header className="sticky top-0 z-30 border-b border-line bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-8 px-6">
          <button
            onClick={() => go('dashboard')}
            className="flex items-center gap-2 py-4"
            aria-label="Inicio"
          >
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-kb-600 text-sm font-bold text-white">
              DA
            </span>
            <span className="leading-tight">
              <span className="block text-sm font-semibold">Depósitos y Ahorro</span>
              <span className="block text-[11px] text-mute">Banca de particulares</span>
            </span>
          </button>
          <nav className="flex flex-1 gap-1 overflow-x-auto" aria-label="Principal">
            {NAV.map(([k, l]) => (
              <button
                key={k}
                onClick={() => go(k)}
                aria-current={page === k ? 'page' : undefined}
                className={`relative px-3 py-5 text-sm font-semibold whitespace-nowrap transition ${page === k ? 'text-kb-600' : 'text-ink hover:text-kb-600'}`}
              >
                {l}
                {page === k && <span className="absolute inset-x-3 bottom-0 h-[3px] rounded-t bg-kb-600" />}
              </button>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        {page === 'dashboard' && <Dashboard go={go} />}
        {page === 'savings' && <Accounts />}
        {page === 'fixed' && <Deposits kind="fixed" />}
        {page === 'recurring' && <Deposits kind="recurring" />}
        {page === 'products' && <Products />}
        {page === 'trace' && <Traceability />}
      </main>
      <footer className="border-t border-line bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap justify-between gap-2 px-6 py-6 text-xs text-mute">
          <span>
            Implementación de referencia TO-BE inspirada en BIAN (Savings Account, Term Deposit, Current
            Account, Position Keeping). No productiva.
          </span>
          <span>
            Diseño inspirado en el estilo de banca de particulares; sin logotipos ni marcas de terceros.
          </span>
        </div>
      </footer>
    </div>
  );
}
