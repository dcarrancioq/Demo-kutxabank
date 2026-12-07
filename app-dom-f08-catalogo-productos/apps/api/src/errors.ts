import type { FastifyError, FastifyReply, FastifyRequest } from 'fastify';
import { z } from 'zod';
import { reqForField, VALIDATION_CODE, type ApiError, type ApiParamError } from '@f08/shared';

/** Error de dominio con el mismo contrato que las excepciones AS-IS (PlatformApiDataValidationException, etc.). */
export class ApiFailure extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public errors: ApiParamError[] = [],
  ) {
    super(message);
  }
}

export const notFound = (code: string, what: string, id: unknown) =>
  new ApiFailure(404, code, `${what} con identificador ${String(id)} no existe`);
export const integrity = (code: string, message: string, parameterName = 'id') =>
  new ApiFailure(403, code, message, [
    { parameterName, userMessageGlobalisationCode: code, defaultUserMessage: message },
  ]);
export const invalid = (resource: string, parameterName: string, code: string, message: string) =>
  new ApiFailure(400, VALIDATION_CODE, 'Validation errors exist.', [
    {
      parameterName,
      userMessageGlobalisationCode: `validation.msg.${resource}.${parameterName}.${code}`,
      defaultUserMessage: message,
      requirementId: reqForField(resource, parameterName),
    },
  ]);

const codeOf = (issue: z.core.$ZodIssue): string => {
  if (issue.code === 'custom')
    return String((issue.params as { code?: string } | undefined)?.code ?? 'invalid');
  if (issue.code === 'invalid_type') return issue.input === undefined ? 'cannot.be.blank' : 'invalid.type';
  if (issue.code === 'too_small') {
    if (issue.origin === 'string') return 'cannot.be.blank';
    if (issue.origin === 'array') return 'cannot.be.empty';
    return issue.inclusive ? 'must.be.greater.than.or.equal.to.min' : 'must.be.greater.than.zero';
  }
  if (issue.code === 'too_big')
    return issue.origin === 'string' ? 'exceeds.max.length' : 'must.be.less.than.or.equal.to.max';
  if (issue.code === 'invalid_value') return 'is.not.one.of.expected.enumerations';
  if (issue.code === 'invalid_format') return 'invalid.date.format';
  return issue.code;
};

const globalCode = (resource: string, parameterName: string, code: string) =>
  code.startsWith('error.msg.') ? code : `validation.msg.${resource}.${parameterName}.${code}`;

export function fromZod(resource: string, error: z.ZodError): ApiFailure {
  const errors = error.issues.map((issue) => {
    const parameterName = issue.path.filter((p) => typeof p === 'string').join('.') || 'body';
    const leaf = String([...issue.path].reverse().find((p) => typeof p === 'string') ?? parameterName);
    return {
      parameterName,
      userMessageGlobalisationCode: globalCode(resource, parameterName, codeOf(issue)),
      defaultUserMessage: issue.message,
      requirementId: reqForField(resource, leaf),
    };
  });
  return new ApiFailure(400, VALIDATION_CODE, 'Validation errors exist.', errors);
}

export function parse<T extends z.ZodType>(resource: string, schema: T, data: unknown): z.output<T> {
  const result = schema.safeParse(data ?? {});
  if (!result.success) throw fromZod(resource, result.error);
  return result.data;
}

export function errorHandler(err: FastifyError | ApiFailure, _req: FastifyRequest, reply: FastifyReply) {
  if (err instanceof ApiFailure) {
    const body: ApiError = {
      developerMessage: err.message,
      httpStatusCode: String(err.status),
      defaultUserMessage: err.message,
      userMessageGlobalisationCode: err.code,
      errors: err.errors,
    };
    return reply.status(err.status).send(body);
  }
  const status = (err as FastifyError).statusCode ?? 500;
  if (status < 500) {
    return reply.status(status).send({
      developerMessage: err.message,
      httpStatusCode: String(status),
      defaultUserMessage: status === 400 ? 'JSON no válido' : err.message,
      userMessageGlobalisationCode: status === 400 ? 'error.msg.invalid.json' : 'error.msg.request',
      errors: [],
    });
  }
  _req.log.error(err);
  return reply.status(500).send({
    developerMessage: 'Error interno',
    httpStatusCode: '500',
    defaultUserMessage: 'Error interno',
    userMessageGlobalisationCode: 'error.msg.platform.server.side.error',
    errors: [],
  });
}
