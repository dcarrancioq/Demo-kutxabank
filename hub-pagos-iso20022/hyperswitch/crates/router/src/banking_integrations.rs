//! Synthetic Banking Landscape Integration Registry for `hub-pagos-iso20022` (`hyperswitch`).
//! Declares outbound banking dependencies and inbound consumers for AS-IS discovery.

pub const SOURCE_APP: &str = "hub-pagos-iso20022";

#[derive(Debug, Clone, Copy)]
pub struct BankingDependency {
    pub target_app: &'static str,
    pub protocol: &'static str,
    pub endpoint: &'static str,
    pub purpose: &'static str,
}

#[derive(Debug, Clone, Copy)]
pub struct InboundConsumer {
    pub source_app: &'static str,
    pub protocol: &'static str,
    pub contract: &'static str,
}

pub const OUTBOUND_DEPENDENCIES: &[BankingDependency] = &[
    BankingDependency { target_app: "antifraude-aml-engine", protocol: "REST/JSON", endpoint: "https://antifraude-aml-engine.bank.internal/v1/payments/fraud-check", purpose: "Validación antifraude y sanciones antes de enrutar pago" },
    BankingDependency { target_app: "core-bancario-cobol", protocol: "REST/MQ", endpoint: "https://core-bancario-cobol.bank.internal/api/v1/settlement", purpose: "Liquidación contra cuentas de liquidación del Core" },
    BankingDependency { target_app: "tarjetas-medios-pago", protocol: "REST/ISO8583", endpoint: "https://tarjetas-medios-pago.bank.internal/api/v1/acquiring", purpose: "Enrutamiento de pagos con tarjeta y tokenización" },
    BankingDependency { target_app: "criptografia-hsm-claves", protocol: "PKCS#11", endpoint: "hsm://criptografia-hsm-claves.bank.internal:1500", purpose: "Tokenización PCI-DSS y firma de mensajes" },
    BankingDependency { target_app: "event-streaming-platform", protocol: "Kafka", endpoint: "kafka://event-streaming-platform.bank.internal:9092/bank.payments.switch", purpose: "Streaming de eventos de autorización, captura y disputas" },
    BankingDependency { target_app: "contabilidad-erp-connector", protocol: "REST/JSON", endpoint: "https://contabilidad-erp-connector.bank.internal/api/v1/reconciliation", purpose: "Conciliación de liquidaciones multi-adquirente" }
];

pub const INBOUND_CONSUMERS: &[InboundConsumer] = &[
    InboundConsumer { source_app: "bff-canales-digitales", protocol: "REST/JSON", contract: "Checkout y pagos digitales de comercios" },
    InboundConsumer { source_app: "portal-open-banking-psd2", protocol: "REST/JSON", contract: "Iniciación de pagos A2A" },
    InboundConsumer { source_app: "esb-orquestacion-soa", protocol: "REST/MQ", contract: "Enrutamiento de cobros y reembolsos" }
];

pub fn resolve_endpoint(target_app: &str) -> Option<&'static str> {
    OUTBOUND_DEPENDENCIES
        .iter()
        .find(|d| d.target_app == target_app)
        .map(|d| d.endpoint)
}
