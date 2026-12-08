import type { FastifyInstance, FastifyReply, FastifyRequest } from 'fastify';
import type { z } from 'zod';
import { OPERATIONS } from '@f04/shared';
import { ApiFailure } from './errors';

export type Method = 'GET' | 'POST' | 'PUT' | 'DELETE';

export type RouteDoc = {
  method: Method;
  url: string;
  /** operationId del contrato heredado DOM-F04 (dominios to-be_fineract/DOM-F04-Depositos-Ahorro/contracts/openapi.json). */
  operationId: string;
  tag: string;
  summary: string;
  body?: z.ZodType;
  query?: Record<string, { description: string; enum?: string[] }>;
  /** Requisitos AS-IS heredados que implementa la operación. */
  requirements?: string[];
  /** Permiso Fineract exigido; puede depender del comando. `null` = operación sin control de permiso (salud, contrato). */
  permission?: string | null | ((req: FastifyRequest) => string | null);
  /** Operación propia de la implementación (adaptador o soporte), no forma parte de las 91 operaciones heredadas. */
  extension?: string;
  status?: number;
  response?: 'list' | 'object' | 'command' | 'binary';
};

export const ROUTES: RouteDoc[] = [];
export type Handler = (req: FastifyRequest, reply: FastifyReply) => Promise<unknown>;

export function route(app: FastifyInstance, doc: RouteDoc, handler: Handler) {
  if (!ROUTES.some((r) => r.method === doc.method && r.url === doc.url)) ROUTES.push(doc);
  app.route({
    method: doc.method,
    url: doc.url.replace(/\{(\w+)\}/g, ':$1'),
    config: { doc },
    handler: async (req, reply) => {
      const result = await handler(req, reply);
      if (doc.status && !reply.sent) reply.status(doc.status);
      return result;
    },
  });
}

export const pathId = (req: FastifyRequest, name: string): number => {
  const raw = (req.params as Record<string, string>)[name];
  const n = Number(raw);
  return Number.isInteger(n) && n > 0 ? n : -1;
};
export const pathStr = (req: FastifyRequest, name: string) =>
  decodeURIComponent((req.params as Record<string, string>)[name] ?? '');
export const query = (req: FastifyRequest) => (req.query ?? {}) as Record<string, string | undefined>;
export const body = (req: FastifyRequest) => {
  const b = req.body;
  if (b == null || b === '') return {} as Record<string, unknown>;
  if (typeof b !== 'object' || Array.isArray(b))
    throw new ApiFailure(400, 'error.msg.invalid.json', 'Invalid JSON', []);
  return b as Record<string, unknown>;
};
export const command = (req: FastifyRequest) => (query(req).command ?? '').toString();

type OpExtra = Omit<RouteDoc, 'method' | 'url' | 'operationId' | 'summary'> & { summary?: string };
/** Documento de ruta de una operación heredada: operationId, resumen y requisitos INT salen del contrato DOM-F04. */
export function op(method: Method, url: string, extra: OpExtra): RouteDoc {
  const o = OPERATIONS.find((x) => x.method === method && x.path === url);
  if (!o) throw new Error(`Operación no presente en el contrato heredado: ${method} ${url}`);
  return {
    ...extra,
    method,
    url,
    operationId: o.operationId,
    summary: extra.summary ?? o.summary,
    requirements: [...new Set([...(o.asIs.requirements ?? []), ...(extra.requirements ?? [])])],
  };
}
