import { createContext, useCallback, useContext, useState, type ReactNode } from 'react';

type Toast = { id: number; kind: 'ok' | 'error'; text: string; detail?: string };
const Ctx = createContext<(t: Omit<Toast, 'id'>) => void>(() => undefined);
export const useToast = () => useContext(Ctx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((t: Omit<Toast, 'id'>) => {
    const id = Date.now() + Math.random();
    setItems((x) => [...x, { ...t, id }]);
    setTimeout(() => setItems((x) => x.filter((i) => i.id !== id)), 6000);
  }, []);
  return (
    <Ctx.Provider value={push}>
      {children}
      <div className="fixed right-6 bottom-6 z-50 flex w-96 flex-col gap-2" aria-live="polite">
        {items.map((t) => (
          <div
            key={t.id}
            role="status"
            className={`kb-card border-l-4 p-4 ${t.kind === 'ok' ? 'border-l-emerald-500' : 'border-l-kb-600'}`}
          >
            <p className="text-sm font-semibold">{t.text}</p>
            {t.detail && <p className="mt-1 font-mono text-xs break-all text-mute">{t.detail}</p>}
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}
