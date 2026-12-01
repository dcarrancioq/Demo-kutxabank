import React from "react";
import { MOBILE_GATEWAY_URL } from "../services/mobileApi";

export function RecibosDomiciliadosScreen() {
  // Consulta y devolución de recibos domiciliados SEPA SDD
  return { screen: "RecibosDomiciliadosScreen", endpoint: MOBILE_GATEWAY_URL };
}
