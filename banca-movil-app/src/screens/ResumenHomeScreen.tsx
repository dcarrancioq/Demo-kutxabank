import React from "react";
import { MOBILE_GATEWAY_URL } from "../services/mobileApi";

export function ResumenHomeScreen() {
  // Saldos rápidos, últimos movimientos y accesos directos
  return { screen: "ResumenHomeScreen", endpoint: MOBILE_GATEWAY_URL };
}
