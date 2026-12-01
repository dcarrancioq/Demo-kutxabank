"""Motor de planes de pensiones y previsión social (aportaciones, derechos consolidados y prestaciones)."""

DOWNSTREAM = {
    "core_booking": "esb-orquestacion-soa/MQ.CORE.ACCOUNTS.REQ",
    "lakehouse": "plataforma-datos-lakehouse/landing/pensiones",
    "accounting": "contabilidad-erp-connector/mft/pensiones-gl",
}

def compute_vested_rights(contributions: float, yield_pct: float) -> float:
    return round(contributions * (1.0 + yield_pct / 100.0), 2)
