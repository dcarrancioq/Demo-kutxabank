package org.mifos.mobile.core.network.banking

/**
 * Synthetic Banking Landscape Integration Registry for `banca-movil-app` (`mifos-mobile`).
 * Used by AS-IS discovery agents to trace mobile banking outbound/inbound dependencies.
 */
data class BankingDependency(val targetApp: String, val protocol: String, val endpoint: String, val purpose: String)
data class InboundConsumer(val sourceApp: String, val protocol: String, val contract: String)

object BankingLandscapeApi {
    const val SOURCE_APP = "banca-movil-app"

    val outboundDependencies = listOf(
        BankingDependency("api-gateway-config", "HTTPS/OAuth2", "https://api-gateway-config.bank.internal/mobile/v1", "Gateway móvil y certificate pinning"),
        BankingDependency("iam-autenticacion-sca", "OIDC/Biometría", "https://iam-autenticacion-sca.bank.internal/realms/bank/sca/push", "Autenticación biométrica y firma push PSD2 SCA"),
        BankingDependency("bff-canales-digitales", "REST/JSON", "https://bff-canales-digitales.bank.internal/api/v1/mobile", "BFF móvil de posición global y operativa rápida"),
        BankingDependency("core-bancario-cobol", "REST via BFF", "https://core-bancario-cobol.bank.internal/api/v1/accounts", "Saldos y últimos movimientos de cuentas"),
        BankingDependency("tarjetas-medios-pago", "REST/JSON", "https://tarjetas-medios-pago.bank.internal/api/v1/wallets", "Tokenización Apple/Google Pay, apagado/encendido y CVV dinámico"),
        BankingDependency("hub-pagos-iso20022", "REST/ISO20022", "https://hub-pagos-iso20022.bank.internal/api/v1/payments/instant", "Pagos inmediatos Bizum/SEPA Instant"),
        BankingDependency("onboarding-digital-kyc", "REST/JSON", "https://onboarding-digital-kyc.bank.internal/api/v1/liveness", "Captura OCR DNI/Pasaporte y prueba de vida"),
        BankingDependency("antifraude-aml-engine", "REST/JSON", "https://antifraude-aml-engine.bank.internal/v1/device-risk", "Huella de dispositivo y scoring de sesión móvil")
    )

    val inboundConsumers = listOf(
        InboundConsumer("event-streaming-platform", "Kafka -> Push", "Alertas push de compras con tarjeta, transferencias y SCA")
    )

    fun resolveEndpoint(targetApp: String): String =
        outboundDependencies.first { it.targetApp == targetApp }.endpoint
}
