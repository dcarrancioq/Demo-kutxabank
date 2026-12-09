import { useCallback, useEffect, useState } from 'react';
import { get } from './api';

export function useApi<T>(url: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [tick, setTick] = useState(0);
  const reload = useCallback(() => setTick((t) => t + 1), []);

  useEffect(() => {
    if (!url) return;
    let alive = true;
    get<T>(url)
      .then((d) => alive && (setData(d), setError(null)))
      .catch((e: Error) => alive && setError(e));
    return () => {
      alive = false;
    };
  }, [url, tick]);

  return { data, error, loading: data === null && error === null, reload };
}
