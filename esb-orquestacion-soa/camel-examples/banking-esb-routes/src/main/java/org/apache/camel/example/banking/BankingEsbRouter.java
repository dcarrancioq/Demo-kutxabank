package org.apache.camel.example.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `esb-orquestacion-soa` (`camel-examples`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class BankingEsbRouter {

    public static final String SOURCE_APP = "esb-orquestacion-soa";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("core-bancario-cobol", "CICS-CTG/MQ", "cics://core-bancario-cobol.bank.internal:1435", "Puente principal hacia Core COBOL/CICS"),
        new OutboundDependency("gestion-hipotecaria-core", "REST/CICS", "https://gestion-hipotecaria-core.bank.internal/fineract-provider/api/v1", "Orquestación de consultas y altas hipotecarias"),
        new OutboundDependency("tarjetas-medios-pago", "ISO8583/MQ", "mq://tarjetas-medios-pago.bank.internal:1414/QM.CARDS", "Integración con procesador de tarjetas"),
        new OutboundDependency("hub-pagos-iso20022", "ISO20022/MQ", "mq://hub-pagos-iso20022.bank.internal:1414/QM.PAYMENTS", "Enrutamiento de pagos SEPA y SWIFT"),
        new OutboundDependency("tesoreria-mercados-adapter", "FIX/SOAP", "http://tesoreria-mercados-adapter.bank.internal:8080/fix", "Integración de tesorería y divisas"),
        new OutboundDependency("gestion-documental-ecm", "CMIS/REST", "https://gestion-documental-ecm.bank.internal/api/documents", "Archivo documental corporativo"),
        new OutboundDependency("transferencia-ficheros-mft", "SFTP/MFT", "sftp://transferencia-ficheros-mft.bank.internal/esb-batch", "Orquestación de transferencias batch")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("bff-canales-digitales", "SOAP/REST", "Orquestación desde canales digitales"),
        new InboundConsumer("portal-open-banking-psd2", "SOAP/XML", "Consultas AIS desde Open Banking"),
        new InboundConsumer("red-cajeros-atm-tpv", "CICS-CTG", "Consultas de cajeros"),
        new InboundConsumer("crm-comercial-360", "SOAP/REST", "Posición comercial de cliente"),
        new InboundConsumer("onboarding-digital-kyc", "IBM-MQ", "Alta de cliente y cuenta en Core"),
        new InboundConsumer("orquestacion-bpm-reglas", "SOAP/REST", "Callbacks de expedientes BPM"),
        new InboundConsumer("oficinas-terminal-financiero", "SOAP/MQ", "Operativa de sucursales")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
