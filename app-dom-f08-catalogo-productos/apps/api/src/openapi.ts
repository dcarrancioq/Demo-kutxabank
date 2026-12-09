import { z } from 'zod';
import { ROUTES } from './registry';

const ERROR_SCHEMA = {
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
};

const COMMAND_RESULT = {
  type: 'object',
  properties: { resourceId: { type: 'integer' }, changes: { type: 'object', additionalProperties: true } },
  required: ['resourceId'],
};

/** Contrato OpenAPI 3.1 generado a partir del registro de rutas y de los esquemas Zod (JSON Schema 2020-12). */
export function buildOpenApi() {
  const schemas: Record<string, unknown> = { ApiError: ERROR_SCHEMA, CommandResult: COMMAND_RESULT };
  const paths: Record<string, Record<string, unknown>> = {};
  for (const r of ROUTES) {
    const params = [...r.url.matchAll(/\{(\w+)\}/g)].map((m) => ({
      name: m[1],
      in: 'path',
      required: true,
      schema:
        m[1] === 'externalProductId' || m[1] === 'type'
          ? { type: 'string' }
          : { type: 'integer', minimum: 1 },
    }));
    const query = Object.entries(r.query ?? {}).map(([name, q]) => ({
      name,
      in: 'query',
      required: false,
      description: q.description,
      schema: q.enum ? { type: 'string', enum: q.enum } : { type: 'string' },
    }));
    let requestBody: unknown;
    if (r.body) {
      const id = (r.body.meta() as { id?: string } | undefined)?.id ?? `${r.operationId}Body`;
      const raw = JSON.stringify(z.toJSONSchema(r.body, { io: 'input', unrepresentable: 'any' })).replaceAll(
        '#/$defs/',
        '#/components/schemas/',
      );
      const js = JSON.parse(raw) as {
        $defs?: Record<string, unknown>;
        $schema?: string;
        $ref?: string;
        id?: string;
      };
      const defs = js.$defs ?? {};
      delete js.$defs;
      delete js.$schema;
      delete js.id;
      Object.assign(schemas, defs);
      if (!js.$ref) schemas[id] = js;
      requestBody = {
        required: true,
        content: { 'application/json': { schema: { $ref: `#/components/schemas/${id}` } } },
      };
    }
    const ok =
      r.response === 'command'
        ? { $ref: '#/components/schemas/CommandResult' }
        : r.response === 'list'
          ? { type: 'array', items: { type: 'object', additionalProperties: true } }
          : { type: 'object', additionalProperties: true };
    const op: Record<string, unknown> = {
      operationId: r.operationId,
      summary: r.summary,
      tags: [r.tag],
      parameters: [...params, ...query],
      responses: {
        [String(r.status ?? 200)]: { description: 'OK', content: { 'application/json': { schema: ok } } },
        '400': {
          description: 'Error de validación',
          content: { 'application/json': { schema: { $ref: '#/components/schemas/ApiError' } } },
        },
        '403': {
          description: 'Regla de negocio o integridad',
          content: { 'application/json': { schema: { $ref: '#/components/schemas/ApiError' } } },
        },
        '404': {
          description: 'Recurso no encontrado',
          content: { 'application/json': { schema: { $ref: '#/components/schemas/ApiError' } } },
        },
      },
      'x-requirements': r.requirements,
    };
    if (requestBody) op.requestBody = requestBody;
    if (r.contractOperationId) op['x-to-be-contract-operation'] = r.contractOperationId;
    if (r.extension) op['x-extension'] = r.extension;
    (paths[r.url] ??= {})[r.method.toLowerCase()] = op;
  }
  return {
    openapi: '3.1.0',
    jsonSchemaDialect: 'https://json-schema.org/draft/2020-12/schema',
    info: {
      title: 'DOM-F08 Catálogo de Productos y Precios',
      version: '0.1.0',
      description:
        'Implementación de referencia del dominio TO-BE DOM-F08 (estado PROPOSED). Rutas y semántica heredadas del contrato TO-BE propuesto y de los requisitos AS-IS de Apache Fineract (APP-001, APP-006, APP-008, APP-009, APP-010, APP-013).',
      'x-domain': 'DOM-F08',
      'x-status': 'PROPOSED',
    },
    servers: [{ url: '/' }],
    tags: [...new Set(ROUTES.map((r) => r.tag))].map((name) => ({ name })),
    paths,
    components: { schemas },
  };
}
