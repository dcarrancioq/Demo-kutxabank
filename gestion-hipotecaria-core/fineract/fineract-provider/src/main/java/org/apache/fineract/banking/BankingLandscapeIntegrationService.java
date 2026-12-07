package org.apache.fineract.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `gestion-hipotecaria-core` (`fineract`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class BankingLandscapeIntegrationService {

    public static final String SOURCE_APP = "gestion-hipotecaria-core";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("core-bancario-cobol", "CICS-CTG", "cics://core-bancario-cobol.bank.internal:1435/LOANPOST", "Desembolso de capital y adeudo de cuotas en cuenta vista"),
        new OutboundDependency("motor-riesgos-scoring", "REST/JSON", "https://motor-riesgos-scoring.bank.internal/api/v1/credit/pd-lgd", "Cálculo de rating, PD/LGD y provisiones IFRS 9"),
        new OutboundDependency("recobros-morosidad-adjudicados", "IBM-MQ", "mq://recobros-morosidad-adjudicados.bank.internal:1414/QM.ARREARS", "Traspaso de expedientes >90 días de mora"),
        new OutboundDependency("contabilidad-erp-connector", "REST/MFT", "https://contabilidad-erp-connector.bank.internal/api/v1/journal-entries", "Asientos de devengo de intereses, comisiones y deterioro"),
        new OutboundDependency("gestion-documental-ecm", "CMIS/REST", "https://gestion-documental-ecm.bank.internal/api/documents/mortgages", "Custodia de FEIN, FIAE, escrituras y tasaciones LCCI"),
        new OutboundDependency("event-streaming-platform", "Kafka", "kafka://event-streaming-platform.bank.internal:9092/bank.lending.events", "Publicación de eventos de originación y amortización")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("banca-online-web", "REST/JSON", "Consulta de préstamos y simulaciones"),
        new InboundConsumer("bff-canales-digitales", "REST/JSON", "Posición de préstamos para canales digitales"),
        new InboundConsumer("originacion-hipotecas-bpm", "REST/CICS", "Alta formalizada de expedientes hipotecarios"),
        new InboundConsumer("esb-orquestacion-soa", "CICS/REST", "Consultas desde oficinas y procesos corporativos")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
