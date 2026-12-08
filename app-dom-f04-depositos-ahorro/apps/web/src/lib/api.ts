/** Cliente HTTP de la API DOM-F04 con autenticación HTTP Basic (usuario sintético del entorno de referencia). */
export type ApiError = {
  httpStatusCode?: string;
  defaultUserMessage?: string;
  userMessageGlobalisationCode?: string;
  errors?: { parameterName?: string; userMessageGlobalisationCode?: string; defaultUserMessage?: string }[];
};

export class ApiErr extends Error {
  constructor(
    public status: number,
    public body: ApiError,
  ) {
    super(body?.errors?.[0]?.defaultUserMessage ?? body?.defaultUserMessage ?? `HTTP ${status}`);
  }
  get codes() {
    return [
      this.body?.userMessageGlobalisationCode,
      ...(this.body?.errors ?? []).map((e) => e.userMessageGlobalisationCode),
    ].filter(Boolean) as string[];
  }
}

const KEY = 'f04.auth';
export const auth = {
  get: () => sessionStorage.getItem(KEY),
  set: (user: string, pass: string) => sessionStorage.setItem(KEY, btoa(`${user}:${pass}`)),
  clear: () => sessionStorage.removeItem(KEY),
  user: () => {
    const t = sessionStorage.getItem(KEY);
    return t ? atob(t).split(':')[0] : null;
  },
};

export type CommandResult = { resourceId: number; savingsId?: number; changes?: Record<string, unknown> };

export async function api<T>(
  method: 'GET' | 'POST' | 'PUT' | 'DELETE',
  url: string,
  body?: unknown,
): Promise<T> {
  const headers: Record<string, string> = {};
  const token = auth.get();
  if (token) headers.authorization = `Basic ${token}`;
  if (body !== undefined) headers['content-type'] = 'application/json';
  const res = await fetch(url, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  let json: unknown = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    json = { defaultUserMessage: text };
  }
  if (!res.ok) throw new ApiErr(res.status, json as ApiError);
  return json as T;
}

export const get = <T>(url: string) => api<T>('GET', url);
export const post = <T = CommandResult>(url: string, body: unknown = {}) => api<T>('POST', url, body);
export const put = <T = CommandResult>(url: string, body: unknown = {}) => api<T>('PUT', url, body);
export const del = <T = CommandResult>(url: string) => api<T>('DELETE', url);

/** Fecha interna yyyy-mm-dd → formato de la API (dd MMMM yyyy, locale en). */
const MONTHS = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];
export const apiDate = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number);
  return `${String(d).padStart(2, '0')} ${MONTHS[m - 1]} ${y}`;
};
export const DF = { dateFormat: 'dd MMMM yyyy', locale: 'en' } as const;
export const todayIso = () => new Date().toISOString().slice(0, 10);
