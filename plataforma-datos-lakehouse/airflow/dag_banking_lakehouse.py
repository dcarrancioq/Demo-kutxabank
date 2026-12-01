"""DAG diario + streaming del Lago de Datos (Bronze -> Silver -> Gold -> DWH + MDM + ML)."""

PIPELINE_TOPOLOGY = {
    "ingest_cdc": ["event-streaming-platform/bank.core.account-balances.cdc.v1",
                   "event-streaming-platform/bank.payments.initiated.v1",
                   "event-streaming-platform/bank.cards.authorizations.v1"],
    "ingest_batch": ["core-bancario-cobol:/landing/core",
                     "gestion-activos-pensiones-seguros:/landing/wealth",
                     "tesoreria-mercados-adapter:/landing/markets"],
    "bronze_to_silver": "spark/curate_banking_lakehouse.py",
    "silver_to_dwh_mdm": "dbt/models/mdm_golden_record.sql",
    "consumers": ["crm-comercial-360", "motor-riesgos-scoring", "reporting-regulatorio-batch", "bi-dashboards", "ml-genai-platform"],
}
