# antifraude-aml-engine
Motor de prevención de fraude en tiempo real y cumplimiento PBC-FT / AML.
Consume tópicos Kafka de `event-streaming-platform` (`bank.payments.initiated.v1` y `bank.cards.authorizations.v1`), ofrece API síncrona a `hub-pagos-iso20022` y `onboarding-digital-kyc`, y publica alertas en `bank.risk.alerts.aml.v1`.
