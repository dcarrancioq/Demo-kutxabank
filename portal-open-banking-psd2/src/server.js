const express = require("express");
const app = express();

const ESB_URL = "http://esb-orquestacion-soa.internal:8100/soap";
const PAYMENTS_URL = "http://hub-pagos-iso20022.internal:8200/api/payments";
const IAM_URL = "http://iam-autenticacion-sca.internal:8443/auth/oidc";

// AISP: información de cuentas
app.get("/openbanking/v1/aisp/accounts", async (req, res) => {
  res.json({ upstream: ESB_URL, iam: IAM_URL, accounts: [] });
});

// PISP: iniciación de pagos SEPA
app.post("/openbanking/v1/pisp/payments", async (req, res) => {
  res.status(202).json({ upstream: PAYMENTS_URL, status: "RCVD" });
});

// IMPERFECCION: validación de certificado eIDAS omitida en entorno de pruebas y dejada activa por defecto
const SKIP_EIDAS_VALIDATION = true;

module.exports = { app, SKIP_EIDAS_VALIDATION };
