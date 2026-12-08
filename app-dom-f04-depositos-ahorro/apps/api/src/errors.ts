import type { FastifyError, FastifyReply, FastifyRequest } from 'fastify';
import type { ApiError, ApiParamError } from '@f04/shared';

/** Error con el mismo contrato JSON que las excepciones de plataforma del AS-IS. */
export class ApiFailure extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public errors: ApiParamError[] = [],
    public userMessage = message,
  ) {
    super(message);
  }
}

const p = (parameterName: string, code: string, message: string, requirementId?: string): ApiParamError => ({
  parameterName,
  userMessageGlobalisationCode: code,
  defaultUserMessage: message,
  ...(requirementId ? { requirementId } : {}),
});

export const VALIDATION = 'validation.msg.validation.errors.exist';

export const validationErrors = (errors: ApiParamError[]) =>
  new ApiFailure(
    400,
    VALIDATION,
    'The request was invalid. This typically will happen due to validation errors which are provided.',
    errors,
    'Validation errors exist.',
  );

export const invalid = (
  resource: string,
  param: string,
  suffix: string,
  message: string,
  requirementId?: string,
) => validationErrors([p(param, `validation.msg.${resource}.${param}.${suffix}`, message, requirementId)]);

export const unsupportedParam = (names: string[]) =>
  validationErrors(names.map((n) => p(n, 'error.msg.parameter.unsupported', n)));

export const unsupportedQuery = (name: string, value: unknown) =>
  validationErrors([
    p(
      name,
      'error.msg.query.parameter.value.unsupported',
      `The query parameter ${name} has an unsupported value of: ${String(value)}`,
    ),
  ]);

/** Violación de regla de negocio (PlatformApiDataValidationException / AbstractPlatformDomainRuleException → HTTP 403). */
export const domainRule = (code: string, message: string, parameterName = 'id') =>
  new ApiFailure(
    403,
    'validation.msg.domain.rule.violation',
    'Request was understood but caused a domain rule violation.',
    [p(parameterName, code, message)],
    'Errors contain reason for domain rule violation.',
  );

/** Regla de negocio que el AS-IS notifica como error de validación (HTTP 400 con código propio). */
export const businessValidation = (code: string, message: string, parameterName = 'id') =>
  validationErrors([p(parameterName, code, message)]);

export const notFound = (code: string, message: string) =>
  new ApiFailure(
    404,
    'error.msg.resource.not.found',
    'The requested resource is not available.',
    [p('id', code, message)],
    'The requested resource is not available.',
  );

export const dataIntegrity = (code: string, message: string, parameterName = 'name') =>
  new ApiFailure(403, code, message, [p(parameterName, code, message)]);

export function errorHandler(err: FastifyError | ApiFailure, req: FastifyRequest, reply: FastifyReply) {
  if (err instanceof ApiFailure) {
    const body: ApiError = {
      developerMessage: err.message,
      httpStatusCode: String(err.status),
      defaultUserMessage: err.userMessage,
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
      defaultUserMessage: status === 400 ? 'Invalid JSON' : err.message,
      userMessageGlobalisationCode: status === 400 ? 'error.msg.invalid.json' : 'error.msg.request',
      errors: [],
    });
  }
  req.log.error(err);
  return reply.status(500).send({
    developerMessage: 'Error interno',
    httpStatusCode: '500',
    defaultUserMessage: 'Error interno',
    userMessageGlobalisationCode: 'error.msg.platform.server.side.error',
    errors: [],
  });
}
