package org.flowable.engine.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `orquestacion-bpm-reglas` (`flowable-engine`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class BankingBpmServiceRegistry {

    public static final String SOURCE_APP = "orquestacion-bpm-reglas";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("motor-riesgos-scoring", "REST/JSON", "https://motor-riesgos-scoring.bank.internal/api/v1/decision/evaluate", "Evaluación automática de riesgo en compuertas DMN"),
        new OutboundDependency("gestion-documental-ecm", "CMIS/REST", "https://gestion-documental-ecm.bank.internal/api/documents/workflows", "Archivado de expedientes, aprobaciones y actas"),
        new OutboundDependency("esb-orquestacion-soa", "SOAP/REST", "http://esb-orquestacion-soa.bank.internal:8080/camel/bpm-callbacks", "Ejecución de altas y modificaciones en sistemas producto"),
        new OutboundDependency("antifraude-aml-engine", "REST/JSON", "https://antifraude-aml-engine.bank.internal/v1/cases/escalate", "Escalado de expedientes con alertas de cumplimiento")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("crm-comercial-360", "REST/JSON", "Inicio de procesos de reclamación y contratación"),
        new InboundConsumer("originacion-hipotecas-bpm", "DMN/REST", "Evaluación de reglas de elegibilidad y comité hipotecario")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
