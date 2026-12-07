package de.adorsys.psd2.xs2a.service.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `portal-open-banking-psd2` (`xs2a`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class BankingLandscapeAdapter {

    public static final String SOURCE_APP = "portal-open-banking-psd2";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("iam-autenticacion-sca", "OIDC/FAPI", "https://iam-autenticacion-sca.bank.internal/realms/psd2/fapi", "Consentimientos OAuth2 FAPI y SCA para TPPs"),
        new OutboundDependency("esb-orquestacion-soa", "SOAP/XML", "http://esb-orquestacion-soa.bank.internal:8080/services/ais", "Consulta AIS de cuentas y movimientos en Core"),
        new OutboundDependency("core-bancario-cobol", "CICS via ESB", "https://core-bancario-cobol.bank.internal/api/v1/ais/balances", "Confirmación de fondos PIIS y saldos"),
        new OutboundDependency("hub-pagos-iso20022", "REST/ISO20022", "https://hub-pagos-iso20022.bank.internal/api/v1/pis/sepa", "Iniciación de pagos PIS desde terceros regulados"),
        new OutboundDependency("antifraude-aml-engine", "REST/JSON", "https://antifraude-aml-engine.bank.internal/v1/psd2/tx-monitoring", "Análisis de fraude TRA (Transaction Risk Analysis)")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("api-gateway-config", "HTTPS/mTLS", "Validación de certificados eIDAS QWAC/QSEAL de TPPs")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
