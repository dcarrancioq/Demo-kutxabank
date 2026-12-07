package com.prowidesoftware.swift.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `hub-pagos-iso20022` (`prowide-iso20022`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class PaymentHubBankingRouter {

    public static final String SOURCE_APP = "hub-pagos-iso20022";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("antifraude-aml-engine", "REST/JSON", "https://antifraude-aml-engine.bank.internal/v1/sanctions/screen", "Screening AML/OFAC/UE obligatorio previo a liquidación"),
        new OutboundDependency("core-bancario-cobol", "IBM-MQ", "mq://core-bancario-cobol.bank.internal:1414/QM.CORE.PAYMENTS", "Cargo/abono en cuentas del Core Bancario"),
        new OutboundDependency("esb-orquestacion-soa", "IBM-MQ/ISO20022", "mq://esb-orquestacion-soa.bank.internal:1414/QM.ESB.SEPA", "Orquestación de pagos multicanal y retornos"),
        new OutboundDependency("event-streaming-platform", "Kafka", "kafka://event-streaming-platform.bank.internal:9092/bank.payments.iso20022", "Eventos pacs.008, pacs.002 y camt.053"),
        new OutboundDependency("contabilidad-erp-connector", "MFT/REST", "https://contabilidad-erp-connector.bank.internal/api/v1/clearing/sepa", "Conciliación de cámaras Iberpay, TARGET2 y SWIFT")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("banca-online-web", "REST/ISO20022", "Transferencias SEPA y periódicas desde web"),
        new InboundConsumer("banca-movil-app", "REST/ISO20022", "Pagos inmediatos desde móvil"),
        new InboundConsumer("portal-open-banking-psd2", "REST/ISO20022", "Órdenes PIS iniciadas por TPPs"),
        new InboundConsumer("bff-canales-digitales", "REST/JSON", "Estado de pagos y Verification of Payee"),
        new InboundConsumer("comercio-exterior-avales", "REST/SWIFT", "Pagos internacionales CBPR+")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
