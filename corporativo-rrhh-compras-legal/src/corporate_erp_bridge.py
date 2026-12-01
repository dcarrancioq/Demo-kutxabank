"""Puente de sistemas corporativos (RRHH, Compras/Proveedores, Legal) hacia ERP e IAM."""

INTEGRATIONS = {
    "iam_employee_sync": "iam-autenticacion-sca:/api/employees/sync",
    "erp_expenses": "contabilidad-erp-connector:/mft/inbound/corp-expenses",
    "ecm_contracts": "gestion-documental-ecm:/api/ecm/proveedores",
}
