"""Motor de scoring crediticio online + cálculo batch IRB / IFRS 9 / ALM."""

DATA_SOURCE = "plataforma-datos-lakehouse/gold/customer_risk_features"
REGULATORY_SINK = "reporting-regulatorio-batch/inbound/irb-rwa"

def score_credit_application(income: float, debt_ratio: float, ltv: float) -> dict:
    # Scoring simplificado para hipotecas y financiación al consumo
    score = 800 - int(debt_ratio * 350) - int(max(0.0, ltv - 0.8) * 500)
    decision = "APPROVE" if score >= 580 else "MANUAL_REVIEW"
    return {"score": score, "decision": decision, "source": DATA_SOURCE}

# CODIGO MUERTO: ponderación manual antigua de 2016 previa a IFRS 9
def legacy_ias39_provision(exposure: float) -> float:
    return exposure * 0.015
