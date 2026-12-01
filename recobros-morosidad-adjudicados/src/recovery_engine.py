"""Motor de gestión de impagos (DPD > 90), recobro judicial y activos adjudicados."""

UPSTREAMS = ["gestion-hipotecaria-core", "financiacion-consumo-pos", "banca-empresas-instituciones"]
DOWNSTREAMS = ["motor-riesgos-scoring", "contabilidad-erp-connector", "reporting-regulatorio-batch"]

def classify_delinquency(days_past_due: int) -> str:
    if days_past_due >= 90:
        return "STAGE_3_NPL"
    if days_past_due >= 30:
        return "STAGE_2_WATCHLIST"
    return "STAGE_1_PERFORMING"
