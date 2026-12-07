/**
 * Synthetic Banking Landscape Integration Contract for `banca-privada-patrimonios` (`ghostfolio`).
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

export const BANKING_APP_ID = "banca-privada-patrimonios";

export const OUTBOUND_DEPENDENCIES: BankingOutboundDependency[] = [
  { targetApp: "custodia-valores-broker", protocol: "REST/JSON", endpoint: "https://custodia-valores-broker.bank.internal/api/v1/positions", purpose: "Posiciones custodiadas, dividendos y eventos corporativos" },
  { targetApp: "gestion-activos-pensiones-seguros", protocol: "REST/JSON", endpoint: "https://gestion-activos-pensiones-seguros.bank.internal/api/v1/funds", purpose: "Valor liquidativo NAV de fondos y planes" },
  { targetApp: "crm-comercial-360", protocol: "REST/JSON", endpoint: "https://crm-comercial-360.bank.internal/api/v1/private-banking", purpose: "Perfil MiFID II, idoneidad y visitas de banquero privado" },
  { targetApp: "core-bancario-cobol", protocol: "REST via ESB", endpoint: "https://core-bancario-cobol.bank.internal/api/v1/cash-accounts", purpose: "Liquidez en cuenta corriente asociada a cartera" },
  { targetApp: "motor-riesgos-scoring", protocol: "REST/JSON", endpoint: "https://motor-riesgos-scoring.bank.internal/api/v1/portfolio-risk", purpose: "Volatilidad, VaR de cartera y límites MiFID" }
];

export const INBOUND_CONSUMERS: BankingInboundConsumer[] = [
  { sourceApp: "api-gateway-config", protocol: "HTTPS", contract: "Acceso de banqueros privados y clientes VIP" },
  { sourceApp: "banca-online-web", protocol: "REST/JSON", contract: "Visualización integrada de carteras" },
  { sourceApp: "bff-canales-digitales", protocol: "REST/JSON", contract: "Resumen patrimonial en posición global" }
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
