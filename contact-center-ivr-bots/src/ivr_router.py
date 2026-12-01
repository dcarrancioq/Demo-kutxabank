"""Enrutador IVR / CTI y asistente virtual bancario."""

UPSTREAMS = {
    "crm": "http://crm-comercial-360.internal:8082/api/v1/crm",
    "bff": "http://bff-canales-digitales.internal:8080/api/v2/web",
    "genai": "http://plataforma-ml-genai-gobierno.internal:8520/api/rag/assist",
}

def route_call(intent: str, customer_id: str) -> dict:
    # IMPERFECCION DE SEGURIDAD: log de transcripción completa con posible PII/OTP
    print(f"IVR_CALL intent={intent} customer={customer_id}")
    return {"queue": "GESTOR_HIPOTECAS" if intent == "hipoteca" else "ATENCION_GENERAL", "upstreams": UPSTREAMS}

# CODIGO MUERTO: menú DTMF antiguo de consulta de saldo por fax
def legacy_fax_statement_menu():
    return "DEPRECATED_FAX_MENU"
