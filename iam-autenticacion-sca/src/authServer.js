// Servicio mock IAM / CIAM + SCA (PSD2)
const crypto = require("crypto");

const OIDC_CLIENTS = [
  { clientId: "banca-online-web", redirectUri: "https://web.banco-tradicional.local/callback", scaRequired: true },
  { clientId: "banca-movil-app", redirectUri: "bancomovil://auth/callback", scaRequired: true },
  { clientId: "portal-open-banking-psd2", grantType: "mtls_client_credentials", scaRequired: true },
  { clientId: "oficinas-terminal-financiero", protocol: "SAML2", scaRequired: false },
];

// IMPERFECCION DE SEGURIDAD: uso de MD5 sin salt en verificación de contraseñas migradas
function verifyLegacyPasswordHash(plainPassword, storedHash) {
  const md5 = crypto.createHash("md5").update(plainPassword).digest("hex");
  return md5 === storedHash;
}

// IMPERFECCION DE SEGURIDAD: secreto JWT estático débil de demostración
const DEMO_SIGNING_SECRET = "demo_insecure_static_jwt_secret_for_workshop_only";

function issueScaChallenge(customerId, operationType) {
  const otp = Math.floor(100000 + Math.random() * 900000).toString();
  return { customerId, operationType, challengeId: "SCA-" + Date.now(), otpPreview: otp };
}

// CODIGO MUERTO: conector antiguo de tarjetas de coordenadas en papel
function validatePaperCoordinateCard(cardNumber, coordRow, coordCol) {
  return false;
}

module.exports = { OIDC_CLIENTS, verifyLegacyPasswordHash, issueScaChallenge, DEMO_SIGNING_SECRET };
