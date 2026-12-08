import { z } from 'zod';
import { DOMAIN, EVENTS } from '@f04/shared';
import { ROUTES } from './registry';

const err = { $ref: '#/components/schemas/ApiError' };

export function buildOpenApi() {
  const paths: Record<string, Record<string, unknown>> = {};
  for (const r of ROUTES) {
    const params = [...r.url.matchAll(/\{(\w+)\}/g)].map((m) => ({
      name: m[1],
      in: 'path',
      required: true,
      schema: { type: m[1].toLowerCase().includes('id') ? 'integer' : 'string' },
    }));
    const q = Object.entries(r.query ?? {}).map(([name, v]) => ({
      name,
      in: 'query',
      required: false,
      description: v.description,
      schema: v.enum ? { type: 'string', enum: v.enum } : { type: 'string' },
    }));
    const op: Record<string, unknown> = {
      operationId: r.operationId,
      tags: [r.tag],
      summary: r.summary,
      parameters: [...params, ...q],
      responses: {
        [String(r.status ?? 200)]:
          r.response === 'binary'
            ? {
                description: 'Plantilla de carga masiva',
                content: {
                  'application/vnd.ms-excel': { schema: { type: 'string', contentEncoding: 'base64' } },
                },
              }
            : {
                description: 'OK',
                content: {
                  'application/json': { schema: { type: r.response === 'list' ? 'array' : 'object' } },
                },
              },
        '400': { description: 'Errores de validación', content: { 'application/json': { schema: err } } },
        '401': { description: 'No autenticado', content: { 'application/json': { schema: err } } },
        '403': {
          description: 'Sin permiso o regla de negocio incumplida',
          content: { 'application/json': { schema: err } },
        },
        '404': { description: 'Recurso inexistente', content: { 'application/json': { schema: err } } },
      },
      'x-requirements': r.requirements ?? [],
      ...(r.extension ? { 'x-extension': r.extension } : { 'x-inherited-operation': true }),
      ...(r.permission && typeof r.permission === 'string' ? { 'x-permission': r.permission } : {}),
    };
    if (r.permission !== null) op.security = [{ basicAuth: [] }];
    if (r.body)
      op.requestBody = {
        required: true,
        content: {
          'application/json': { schema: z.toJSONSchema(r.body, { io: 'input', unrepresentable: 'any' }) },
        },
      };
    (paths[r.url] ??= {})[r.method.toLowerCase()] = op;
  }
  return {
    openapi: '3.1.0',
    info: {
      title: `${DOMAIN.id} ${DOMAIN.name} — implementación de referencia`,
      version: '0.1.0-proposed',
      description: `Implementación de referencia TO-BE del dominio ${DOMAIN.id} (estado ${DOMAIN.status}); hereda el comportamiento observable de ${DOMAIN.asIsApplication} de Apache Fineract. No es una aplicación productiva.`,
      'x-domain-status': DOMAIN.status,
    },
    servers: [{ url: '/' }],
    tags: [...new Set(ROUTES.map((r) => r.tag))].map((name) => ({ name })),
    paths,
    components: {
      securitySchemes: { basicAuth: { type: 'http', scheme: 'basic' } },
      schemas: {
        ApiError: {
          type: 'object',
          required: ['httpStatusCode', 'userMessageGlobalisationCode', 'errors'],
          properties: {
            developerMessage: { type: 'string' },
            httpStatusCode: { type: 'string' },
            defaultUserMessage: { type: 'string' },
            userMessageGlobalisationCode: { type: 'string' },
            errors: {
              type: 'array',
              items: {
                type: 'object',
                properties: {
                  parameterName: { type: 'string' },
                  userMessageGlobalisationCode: { type: 'string' },
                  defaultUserMessage: { type: 'string' },
                  requirementId: { type: 'string' },
                },
              },
            },
          },
        },
      },
    },
    'x-events': EVENTS.map((e) => e.name),
  };
}
