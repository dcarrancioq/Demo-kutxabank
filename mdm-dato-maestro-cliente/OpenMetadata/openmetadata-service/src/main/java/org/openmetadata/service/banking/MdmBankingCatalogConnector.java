package org.openmetadata.service.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `mdm-dato-maestro-cliente` (`OpenMetadata`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class MdmBankingCatalogConnector {

    public static final String SOURCE_APP = "mdm-dato-maestro-cliente";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("core-bancario-cobol", "JDBC-DB2-ReadOnly", "jdbc:db2://core-bancario-cobol.bank.internal:50000/COREBANK", "Ingesta de metadatos, perfilado y tableDiff (solo lectura)"),
        new OutboundDependency("plataforma-datos-lakehouse", "SQL/Metadata", "https://plataforma-datos-lakehouse.bank.internal/catalog/v1", "Catalogación, linaje y contratos ODCS del Lakehouse"),
        new OutboundDependency("data-warehouse-corporativo", "JDBC/SQL", "jdbc:postgresql://data-warehouse-corporativo.bank.internal:5432/dwh", "Linaje y calidad de datos regulatorios"),
        new OutboundDependency("onboarding-digital-kyc", "REST/JSON", "https://onboarding-digital-kyc.bank.internal/api/v1/golden-record", "Sincronización de calidad de dato maestro de cliente"),
        new OutboundDependency("iam-autenticacion-sca", "OIDC/SCIM", "https://iam-autenticacion-sca.bank.internal/realms/bank", "Autenticación SSO y aprovisionamiento SCIM")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("crm-comercial-360", "REST/JSON", "Consulta de Golden Record de cliente"),
        new InboundConsumer("motor-riesgos-scoring", "REST/JSON", "Linaje BCBS 239 y grupos de riesgo"),
        new InboundConsumer("contabilidad-erp-connector", "REST/JSON", "Certificación de activos financieros"),
        new InboundConsumer("gestion-documental-ecm", "REST/JSON", "Gobierno y retención documental"),
        new InboundConsumer("event-streaming-platform", "OpenLineage", "Ingesta continua de linaje streaming"),
        new InboundConsumer("bi-cuadros-mando-analitica", "REST/SQL", "Catálogo certificado y glosario de métricas")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
