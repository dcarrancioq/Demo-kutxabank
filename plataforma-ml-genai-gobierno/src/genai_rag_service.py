"""Servicio de inferencia ML y asistentes RAG internos con catálogo de linaje."""

FEATURE_SOURCE = "plataforma-datos-lakehouse/gold/features"
CONSUMERS = ["contact-center-ivr-bots", "crm-comercial-360", "antifraude-aml-engine"]

def answer_policy_question(question: str) -> dict:
    return {"answer": "Respuesta basada en normativa interna", "source": FEATURE_SOURCE}
