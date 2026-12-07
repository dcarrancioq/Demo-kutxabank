package org.keycloak.banking;

import java.util.List;

/**
 * Synthetic Banking Landscape Integration Descriptor for `iam-autenticacion-sca` (`keycloak`).
 * Explicitly documents outbound banking calls and inbound consumers for AS-IS discovery.
 */
public final class IamScaBankingClientsConfig {

    public static final String SOURCE_APP = "iam-autenticacion-sca";

    public record OutboundDependency(String targetApp, String protocol, String endpoint, String purpose) {}
    public record InboundConsumer(String sourceApp, String protocol, String contract) {}

    public static final List<OutboundDependency> OUTBOUND_DEPENDENCIES = List.of(
        new OutboundDependency("criptografia-hsm-claves", "PKCS#11/HSM", "hsm://criptografia-hsm-claves.bank.internal:1500", "Firma de tokens JWT/JWK y gestión de claves privadas en HSM"),
        new OutboundDependency("ciberseguridad-siem-soc", "Syslog/CEF", "https://ciberseguridad-siem-soc.bank.internal/api/v1/iam-events", "Envío de eventos de login, fallos MFA y cambios de rol")
    );

    public static final List<InboundConsumer> INBOUND_CONSUMERS = List.of(
        new InboundConsumer("api-gateway-config", "OIDC-Introspect", "Validación de tokens en perímetro"),
        new InboundConsumer("banca-online-web", "OIDC/SCA", "Login y firma fuerte PSD2 web"),
        new InboundConsumer("banca-movil-app", "OIDC/Biometría", "Login biométrico y SCA push"),
        new InboundConsumer("portal-open-banking-psd2", "OIDC/FAPI", "Consentimientos OAuth2 FAPI"),
        new InboundConsumer("bff-canales-digitales", "OIDC", "Introspección de sesiones"),
        new InboundConsumer("onboarding-digital-kyc", "OIDC/AdminAPI", "Alta de identidades digitales"),
        new InboundConsumer("mdm-dato-maestro-cliente", "OIDC/SCIM", "SSO corporativo y SCIM")
    );

    public static String resolveEndpoint(String targetApp) {
        return OUTBOUND_DEPENDENCIES.stream()
            .filter(d -> d.targetApp().equals(targetApp))
            .findFirst()
            .map(OutboundDependency::endpoint)
            .orElseThrow(() -> new IllegalArgumentException("Unknown banking dependency: " + targetApp));
    }
}
