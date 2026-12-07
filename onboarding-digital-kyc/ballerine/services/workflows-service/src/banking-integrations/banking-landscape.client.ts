/**
 * Synthetic Banking Landscape Integration Contract for `onboarding-digital-kyc` (`ballerine`).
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

export const BANKING_APP_ID = "onboarding-digital-kyc";

export const OUTBOUND_DEPENDENCIES: BankingOutboundDependency[] = [
  { targetApp: "antifraude-aml-engine", protocol: "REST/JSON", endpoint: "https://antifraude-aml-engine.bank.internal/v1/kyc/screen", purpose: "Comprobación obligatoria PEP, sanciones y listas PBC-FT" },
  { targetApp: "iam-autenticacion-sca", protocol: "OIDC/REST", endpoint: "https://iam-autenticacion-sca.bank.internal/admin/realms/bank/users", purpose: "Alta de credenciales digitales y enrolamiento SCA" },
  { targetApp: "esb-orquestacion-soa", protocol: "IBM-MQ/REST", endpoint: "http://esb-orquestacion-soa.bank.internal:8080/camel/onboarding", purpose: "Alta de persona y cuenta inicial en Core Bancario" },
  { targetApp: "gestion-documental-ecm", protocol: "CMIS/REST", endpoint: "https://gestion-documental-ecm.bank.internal/api/documents/kyc", purpose: "Custodia de DNI/Pasaporte, vídeo-identificación y contrato eIDAS" },
  { targetApp: "mdm-dato-maestro-cliente", protocol: "REST/JSON", endpoint: "https://mdm-dato-maestro-cliente.bank.internal/api/v1/customers/golden", purpose: "Registro de golden record de cliente" },
  { targetApp: "crm-comercial-360", protocol: "REST/JSON", endpoint: "https://crm-comercial-360.bank.internal/api/v1/leads/convert", purpose: "Creación de ficha comercial del nuevo cliente" }
];

export const INBOUND_CONSUMERS: BankingInboundConsumer[] = [
  { sourceApp: "api-gateway-config", protocol: "HTTPS", contract: "Flujo público de alta digital de nuevos clientes" },
  { sourceApp: "banca-online-web", protocol: "REST/JSON", contract: "Renovación documental KYC" },
  { sourceApp: "banca-movil-app", protocol: "REST/JSON", contract: "Alta móvil con OCR y prueba de vida" }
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
