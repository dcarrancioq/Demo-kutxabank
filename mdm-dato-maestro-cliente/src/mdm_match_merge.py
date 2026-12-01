"""Resolución de identidades y Golden Record de cliente (MDM)."""

SOURCES = ["core-bancario-cobol", "onboarding-digital-kyc", "plataforma-datos-lakehouse"]
CONSUMERS = ["crm-comercial-360", "motor-riesgos-scoring", "banca-privada-patrimonios"]

def merge_golden_record(core_rec: dict, crm_rec: dict) -> dict:
    return {**crm_rec, **core_rec, "golden_status": "VERIFIED"}
