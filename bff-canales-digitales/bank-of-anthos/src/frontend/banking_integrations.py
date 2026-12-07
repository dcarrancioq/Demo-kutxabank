"""Synthetic Banking Landscape Integration Module for `bff-canales-digitales` (`bank-of-anthos`).
Declares outbound banking service integrations and inbound consumers for AS-IS discovery.
"""
import urllib.request
import json

SOURCE_APP = "bff-canales-digitales"

OUTBOUND_DEPENDENCIES = [
    {"target_app": "esb-orquestacion-soa", "protocol": "SOAP/MQ", "endpoint": "http://esb-orquestacion-soa.bank.internal:8080/camel/banking", "purpose": "Orquestación legacy hacia Core COBOL y productos"},
    {"target_app": "core-bancario-cobol", "protocol": "CICS-CTG/REST", "endpoint": "https://core-bancario-cobol.bank.internal/api/v1/accounts", "purpose": "Agregación de cuentas, saldos y depósitos"},
    {"target_app": "hub-pagos-iso20022", "protocol": "REST/ISO20022", "endpoint": "https://hub-pagos-iso20022.bank.internal/api/v1/payments", "purpose": "Iniciación y estado de transferencias SEPA/SWIFT"},
    {"target_app": "tarjetas-medios-pago", "protocol": "REST/JSON", "endpoint": "https://tarjetas-medios-pago.bank.internal/api/v1/cards", "purpose": "Consulta y operativa de tarjetas"},
    {"target_app": "gestion-hipotecaria-core", "protocol": "REST/JSON", "endpoint": "https://gestion-hipotecaria-core.bank.internal/fineract-provider/api/v1/loans", "purpose": "Consulta de préstamos e hipotecas"},
    {"target_app": "banca-privada-patrimonios", "protocol": "REST/JSON", "endpoint": "https://banca-privada-patrimonios.bank.internal/api/v1/portfolio", "purpose": "Consolidación de patrimonio e inversiones"},
    {"target_app": "crm-comercial-360", "protocol": "REST/JSON", "endpoint": "https://crm-comercial-360.bank.internal/api/v1/customer360", "purpose": "Perfil comercial y campañas activas"},
    {"target_app": "iam-autenticacion-sca", "protocol": "OIDC", "endpoint": "https://iam-autenticacion-sca.bank.internal/realms/bank/protocol/openid-connect/token/introspect", "purpose": "Validación de tokens JWT y scopes"},
    {"target_app": "event-streaming-platform", "protocol": "Kafka", "endpoint": "kafka://event-streaming-platform.bank.internal:9092/bank.channel.events", "purpose": "Publicación de eventos de auditoría y actividad digital"}
]

INBOUND_CONSUMERS = [
    {"source_app": "api-gateway-config", "protocol": "HTTPS", "contract": "Tráfico enrutado desde canales digitales"},
    {"source_app": "banca-online-web", "protocol": "REST/JSON", "contract": "Consumo de agregación web"},
    {"source_app": "banca-movil-app", "protocol": "REST/JSON", "contract": "Consumo de agregación móvil"},
    {"source_app": "contact-center-ivr-bots", "protocol": "REST/JSON", "contract": "Consultas rápidas de posición desde IVR/agentes"}
]


def call_banking_service(target_app: str, path: str, payload: dict | None = None) -> bytes:
    match = next((d for d in OUTBOUND_DEPENDENCIES if d["target_app"] == target_app), None)
    if not match:
        raise KeyError(f"Unknown banking dependency: {target_app}")
    url = match["endpoint"].rstrip("/") + "/" + path.lstrip("/")
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json", "X-Source-App": SOURCE_APP}
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read()
