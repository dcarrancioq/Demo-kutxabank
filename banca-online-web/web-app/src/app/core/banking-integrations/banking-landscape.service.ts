/**
 * Synthetic Banking Landscape Integration Contract for `banca-online-web` (`web-app`).
 * Declares outbound service calls and inbound consumers for AS-IS dependency discovery.
 */
export interface BankingOutboundDependency {
  targetApp: string;
  protocol: string;
  endpoint: string;
  purpose: string;
}

export interface BankingInboundConsumer {
  sourceApp: string;
  protocol: string;
  contract: string;
}

export const BANKING_APP_ID = "banca-online-web";

export const OUTBOUND_DEPENDENCIES: BankingOutboundDependency[] = [
  { targetApp: "api-gateway-config", protocol: "HTTPS/OAuth2", endpoint: "https://api-gateway-config.bank.internal/v1", purpose: "Enrutamiento norte-sur y rate limiting" },
  { targetApp: "iam-autenticacion-sca", protocol: "OIDC/SCA", endpoint: "https://iam-autenticacion-sca.bank.internal/realms/bank/protocol/openid-connect", purpose: "Autenticación federada y firma fuerte PSD2 SCA" },
  { targetApp: "bff-canales-digitales", protocol: "REST/JSON", endpoint: "https://bff-canales-digitales.bank.internal/api/v1/web", purpose: "Agregación de posición global y sesiones web" },
  { targetApp: "core-bancario-cobol", protocol: "REST via BFF/CICS", endpoint: "https://core-bancario-cobol.bank.internal/api/v1/accounts", purpose: "Consulta de cuentas, saldos, movimientos y extractos" },
  { targetApp: "gestion-hipotecaria-core", protocol: "REST/JSON", endpoint: "https://gestion-hipotecaria-core.bank.internal/fineract-provider/api/v1/loans", purpose: "Consulta de hipotecas, cuadros de amortización y simulaciones" },
  { targetApp: "tarjetas-medios-pago", protocol: "REST/JSON", endpoint: "https://tarjetas-medios-pago.bank.internal/api/v1/cards", purpose: "Gestión de tarjetas, límites, PIN, bloqueo y 3-D Secure" },
  { targetApp: "hub-pagos-iso20022", protocol: "REST/ISO20022", endpoint: "https://hub-pagos-iso20022.bank.internal/api/v1/payments/sepa", purpose: "Iniciación de transferencias SEPA, Instant y órdenes permanentes" },
  { targetApp: "banca-privada-patrimonios", protocol: "REST/JSON", endpoint: "https://banca-privada-patrimonios.bank.internal/api/v1/portfolio", purpose: "Posición de carteras, fondos y valores" },
  { targetApp: "onboarding-digital-kyc", protocol: "REST/JSON", endpoint: "https://onboarding-digital-kyc.bank.internal/api/v1/kyc", purpose: "Actualización documental KYC y alta digital" },
  { targetApp: "gestion-documental-ecm", protocol: "REST/CMIS", endpoint: "https://gestion-documental-ecm.bank.internal/api/documents", purpose: "Buzón documental, contratos firmados y recibos PDF" },
  { targetApp: "crm-comercial-360", protocol: "REST/JSON", endpoint: "https://crm-comercial-360.bank.internal/api/v1/offers", purpose: "Gestor asignado, citas y ofertas personalizadas" },
  { targetApp: "antifraude-aml-engine", protocol: "REST/JSON", endpoint: "https://antifraude-aml-engine.bank.internal/v1/risk/score", purpose: "Validación antifraude previa a transferencias de alto importe" }
];

export const INBOUND_CONSUMERS: BankingInboundConsumer[] = [
  { sourceApp: "api-gateway-config", protocol: "HTTPS", contract: "SPA Frontend served behind Kong/WAF" },
  { sourceApp: "event-streaming-platform", protocol: "SSE/WebSocket", contract: "Notificaciones en tiempo real de movimientos y alertas" }
];

export class BankingLandscapeClient {
  getEndpoint(targetApp: string): string | undefined {
    return OUTBOUND_DEPENDENCIES.find((d) => d.targetApp === targetApp)?.endpoint;
  }

  async invokeDependency(targetApp: string, path: string, payload?: unknown): Promise<Response> {
    const base = this.getEndpoint(targetApp);
    if (!base) throw new Error(`Unknown banking dependency: ${targetApp}`);
    return fetch(`${base}${path}`, {
      method: payload ? "POST" : "GET",
      headers: { "Content-Type": "application/json", "X-Source-App": BANKING_APP_ID },
      body: payload ? JSON.stringify(payload) : undefined,
    });
  }
}
