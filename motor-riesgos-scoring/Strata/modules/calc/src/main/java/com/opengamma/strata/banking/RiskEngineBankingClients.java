package com.opengamma.strata.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `motor-riesgos-scoring` (`Strata`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class RiskEngineBankingClients {

    public static final String SOURCE_APP = "motor-riesgos-scoring";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("mdm-dato-maestro-cliente", "REST/JSON", "https://mdm-dato-maestro-cliente.bank.internal/api/v1/tables", "Consumo de dato maestro de cliente, grupos de riesgo y linaje BCBS 239"),
        new OutboundDependency("data-warehouse-corporativo", "JDBC/SQL", "jdbc:postgresql://data-warehouse-corporativo.bank.internal:5432/risk_mart", "Histórico de impagos, curvas y escenarios de estrés"),
        new OutboundDependency("reporting-regulatorio-batch", "Batch/SQL", "sftp://reporting-regulatorio-batch.bank.internal/inbound/basel-ifrs9", "Resultados de capital COREP, RWA y provisiones IFRS 9")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("gestion-hipotecaria-core", "REST/JSON", "Scoring hipotecario y PD/LGD"),
        new InboundConsumer("orquestacion-bpm-reglas", "REST/JSON", "Decisión automática de riesgo en expedientes BPM"),
        new InboundConsumer("tesoreria-mercados-adapter", "REST/JSON", "Valoración cuantitativa y VaR de mercado"),
        new InboundConsumer("banca-privada-patrimonios", "REST/JSON", "Riesgo y estrés de carteras"),
        new InboundConsumer("originacion-hipotecas-bpm", "REST/JSON", "Pre-scoring crediticio")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
