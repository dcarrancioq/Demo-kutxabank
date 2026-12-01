import React from "react";
import { MOBILE_GATEWAY_URL } from "../services/mobileApi";

export function PagosMovilesP2PScreen() {
  // Envío y solicitud de pagos móviles P2P inmediatos vía hub-pagos-iso20022
  return { screen: "PagosMovilesP2PScreen", endpoint: MOBILE_GATEWAY_URL };
}
