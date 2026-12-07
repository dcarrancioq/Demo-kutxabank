package quickfix.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `tesoreria-mercados-adapter` (`quickfixj`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class TreasuryMarketsBankingBridge {

    public static final String SOURCE_APP = "tesoreria-mercados-adapter";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("motor-riesgos-scoring", "REST/JSON", "https://motor-riesgos-scoring.bank.internal/api/v1/market-risk/var", "Cálculo de VaR, límites de contrapartida y sensibilidades"),
        new OutboundDependency("contabilidad-erp-connector", "MFT/Batch", "sftp://contabilidad-erp-connector.bank.internal/inbound/treasury-mtm", "Contabilización diaria Mark-to-Market y derivados"),
        new OutboundDependency("plataforma-datos-lakehouse", "Batch/Kafka", "kafka://event-streaming-platform.bank.internal:9092/bank.markets.trades", "Ingesta de ejecuciones FIX y curvas de mercado"),
        new OutboundDependency("core-bancario-cobol", "IBM-MQ", "mq://core-bancario-cobol.bank.internal:1414/QM.TREASURY.SETTLE", "Liquidación de tesorería y divisas FX")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("esb-orquestacion-soa", "FIX/SOAP", "Órdenes de tesorería y cobertura FX"),
        new InboundConsumer("custodia-valores-broker", "REST/FIX", "Ejecución de órdenes en mercados financieros")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
