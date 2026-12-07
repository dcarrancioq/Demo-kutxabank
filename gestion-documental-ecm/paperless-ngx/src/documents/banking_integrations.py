"""Synthetic Banking Landscape Integration Module for `gestion-documental-ecm` (`paperless-ngx`).
Declares outbound banking service integrations and inbound consumers for AS-IS discovery.
"""
import urllib.request
import json

SOURCE_APP = "gestion-documental-ecm"

OUTBOUND_DEPENDENCIES = [
    {"target_app": "criptografia-hsm-claves", "protocol": "PKCS#11/TSA", "endpoint": "hsm://criptografia-hsm-claves.bank.internal:1500/timestamp", "purpose": "Sellado de tiempo cualificado eIDAS y custodia íntegra"},
    {"target_app": "mdm-dato-maestro-cliente", "protocol": "REST/JSON", "endpoint": "https://mdm-dato-maestro-cliente.bank.internal/api/v1/drives/files", "purpose": "Catalogación y políticas de retención documental"}
]

INBOUND_CONSUMERS = [
    {"source_app": "banca-online-web", "protocol": "REST/CMIS", "contract": "Buzón documental de cliente"},
    {"source_app": "onboarding-digital-kyc", "protocol": "CMIS/REST", "contract": "Expedientes de identificación KYC"},
    {"source_app": "gestion-hipotecaria-core", "protocol": "CMIS/REST", "contract": "Escrituras y tasaciones hipotecarias"},
    {"source_app": "orquestacion-bpm-reglas", "protocol": "CMIS/REST", "contract": "Documentos de expedientes BPM"},
    {"source_app": "crm-comercial-360", "protocol": "REST/CMIS", "contract": "Contratos y anexos comerciales"},
    {"source_app": "esb-orquestacion-soa", "protocol": "CMIS/REST", "contract": "Archivo corporativo multicanal"}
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
