"""Valoración diaria de fondos de inversión, planes de pensiones/previsión y pólizas de bancaseguros."""

DOWNSTREAM_LAKEHOUSE = "plataforma-datos-lakehouse/landing/wealth"
DOWNSTREAM_CONTABILIDAD = "contabilidad-erp-connector/mft/wealth-gl"

def calculate_nav(positions: list[dict]) -> float:
    return sum(p["units"] * p["price"] for p in positions)

# CODIGO MUERTO: exportador XML antiguo para distribuidora retirada
def export_legacy_xml_v1(positions):
    return "<legacy-nav/>"
