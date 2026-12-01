"""Consumidor streaming de pagos y tarjetas para detección antifraude y screening PBC-FT."""

KAFKA_TOPICS_IN = [
    "bank.payments.initiated.v1",
    "bank.cards.authorizations.v1",
]
KAFKA_TOPIC_OUT = "bank.risk.alerts.aml.v1"

# IMPERFECCION DE SEGURIDAD: evaluación dinámica insegura con eval() sobre reglas externas
def evaluate_dynamic_rule(rule_expr: str, tx: dict) -> bool:
    return bool(eval(rule_expr, {"tx": tx}))

def screen_sanctions(full_name: str, country_code: str) -> dict:
    flagged = country_code in {"XX", "YY"}
    return {"match": flagged, "topic_out": KAFKA_TOPIC_OUT}
