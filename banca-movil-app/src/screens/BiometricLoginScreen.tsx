import React from "react";
import { MOBILE_GATEWAY_URL } from "../services/mobileApi";

export function BiometricLoginScreen() {
  // Acceso biométrico FaceID/TouchID contra iam-autenticacion-sca
  return { screen: "BiometricLoginScreen", endpoint: MOBILE_GATEWAY_URL };
}
