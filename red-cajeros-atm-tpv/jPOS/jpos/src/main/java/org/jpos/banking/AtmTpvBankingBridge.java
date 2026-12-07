package org.jpos.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `red-cajeros-atm-tpv` (`jPOS`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class AtmTpvBankingBridge {

    public static final String SOURCE_APP = "red-cajeros-atm-tpv";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("tarjetas-medios-pago", "ISO8583/TCP", "tcp://tarjetas-medios-pago.bank.internal:8583", "Autorización 0100/0200 de retiradas ATM y compras TPV"),
        new OutboundDependency("criptografia-hsm-claves", "PKCS#11/HSM", "hsm://criptografia-hsm-claves.bank.internal:1500", "Verificación de PIN Block, ARQC y llaves de terminal"),
        new OutboundDependency("esb-orquestacion-soa", "CICS-CTG", "tcp://esb-orquestacion-soa.bank.internal:2006", "Consultas de saldo e ingresos en efectivo en cajeros"),
        new OutboundDependency("antifraude-aml-engine", "REST/JSON", "https://antifraude-aml-engine.bank.internal/v1/atm-velocity", "Control de velocidad y anomalías en cajeros")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("tarjetas-medios-pago", "ISO8583/TCP", "Respuestas de autorización 0110/0210 y reversos 0420")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
