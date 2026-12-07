// Package banking declares synthetic banking landscape integrations for `antifraude-aml-engine` (`watchman`).
package banking

const SourceApp = "antifraude-aml-engine"

type OutboundDependency struct {
	TargetApp string
	Protocol  string
	Endpoint  string
	Purpose   string
}

type InboundConsumer struct {
	SourceApp string
	Protocol  string
	Contract  string
}

var OutboundDependencies = []OutboundDependency{
	{TargetApp: "event-streaming-platform", Protocol: "Kafka", Endpoint: "kafka://event-streaming-platform.bank.internal:9092/bank.aml.alerts", Purpose: "Publicación de alertas AML/fraude y bloqueos preventivos"},
	{TargetApp: "ciberseguridad-siem-soc", Protocol: "Syslog/REST", Endpoint: "https://ciberseguridad-siem-soc.bank.internal/api/v1/alerts/fraud", Purpose: "Correlación de fraude financiero con incidentes SOC"},
	{TargetApp: "reporting-regulatorio-batch", Protocol: "Batch/XML", Endpoint: "sftp://reporting-regulatorio-batch.bank.internal/inbound/sepblac", Purpose: "Generación de comunicaciones DMO y reportes SEPBLAC"},
	{TargetApp: "core-bancario-cobol", Protocol: "IBM-MQ", Endpoint: "mq://core-bancario-cobol.bank.internal:1414/QM.CORE.HOLD", Purpose: "Bloqueo preventivo de cuentas o fondos ante coincidencia sancionada"},
}

var InboundConsumers = []InboundConsumer{
	{SourceApp: "hub-pagos-iso20022", Protocol: "REST/JSON", Contract: "Screening obligatorio de transferencias SEPA/SWIFT"},
	{SourceApp: "tarjetas-medios-pago", Protocol: "REST/Kafka", Contract: "Scoring antifraude en autorizaciones de tarjeta"},
	{SourceApp: "onboarding-digital-kyc", Protocol: "REST/JSON", Contract: "Screening PEP y sanciones en alta de clientes"},
	{SourceApp: "banca-online-web", Protocol: "REST/JSON", Contract: "Validación de riesgo transaccional web"},
	{SourceApp: "banca-movil-app", Protocol: "REST/JSON", Contract: "Scoring de dispositivo y sesión móvil"},
	{SourceApp: "event-streaming-platform", Protocol: "Kafka", Contract: "Consumo continuo de eventos transaccionales para escenarios PBC-FT"},
}
