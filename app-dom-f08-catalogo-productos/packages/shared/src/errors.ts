// Formato de error heredado del AS-IS (PlatformApiDataValidationException / PlatformDataIntegrityException).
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

export const VALIDATION_CODE = 'validation.msg.validation.errors.exist';
