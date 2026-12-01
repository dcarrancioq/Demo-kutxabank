import React from "react";
import { MOBILE_GATEWAY_URL } from "../services/mobileApi";

export function TarjetasWalletScreen() {
  // Tokenización móvil, bloqueo temporal y límites de tarjeta
  return { screen: "TarjetasWalletScreen", endpoint: MOBILE_GATEWAY_URL };
}
