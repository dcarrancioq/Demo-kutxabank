import { Agent, request } from 'undici';

export type Target = {
  key: 'as-is' | 'to-be';
  label: string;
  baseUrl: string;
  tenant: string;
  username: string;
  password: string;
};

export const TARGETS: Record<Target['key'], Target> = {
  'as-is': {
    key: 'as-is',
    label: 'Apache Fineract AS-IS (APP-009 + consumidores)',
    baseUrl: process.env.ASIS_URL ?? 'https://localhost:8443/fineract-provider/api',
    tenant: 'default',
    username: 'mifos',
    password: 'password',
  },
  'to-be': {
    key: 'to-be',
    label: 'DOM-F04 Depósitos y Ahorro (TO-BE)',
    baseUrl: process.env.TOBE_URL ?? 'http://127.0.0.1:4330',
    tenant: 'default',
    username: 'mifos',
    password: 'password',
  },
};

export type Resp = { status: number; json: any; text: string; ms: number; method: string; path: string };

const agent = new Agent({ connect: { rejectUnauthorized: false }, connections: 8 });

export class Http {
  constructor(
    readonly target: Target,
    private user = target.username,
    private pass = target.password,
  ) {}

  as(user: string, pass: string) {
    return new Http(this.target, user, pass);
  }

  async call(
    method: string,
    path: string,
    body?: unknown,
    query?: Record<string, unknown>,
    extraHeaders: Record<string, string> = {},
  ): Promise<Resp> {
    const qs = query
      ? '?' +
        Object.entries(query)
          .filter(([, v]) => v !== undefined)
          .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
          .join('&')
      : '';
    const url = `${this.target.baseUrl}${path}${qs}`;
    const t0 = Date.now();
    const res = await request(url, {
      method: method as 'GET',
      dispatcher: agent,
      headers: {
        authorization: 'Basic ' + Buffer.from(`${this.user}:${this.pass}`).toString('base64'),
        'fineract-platform-tenantid': this.target.tenant,
        'content-type': 'application/json',
        accept: 'application/json',
        ...extraHeaders,
      },
      body:
        body === undefined
          ? method === 'GET' || method === 'DELETE'
            ? undefined
            : '{}'
          : JSON.stringify(body),
    });
    const text = await res.body.text();
    let json: any = null;
    try {
      json = text ? JSON.parse(text) : null;
    } catch {
      json = null;
    }
    return { status: res.statusCode, json, text, ms: Date.now() - t0, method, path: path + qs };
  }
  get(path: string, query?: Record<string, unknown>, headers?: Record<string, string>) {
    return this.call('GET', path, undefined, query, headers);
  }
  post(path: string, body?: unknown, query?: Record<string, unknown>) {
    return this.call('POST', path, body ?? {}, query);
  }
  put(path: string, body?: unknown) {
    return this.call('PUT', path, body ?? {});
  }
  del(path: string) {
    return this.call('DELETE', path);
  }
}

/** Códigos de error de la respuesta (estructura ApiGlobalErrorResponse de Fineract). */
export const errorCodes = (r: Resp): string[] => {
  const j = r.json ?? {};
  const out: string[] = [];
  if (typeof j.userMessageGlobalisationCode === 'string') out.push(j.userMessageGlobalisationCode);
  for (const e of Array.isArray(j.errors) ? j.errors : []) {
    if (e?.userMessageGlobalisationCode) out.push(String(e.userMessageGlobalisationCode));
  }
  return out;
};
export const errorParams = (r: Resp): string[] =>
  (Array.isArray(r.json?.errors) ? r.json.errors : []).map((e: any) => String(e?.parameterName ?? ''));

export const brief = (r: Resp) => {
  const codes = errorCodes(r).filter((c) => c !== 'validation.msg.validation.errors.exist');
  return `${r.method} ${r.path.split('?')[0]} → HTTP ${r.status}${codes.length ? ' [' + codes.slice(0, 3).join(', ') + ']' : ''}`;
};
