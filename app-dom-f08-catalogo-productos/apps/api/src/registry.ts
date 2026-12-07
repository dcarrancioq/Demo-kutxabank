import type { FastifyInstance, FastifyReply, FastifyRequest } from 'fastify';
import type { z } from 'zod';

export type Method = 'GET' | 'POST' | 'PUT' | 'DELETE';

export type RouteDoc = {
  method: Method;
  url: string;
  operationId: string;
  tag: string;
  summary: string;
  body?: z.ZodType;
  query?: Record<string, { description: string; enum?: string[] }>;
  /** Requisito funcional DOM-F08 y requisitos AS-IS heredados que cubre la operación. */
  requirements: string[];
  /** Operación equivalente del contrato TO-BE propuesto (dominios to-be_fineract/DOM-F08-.../contracts/openapi.json). */
  contractOperationId?: string;
  extension?: string;
  status?: number;
  response?: 'list' | 'object' | 'command' | 'template';
};

export const ROUTES: RouteDoc[] = [];

type Handler = (req: FastifyRequest, reply: FastifyReply) => Promise<unknown>;

export function route(app: FastifyInstance, doc: RouteDoc, handler: Handler) {
  if (!ROUTES.some((r) => r.method === doc.method && r.url === doc.url)) ROUTES.push(doc);
  app.route({
    method: doc.method,
    url: doc.url.replace(/\{(\w+)\}/g, ':$1'),
    handler: async (req, reply) => {
      const result = await handler(req, reply);
      if (doc.status) reply.status(doc.status);
      return result;
    },
  });
}

export const idOf = (req: FastifyRequest, name: string): number => {
  const raw = (req.params as Record<string, string>)[name];
  const n = Number(raw);
  return Number.isInteger(n) && n > 0 ? n : -1;
};

/** Devuelve sólo las claves que cambian (contrato `changes` de CommandProcessingResult). */
export const changesOf = (before: Record<string, unknown> | null, after: Record<string, unknown>) => {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(after)) {
    if (v === undefined) continue;
    if (!before || JSON.stringify(before[k]) !== JSON.stringify(v)) out[k] = v;
  }
  return out;
};
