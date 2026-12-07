/**
 * Synthetic Banking Landscape Integration Contract for `contabilidad-erp-connector` (`bigcapital`).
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

export const BANKING_APP_ID = "contabilidad-erp-connector";

export const OUTBOUND_DEPENDENCIES: BankingOutboundDependency[] = [
  { targetApp: "reporting-regulatorio-batch", protocol: "SQL/MFT", endpoint: "sftp://reporting-regulatorio-batch.bank.internal/inbound/gl-balances", purpose: "Balances y estados financieros para FINREP/COREP/BdE" },
  { targetApp: "data-warehouse-corporativo", protocol: "JDBC/Batch", endpoint: "jdbc:postgresql://data-warehouse-corporativo.bank.internal:5432/finance_gl", purpose: "Carga diaria del Libro Mayor y analítica P&L" },
  { targetApp: "mdm-dato-maestro-cliente", protocol: "REST/JSON", endpoint: "https://mdm-dato-maestro-cliente.bank.internal/api/v1/lineage", purpose: "Linaje financiero y certificación BCBS 239" }
];

export const INBOUND_CONSUMERS: BankingInboundConsumer[] = [
  { sourceApp: "core-bancario-cobol", protocol: "MFT/MQ", contract: "Asientos EOD de cuentas, intereses y comisiones" },
  { sourceApp: "gestion-hipotecaria-core", protocol: "REST/MFT", contract: "Asientos de préstamos, devengos y provisiones" },
  { sourceApp: "tarjetas-medios-pago", protocol: "MFT/Batch", contract: "Liquidación y clearing de tarjetas" },
  { sourceApp: "hub-pagos-iso20022", protocol: "MFT/REST", contract: "Conciliación de cámaras de pagos" },
  { sourceApp: "tesoreria-mercados-adapter", protocol: "MFT/Batch", contract: "Mark-to-Market de tesorería y derivados" },
  { sourceApp: "transferencia-ficheros-mft", protocol: "SFTP/Batch", contract: "Ingesta consolidada de ficheros contables" }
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
