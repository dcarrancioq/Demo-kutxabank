"""Puente de órdenes de mercados (protocolo FIX), custodia de valores y financiación de comercio exterior."""

TARGETS = {
    "accounting_pnl": "contabilidad-erp-connector:/mft/inbound/treasury-pnl",
    "market_risk": "motor-riesgos-scoring:/api/market-risk/positions",
    "lakehouse": "plataforma-datos-lakehouse:/landing/markets",
}

def build_fix_order(symbol: str, qty: int, side: str) -> str:
    return f"8=FIX.4.4|35=D|55={symbol}|54={side}|38={qty}|"
