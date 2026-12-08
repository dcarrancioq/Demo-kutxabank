/** Acceso tipado a la especificación DOM-F04 sincronizada (scripts/sync-spec.mjs). */
import rules from './generated/validation-rules.json';
import supported from './generated/supported-params.json';
import jobs from './generated/jobs.json';
import configurations from './generated/configurations.json';
import permissions from './generated/permissions.json';
import events from './generated/events.json';
import dataModel from './generated/data-model.json';
import operations from './generated/operations.json';

export type ValidationRule = { id: string; param: string | null; constraints: string[] };
export const VALIDATION_RULES = rules as unknown as Record<string, ValidationRule[]>;
export const SUPPORTED_PARAMS = supported as Record<string, string[]>;
export const JOBS = jobs as {
  jobs: { requirement: string; name: string; displayName: string; cron: string; active: boolean }[];
  steps: { requirement: string; stepName: string; stepDescription: string }[];
};
export const CONFIGURATIONS = configurations as {
  requirement: string;
  name: string;
  description: string;
  value: number | null;
  enabled: boolean;
  trapDoor: boolean;
}[];
export const PERMISSIONS = permissions as { requirement: string; code: string }[];
export const EVENTS = events as { name: string; description: string }[];
export const DATA_MODEL = dataModel as { name: string; columns: string[]; requirement: string }[];

export type InheritedOperation = {
  method: string;
  path: string;
  operationId: string;
  summary: string;
  asIs: {
    class: string;
    method: string;
    file: string;
    line: number;
    application: string;
    permissions: string[];
    requirements: string[];
  };
};
/** Las 91 operaciones HTTP heredadas del contrato DOM-F04 (contracts/openapi.json). */
export const OPERATIONS = operations as InheritedOperation[];

export const DOMAIN = {
  id: 'DOM-F04',
  name: 'Depósitos y Ahorro',
  status: 'PROPOSED',
  asIsApplication: 'APP-009 Ahorro y depósitos',
} as const;

export type ApiParamError = {
  parameterName: string;
  userMessageGlobalisationCode: string;
  defaultUserMessage: string;
  requirementId?: string;
};
export type ApiError = {
  developerMessage: string;
  httpStatusCode: string;
  defaultUserMessage: string;
  userMessageGlobalisationCode: string;
  errors: ApiParamError[];
};
