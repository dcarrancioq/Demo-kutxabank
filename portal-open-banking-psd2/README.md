# portal-open-banking-psd2
Portal Open Banking regulatorio (PSD2: AISP cuentas, PISP iniciación de pagos y gestión de consentimientos).
Recibe tráfico mTLS desde `api-gateway-config`, valida consentimientos con `iam-autenticacion-sca` y enruta consultas/pagos hacia `esb-orquestacion-soa` y `hub-pagos-iso20022`.
