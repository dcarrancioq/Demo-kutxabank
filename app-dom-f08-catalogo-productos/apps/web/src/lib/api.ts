import type { ApiError } from '@f08/shared';

export class ApiErr extends Error {
  constructor(
    public status: number,
    public body: ApiError,
  ) {
    super(body.errors?.[0]?.defaultUserMessage ?? body.defaultUserMessage);
  }
}

export type CommandResult = { resourceId: number; changes?: Record<string, unknown> };

export async function api<T>(
  method: 'GET' | 'POST' | 'PUT' | 'DELETE',
  url: string,
  body?: unknown,
): Promise<T> {
  const res = await fetch(url, {
    method,
    headers: body !== undefined ? { 'content-type': 'application/json' } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  const json = text ? JSON.parse(text) : null;
  if (!res.ok) throw new ApiErr(res.status, json as ApiError);
  return json as T;
}

export const get = <T>(url: string) => api<T>('GET', url);
