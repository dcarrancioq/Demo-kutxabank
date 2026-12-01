"""Empaquetador de estados regulatorios y cartera de recobros / morosidad."""

UPSTREAM_SOURCES = [
    "plataforma-datos-lakehouse/dwh/fact_balances",
    "contabilidad-erp-connector/ERP_GL_ASIENTOS_DIARIOS",
    "motor-riesgos-scoring/inbound/irb-rwa",
    "antifraude-aml-engine/bank.risk.alerts.aml.v1",
]

def build_supervisor_report(period: str) -> dict:
    return {"period": period, "reports": ["SOLVENCIA", "LIQUIDEZ", "CREDITO_MOROSIDAD"], "sources": UPSTREAM_SOURCES}
